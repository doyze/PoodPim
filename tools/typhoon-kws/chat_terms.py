"""Find the English words you say most often, from your own AI chat history on this computer.

  python chat_terms.py                       # Claude Code chats in ~/.claude/projects
  python chat_terms.py --text export.txt     # also any text files (other AI chats, notes)
  python chat_terms.py --have work/keywords.txt --min 2

Only your own messages that contain Thai are read: typed or dictated Thai with English terms
mixed in, which is how you talk. Code blocks, paths, URLs, pasted text and tool output are
skipped. A word counts once per message.

Writes work/chat-terms.tsv (word, messages, already in --have list). Nothing leaves this
computer and the work/ folder is not tracked by git: the list comes from private chats, so
read it before you share it.
"""
import argparse
import collections
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TH = re.compile(r"[฀-๿]")
WORD = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-]*[A-Za-z0-9+#]|[A-Za-z]{2,}")
TAGS = re.compile(
    r"<(system-reminder|pasted_content[^>]*|local-command-\w+|command-\w+|ide_\w+|task-notification|"
    r"user-prompt-submit-hook)[^>]*>.*?</\1[^>]*>", re.S)
CODE = re.compile(r"```.*?```|`[^`]*`", re.S)
PATHS = re.compile(r"https?://\S+|[A-Za-z]:[\\/]\S+|\S+\.(?:py|rs|md|json|txt|ps1|sh|toml|wav|csv|log)\b|\S+@\S+")
# common English words that are not terms you would want written in English
NOISE = set("""the and of in on for is it be or a an at by with this that are was as if no not ok yes vs etc
to from all up down new run file copy save key code chat doc web link app id local version public
http https www com tmp env zip md bytes ms path users downloads""".split())


def clean(t):
    t = TAGS.sub(" ", t)
    t = CODE.sub(" ", t)
    return PATHS.sub(" ", t).strip()


def claude_code_messages(root):
    """Your own messages in Claude Code transcripts (not tool results, summaries or subagents)."""
    for dp, _, fs in os.walk(root):
        if "subagents" in dp:
            continue
        for f in fs:
            if not f.endswith(".jsonl"):
                continue
            for line in open(os.path.join(dp, f), encoding="utf-8", errors="ignore"):
                if '"type":"user"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary"):
                    continue
                c = d.get("message", {}).get("content")
                parts = [c] if isinstance(c, str) else [
                    p.get("text", "") for p in (c or []) if isinstance(p, dict) and p.get("type") == "text"]
                for t in parts:
                    if t.startswith(("[Request interrupted", "This session is being continued")):
                        continue
                    yield t


def text_messages(path):
    """A plain text file: one message per paragraph (blank line between messages)."""
    yield from re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8", errors="ignore"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--claude", default=str(Path.home() / ".claude" / "projects"), help="Claude Code projects folder ('' to skip)")
    ap.add_argument("--text", action="append", default=[], help="text file with more of your messages")
    ap.add_argument("--have", help="a keyword list (`English = ไทย | ไทย`) to mark words you already have")
    ap.add_argument("--min", type=int, default=2, help="keep words seen in at least this many messages")
    ap.add_argument("--out", default=str(HERE / "work" / "chat-terms.tsv"))
    a = ap.parse_args()

    sources = []
    if a.claude and Path(a.claude).is_dir():
        sources.append(claude_code_messages(a.claude))
    sources += [text_messages(p) for p in a.text]
    seen, n = set(), 0
    docs, spell = collections.Counter(), collections.defaultdict(collections.Counter)
    for src in sources:
        for t in src:
            t = clean(t)
            # Thai messages only, and not long pastes
            if not t or not TH.search(t) or len(t) > 1500 or t in seen:
                continue
            seen.add(t)
            n += 1
            ws = WORD.findall(t)
            for w in ws:
                spell[w.lower()][w] += 1
            for k in {w.lower() for w in ws}:
                docs[k] += 1

    have = set()
    if a.have and Path(a.have).is_file():
        have = {l.split("=")[0].strip().lower() for l in open(a.have, encoding="utf-8") if l.strip() and not l.startswith("#")}
    rows = [(spell[k].most_common(1)[0][0], c, k in have) for k, c in docs.most_common()
            if c >= a.min and k not in NOISE and len(k) > 1 and not re.fullmatch(r"v?\d[\w.]*", k)]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("word\tmessages\thave\n" + "".join(f"{w}\t{c}\t{'yes' if h else ''}\n" for w, c, h in rows), encoding="utf-8")
    print(f"{n} messages, {len(rows)} words seen in {a.min}+ messages ({sum(1 for r in rows if not r[2])} not in your list) -> {out}")
    print(", ".join(f"{w}:{c}" for w, c, h in rows[:60] if not h))


if __name__ == "__main__":
    main()
