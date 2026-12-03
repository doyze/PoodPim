"""วัดผลเสียงที่อัดไว้ทั้งหมด (work/rec/NNN.wav + NNN.txt) แบบไม่มีและมี keyword boosting

  python score.py [--poodpim EXE] [--keywords FILE] [--from N]

รันใหม่ทุกครั้งที่แก้รายการคำ --from N = วัดเฉพาะเสียงที่ N เป็นต้นไป
เก็บเสียงบางส่วนไว้ไม่ดูตอนแก้รายการ แล้ววัดด้วยส่วนนั้น ตัวเลขจะตรงความจริง

  คำอังกฤษถูก   คำอังกฤษในประโยคที่พิมพ์ออกมาถูก (ไม่สนตัวพิมพ์เล็กใหญ่)
  CER            อัตราตัวอักษรผิด ไม่นับช่องว่างและเครื่องหมาย
  คำอังกฤษเกิน  คำอังกฤษที่โผล่มาทั้งที่ไม่ได้พูด
แล้วแสดงประโยคที่ยังพลาด ไว้ใช้แก้รายการ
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
    ap.add_argument("--keywords", help="รายการคำที่จะทดสอบ แทน typhoon-keywords.txt ของแอป")
    ap.add_argument("--from", dest="start", type=int, default=0)
    a = ap.parse_args()
    wavs = sorted(w for w in REC.glob("*.wav") if w.with_suffix(".txt").exists() and int(w.stem) >= a.start)
    if not wavs:
        sys.exit(f"ยังไม่มีเสียงใน {REC} อัดก่อนด้วย recorder/server.py")
    refs = {w.stem: w.with_suffix(".txt").read_text(encoding="utf-8").strip() for w in wavs}
    runs = {"ไม่มี boosting": transcribe_all(a.poodpim, wavs, False, None), "มี boosting": transcribe_all(a.poodpim, wavs, True, a.keywords)}

    print(f"เสียง {len(wavs)} ประโยค")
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
        print(f"  {name:14} คำอังกฤษถูก {found}/{total} ({found / max(total, 1):.0%})   CER {err / max(chars, 1):.1%}   คำอังกฤษเกิน {extra}")

    print("\nประโยคที่ยังพลาดเมื่อมี boosting (ประโยคจริง / ไม่มี boosting / มี boosting):")
    for k, ref in refs.items():
        h = runs["มี boosting"][k]
        miss = [w for w in WORD.findall(ref) if norm(w) not in norm(h)]
        if miss:
            print(f"  {k} {', '.join(miss)}\n      {ref}\n      {runs['ไม่มี boosting'][k]}\n      {h}")


if __name__ == "__main__":
    main()
