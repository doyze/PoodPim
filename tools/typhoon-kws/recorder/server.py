"""Record your own test sentences and see what PoodPim's Typhoon writes, with and without keyword boosting.

  python recorder/server.py [--poodpim EXE] [--keywords FILE]      then open http://127.0.0.1:8765

Space records / stops (and tests), arrow keys move between sentences, a sentence is edited by
clicking it. Recordings go to work/rec/NNN.wav (+ NNN.txt, the sentence), results to
work/rec/results.json. Listens on 127.0.0.1 only; nothing leaves this computer.

The sentences start from sentences.example.json; write your own, with the terms you say.
--keywords tests another list than the app's (POODPIM_KEYWORDS); the app must use the Typhoon
model with the engine files in place (see ../README.md).
"""
import argparse
import json
import os
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "work"
REC = WORK / "rec"
SENTENCES = WORK / "sentences.json"
RESULTS = REC / "results.json"
ARGS = None


def default_poodpim():
    built = HERE.parents[2] / "target" / "release" / ("poodpim.exe" if os.name == "nt" else "poodpim")
    if built.exists():
        return str(built)
    installed = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "PoodPim" / "PoodPim.exe"
    return str(installed) if installed.exists() else (shutil.which("poodpim") or "poodpim")


def load_json(p, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def wav_path(i):
    return REC / f"{i:03d}.wav"


def transcribe(wav, boost):
    """The app's own transcription (`poodpim transcribe`), without its vocabulary file."""
    env = dict(os.environ)
    if boost and ARGS.keywords:
        env["POODPIM_KEYWORDS"] = ARGS.keywords
    if not boost:
        env["POODPIM_NO_KWS"] = "1"
    out = subprocess.run([ARGS.poodpim, "transcribe", str(wav), "--no-vocabulary"], capture_output=True, env=env, timeout=180)
    rows = [l.split("\t") for l in out.stdout.decode("utf-8", "replace").splitlines()]
    return next((r[-1] for r in rows if len(r) >= 5), "") or "error: " + out.stderr.decode("utf-8", "replace")[-300:]


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if u.path == "/api/state":
            s = load_json(SENTENCES, [])
            return self._send(200, {"sentences": s, "recorded": [wav_path(i).exists() for i in range(len(s))],
                                    "results": load_json(RESULTS, {})})
        if u.path.startswith("/rec/") and u.path.endswith(".wav"):
            p = REC / Path(u.path).name
            if p.exists():
                return self._send(200, p.read_bytes(), "audio/wav")
        self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        i = int(parse_qs(u.query).get("i", ["-1"])[0])
        if u.path == "/api/sentences":
            s = [x.strip() for x in json.loads(body) if isinstance(x, str)]
            SENTENCES.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
            return self._send(200, {"ok": True})
        s = load_json(SENTENCES, [])
        if not 0 <= i < len(s):
            return self._send(400, {"error": "bad index"})
        if u.path == "/api/save":
            wav_path(i).write_bytes(body)
            (REC / f"{i:03d}.txt").write_text(s[i], encoding="utf-8")
            return self._send(200, {"ok": True})
        if u.path == "/api/test":
            if not wav_path(i).exists():
                return self._send(400, {"error": "no recording"})
            res = {"ref": s[i], "app": transcribe(wav_path(i), False), "boosted": transcribe(wav_path(i), True)}
            allr = load_json(RESULTS, {})
            allr[f"{i:03d}"] = res
            RESULTS.write_text(json.dumps(allr, ensure_ascii=False, indent=1), encoding="utf-8")
            return self._send(200, res)
        self._send(404, {"error": "not found"})


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--poodpim", default=default_poodpim(), help="poodpim executable")
    ap.add_argument("--keywords", help="keyword list to test instead of the app's typhoon-keywords.txt")
    ap.add_argument("--port", type=int, default=8765)
    ARGS = ap.parse_args()
    REC.mkdir(parents=True, exist_ok=True)
    if not SENTENCES.exists():
        shutil.copy(HERE / "sentences.example.json", SENTENCES)
    print(f"poodpim: {ARGS.poodpim}\nhttp://127.0.0.1:{ARGS.port}")
    ThreadingHTTPServer(("127.0.0.1", ARGS.port), H).serve_forever()


if __name__ == "__main__":
    main()
