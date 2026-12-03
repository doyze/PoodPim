# Typhoon keyword boosting: build your own list and test it

Typhoon writes English terms the way they sound in Thai ("ไลต์แร็ก" for LightRAG). With keyword
boosting (`src/kws.rs`) the terms in `%APPDATA%\poodpim\typhoon-keywords.txt` are written in
English when the engine finds them in the audio. These tools build that list from **the words
you actually say** and measure it on **your own voice**.

Everything stays on your computer. Your chats, word lists and recordings go to `work/`, which
git does not track. Read a list before you share it: it comes from private chats.

Needs Python 3 (standard library only) and a PoodPim built from this branch, with the Typhoon
model and the engine files in `%APPDATA%\poodpim\typhoon-asr\engine\` (see below).

## 1. Find the words you use: your AI chats

```
python chat_terms.py --have "%APPDATA%\poodpim\typhoon-keywords.txt"
```

Reads your own messages in Claude Code (`~/.claude/projects`): the Thai ones, typed or
dictated, are how you talk, with English terms mixed in. Add other AI chats or notes exported
as text with `--text file.txt` (one message per paragraph). Writes `work/chat-terms.tsv`:
each word, the number of messages it is in, and whether your list has it.

One test: 1,241 messages gave 193 words used in 2 or more messages. Drop names, plain English
words, and loanwords you would rather see in Thai (เซิร์ฟเวอร์, อัปโหลด).

## 2. Write how each word is said

One line per word, `English = how it is said | another way`, in Thai script:

```
LightRAG = ไลต์แร็ก | ไลท์แร็ก | ไลต์แรก
Proxmox = พร็อกม็อกซ์ | พร็อกซ์ม็อกซ์
pfSense = พีเอฟเซนส์ | พีเอฟเซ้นส์
```

An AI can write the first forms. Then add spelling variants:

```
python expand_forms.py work/keywords.txt work/keywords-var.txt 8
```

Do not give a Thai word as a spoken form ("ติดตั้ง" for install): the Thai word then turns
into English. Words that sound like common Thai words (log/หลอก, merge/มืด) are better left out.

## 3. Record and test

```
python recorder/server.py --keywords work/keywords-var.txt
```

Open http://127.0.0.1:8765. `Space` records / stops, `↑` `↓` move between sentences; each
recording is transcribed right away, with and without boosting, and the English words of the
sentence are marked found or missed. Click a sentence to edit it. Write sentences the way you
talk, with your terms, plus a few Thai-only ones to catch false alarms.

When a word is missed, the "without boosting" line shows how Typhoon spelled it from your
voice ("พอกม็อบ" for Proxmox): add that spelling as a spoken form.

## 4. Score

```
python score.py --keywords work/keywords-var.txt --from 30
```

English words found, CER and false English words, with and without boosting, then each
sentence still missing a word. Use only some recordings to fix the list, and score on the rest
(`--from`), or the result says more about the list than about your voice.

When the list is good, copy it to `%APPDATA%\poodpim\typhoon-keywords.txt` and restart PoodPim.

One user, 215 words, 20 new sentences: English words 14% → 79%, CER 38.4% → 10.2%,
Thai-only sentences unchanged, 0.1-0.3 s per sentence.

## The engine files

Boosting runs Typhoon in the [typhoon-asr engine](https://github.com/pongib/typhoon-asr-inference)
(crate `typhoon-asr` 0.1.1). Export the model with the engine's `engine/tools/export_weights.py`
from `typhoon_asr_edge_streaming.nemo` (on Windows set `PYTHONUTF8=1`) and put `model.safetensors`, `config.json` (with
`att_context_size` `[-1, -1]`), `vocab.json`, `tokenizer.json`, `kws_verifier.json` and
`kws_verifier_stage1.json` in `%APPDATA%\poodpim\typhoon-asr\engine\`. Without them PoodPim
runs Typhoon as before. The log says `keyword boosting: N entries` when the list is loaded.

Environment variables (for testing): `POODPIM_KEYWORDS=<file>` reads another list,
`POODPIM_NO_KWS=1` turns boosting off, `POODPIM_TIMING=1` logs the time per utterance.
