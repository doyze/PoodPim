"""Add spelling variants to the Thai spoken forms of a keyword list (`text = form | form`).

Thai speakers (and the ASR model) spell English loanwords in several ways; the keyword spotter
only finds a word whose Thai spelling it is given. Rules: final-consonant swaps, with/without
the silent mark (์), with/without tone marks and mai taikhu, dropped ร in clusters.
  python expand_forms.py in.txt out.txt [max_forms]
"""
import itertools
import re
import sys

THAI_CONS = "กขคฆงจฉชซฌญฎฏฐฑฒณดตถทธนบปผฝพฟภมยรลวศษสหฬอฮ"
FINAL_SWAP = [("ต", "ท"), ("ต", "ด"), ("ก", "ค"), ("ป", "พ"), ("ซ", "ส")]


def variants(form):
    out = {form}
    # silent-mark clusters at a syllable end: ร์ / ส์ / ต์ / ท์ / ด์ / ซ์ / ค์ dropped, or the mark alone dropped
    out.add(re.sub(r"[รสตทดซคล]์", "", form))
    out.add(re.sub(r"([กขคงจชซดตถทนบปพฟมยรลวสห])([รสตทดซคล])์", r"\1", form))
    # tone marks and mai taikhu
    out.add(form.replace("็", ""))
    out.add(form.replace("้", ""))
    out.add(form.replace("๊", "้"))
    out.add(re.sub(r"[่้๊๋็]", "", form))
    # ร in a leading cluster (พร, คร, ทร, ปร, กร, บร, ดร, ฟร)
    out.add(re.sub(r"([พคทปกบดฟ])ร(?=[ะาิีึืุูเแโใไอ็่้๊๋ั]|[" + THAI_CONS + "])", r"\1", form))
    # final consonants before a silent mark or at the end of a syllable
    for a, b in FINAL_SWAP:
        for x, y in ((a, b), (b, a)):
            out.add(re.sub(x + r"(์)?$", y + r"\g<1>", form))
            out.add(re.sub(x + "์", y + "์", form))
    out = {re.sub(r"\s+", "", o) for o in out if o and re.search("[฀-๿]", o)}
    return out


def expand(forms, cap):
    seen = list(dict.fromkeys(forms))
    extra = []
    for f in forms:
        for v in sorted(variants(f), key=len, reverse=True):
            if v not in seen and v not in extra:
                extra.append(v)
    return (seen + extra)[: max(cap, len(seen))]


def main():
    src, dst = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    lines, added = [], 0
    for line in open(src, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        text, _, forms = line.partition(" = ")
        fs = [f.strip() for f in forms.split(" | ") if f.strip()] if forms else []
        new = expand(fs, cap) if fs else fs
        added += len(new) - len(fs)
        lines.append(text.strip() + (" = " + " | ".join(new) if new else ""))
    open(dst, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"{len(lines)} entries, {added} forms added")


if __name__ == "__main__":
    main()
