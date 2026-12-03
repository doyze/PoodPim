"""Score all your recordings (work/rec/NNN.wav + NNN.txt) with and without keyword boosting.

  python score.py [--poodpim EXE] [--keywords FILE] [--from N]

Run it again after changing the keyword list. --from N scores only recordings N and later:
keep some recordings you did not look at while editing the list, so the score is honest.

  English words   the reference's English words found in the output (case-insensitive)
  CER             character error rate, spaces and punctuation ignored
  extra English   English words in the output that are not in the reference (false alarms)
Then every sentence where boosting still misses a word, to fix the list from.
"""
import argparse
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "recorder"))
from server import default_poodpim  # noqa: E402

REC = HERE / "work" / "rec"
WORD = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-]*[A-Za-z0-9+#]|[A-Za-z]{2,}")


def norm(s):
    s = unicodedata.normalize("NFC", s).lower().replace("ํา", "ำ")
    return re.sub(r"[^0-9a-z฀-๿]", "", s)


def cer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    prev = list(range(len(h) + 1))
    for i, a in enumerate(r, 1):
        cur = [i]
        for j, b in enumerate(h, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a != b)))
        prev = cur
    return prev[-1], len(r)


def transcribe_all(exe, wavs, boost, keywords):
    env = dict(os.environ)
    if boost and keywords:
        env["POODPIM_KEYWORDS"] = keywords
    if not boost:
        env["POODPIM_NO_KWS"] = "1"
    out = subprocess.run([exe, "transcribe", *map(str, wavs), "--no-vocabulary"], capture_output=True, env=env, timeout=1800)
    hyp = {}
    for line in out.stdout.decode("utf-8", "replace").splitlines():
        p = line.split("\t")
        if len(p) >= 5:
            hyp[Path(p[0]).stem] = p[-1]
    if not hyp:
        sys.exit(out.stderr.decode("utf-8", "replace")[-500:])
    return hyp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--poodpim", default=default_poodpim())
    ap.add_argument("--keywords", help="keyword list to test instead of the app's typhoon-keywords.txt")
    ap.add_argument("--from", dest="start", type=int, default=0)
    a = ap.parse_args()
    wavs = sorted(w for w in REC.glob("*.wav") if w.with_suffix(".txt").exists() and int(w.stem) >= a.start)
    if not wavs:
        sys.exit(f"no recordings in {REC}: record some with recorder/server.py")
    refs = {w.stem: w.with_suffix(".txt").read_text(encoding="utf-8").strip() for w in wavs}
    runs = {"no boosting": transcribe_all(a.poodpim, wavs, False, None), "boosting": transcribe_all(a.poodpim, wavs, True, a.keywords)}

    print(f"{len(wavs)} recordings")
    for name, hyp in runs.items():
        found = total = err = chars = extra = 0
        for k, ref in refs.items():
            h = hyp.get(k, "")
            ws = WORD.findall(ref)
            total += len(ws)
            found += sum(norm(w) in norm(h) for w in ws)
            e, n = cer(ref, h)
            err += e
            chars += n
            extra += sum(1 for w in WORD.findall(h) if norm(w) not in norm(ref))
        print(f"  {name:12} English words {found}/{total} ({found / max(total, 1):.0%})   CER {err / max(chars, 1):.1%}   extra English {extra}")

    print("\nstill missed with boosting (reference / without / with):")
    for k, ref in refs.items():
        h = runs["boosting"][k]
        miss = [w for w in WORD.findall(ref) if norm(w) not in norm(h)]
        if miss:
            print(f"  {k} {', '.join(miss)}\n      {ref}\n      {runs['no boosting'][k]}\n      {h}")


if __name__ == "__main__":
    main()
