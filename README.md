<p align="center">
  <img src="assets/logo.svg" width="128" height="128" alt="PoodPim logo: a speech bubble whose sound wave ends in a text cursor">
</p>

<h1 align="center">PoodPim · พูดพิมพ์</h1>

<p align="center">
  <b>Hold a key, speak Thai, let go: the text is typed wherever your cursor is, in any app.</b><br>
  Or tap it once and keep talking: each part is typed as you go.<br>
  macOS · Windows · speech recognition on your own computer · free and open source
</p>

<p align="center">
  <a href="README.th.md">ภาษาไทย</a> · <b>English</b>
</p>

> **This is a fork** of [thirawat/PoodPim](https://github.com/thirawat/PoodPim) that adds a second speech model,
> [Typhoon ASR Edge](https://huggingface.co/typhoon-ai/typhoon-asr-edge-streaming), picked in Settings (see [Speech models](#speech-models)).
> Everything else is upstream PoodPim.
>
> - **No app release of this fork yet.** The install commands below install upstream
>   PoodPim, *without* Typhoon. To get Typhoon, [build this fork](#build-this-fork).
> - Typhoon support was tested on Windows 11, and its transcription core on Linux. It was
>   not tested on macOS.
> - The app's updater still follows upstream releases: accepting an update replaces this
>   build with one that has no Typhoon.
> - **New: keyword boosting** (branch `typhoon-kws`). Typhoon writes English words in Thai
>   letters. Give it a list of the English terms you use, and it types them in English
>   ("ไลต์แร็ก" becomes "LightRAG"). See [Keyword boosting](#keyword-boosting-typhoon).

<p align="center">
  <a href="https://github.com/thirawat/PoodPim/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/thirawat/PoodPim?color=0FA3A0&label=release"></a>
  <img alt="macOS 13.4+ (Apple silicon) and Windows 10/11" src="https://img.shields.io/badge/macOS%2013.4%2B%20%C2%B7%20Windows%2010%2F11-0B4F72">
  <a href="https://openthai.ai/openthai2p0-asr-streaming?ref=powered-by"><img src="https://openthai.ai/img/badges/powered-by-openthai-asr.svg?v=2" alt="Powered by OpenThai ASR" height="20"></a>
</p>

<p align="center">
  <img src="assets/demo.gif" width="720" alt="Demo in two parts: holding Right Option, the pill shows the Thai words heard so far and the sentence appears in a notes window on release; then a single tap, two sentences spoken, the first typed as soon as the speaker pauses and the second when they tap again">
</p>

## Features

- **Dictate into any app:** LINE, Word, Chrome, mail, a search box. The text goes where the cursor is.
- **Runs on your computer:** no internet needed, and the audio never leaves it. A 6 s sentence takes ~0.3 s on an M3 (OpenThai model).
- **Two speech models (this fork):** OpenThai ASR (Thai + English, 1 GB) or Typhoon ASR Edge (Thai only, 140 MB, faster), switched in Settings.
- **Your English terms in English with Typhoon (this fork):** keyword boosting from a list of the words you use. On one user's voice, English terms typed right went from 14% to 79%.
- **Typed as you speak:** tap once and keep talking; each part is typed when you pause.
- **See the words as you speak** in a small pill at the bottom of the screen.
- **Long dictation:** up to 10 minutes at a time, transcribed while you talk, so letting go waits ~1–2 s.
- **Thai mixed with English,** with your own vocabulary (company, product and tech terms) and automatic corrections. The vocabulary steers the OpenThai model only; corrections work with both.
- **Transcribe files:** recordings, videos and YouTube downloads to text, from the menu or the [command line](#command-line-and-ai-agents).
- **For a team:** an optional transcription server on your own AWS account, for computers with little memory.
- **Easy to keep:** one-line install; the app checks for updates and asks before updating.

## Install

These commands install **upstream PoodPim** (OpenThai only). For Typhoon, see
[Build this fork](#build-this-fork).

**macOS** (Apple silicon, macOS 13.4 or later), in Terminal:

```sh
curl -fsSL https://raw.githubusercontent.com/thirawat/PoodPim/main/install.sh | sh
```

**Windows** (10 / 11, 64-bit), in PowerShell:

```powershell
irm https://raw.githubusercontent.com/thirawat/PoodPim/main/install.ps1 | iex
```

The installer downloads the latest release, checks it, installs it and opens it (on Windows
it also installs the Microsoft Visual C++ Runtime if the PC lacks it). On first start the app
offers to download the speech model (OpenThai, 1 GB, once). The zips on the
[releases page](https://github.com/thirawat/PoodPim/releases) work too, but macOS and Windows
will ask whether to trust them.

To try a release candidate, put `POODPIM_VERSION=<tag>` before `sh` (macOS), or run
`$env:POODPIM_VERSION='<tag>'` first (Windows), with the tag from the releases page.

On macOS, allow **Microphone** and **Accessibility** when asked: Accessibility lets the app
see the talk key and paste.

### Build this fork

Typhoon is on the `typhoon-asr` branch. On Windows 10/11 (how it was built and tested):

```powershell
winget install Microsoft.VisualStudio.2022.BuildTools --override "--quiet --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
winget install Rustlang.Rustup
winget install Kitware.CMake
# open a new terminal, then:
git clone -b typhoon-asr https://github.com/doyze/PoodPim.git
cd PoodPim
cargo build --release          # target\release\poodpim.exe, about 5 minutes the first time
```

Run `target\release\poodpim.exe`, then Settings › โมเดลถอดเสียง › Typhoon ASR Edge ›
Download.

For keyword boosting, clone `-b typhoon-kws` instead (it has everything in `typhoon-asr`), then
see [Keyword boosting](#keyword-boosting-typhoon). It needs Rust 1.92 or newer (`rustup update`). On macOS, `cargo build --release` on the branch should work as for upstream
([docs/building.md](docs/building.md)), but it has not been tried.

## Use

| | macOS | Windows |
|---|---|---|
| Talk | hold **Right ⌥**, speak, let go | hold **Right Alt**, speak, let go |
| Hands-free, typed as you speak | tap Right ⌥, speak, tap again | tap Right Alt, speak, tap again |
| Cancel | Esc | Esc |
| Paste the last text again | menu › Paste last transcript | menu › Paste last transcript |
| The last 10 texts | menu › Recent | menu › Recent |
| Transcribe a file | menu › Transcribe a file… | menu › Transcribe a file… |

The icon in the menu bar / tray shows the state (mic = ready, red = listening, amber =
transcribing), and the pill at the bottom of the screen says what is happening. The text is
pasted with ⌘V / Ctrl+V, and your clipboard is put back afterwards.

**Settings…** has: local or team server, the speech model (this fork), Thai + English or Thai only, numbers as digits, your
vocabulary and corrections, the microphone, typing as you speak, words in the pill, copy only
(don't paste), free memory when idle, start at login, updates, and uninstall.

### Vocabulary and corrections

The model hears English words in Thai speech but may spell them by ear ("จีพียู").

- **My vocabulary** (Settings): words the model should favour, one per line, written the way
  you want them. It starts with ~340 tech terms. Avoid short words that sound like Thai ones
  (LINE ~ "ไลน์").
- **Corrections** (Settings, or menu › Add correction…, or Recent › Fix a word…): replacements
  applied after every transcription, one per line:

  ```
  เดฟออฟ, depop = DevOps
  ขึ้นบรรทัดใหม่ = \n
  อืม =
  ```

  `\n` makes a new line; nothing on the right deletes the word.

Both files work with the local model and the team server, and apply as soon as they're saved.
With Typhoon, the vocabulary is not used while recognising (it has no beam search here), but
corrections are applied as usual.

## Speech models

This fork can run either model on your computer. Pick one in Settings; each is downloaded
once into its own folder, and switching back doesn't download again.

| | OpenThai ASR (default) | Typhoon ASR Edge |
|---|---|---|
| Model | [iapp/OpenThai2.0-ASR-Streaming](https://huggingface.co/iapp/OpenThai2.0-ASR-Streaming-ONNX), FastConformer + RNN-T | [typhoon-ai/typhoon-asr-edge-streaming](https://huggingface.co/typhoon-ai/typhoon-asr-edge-streaming), FastConformer + TDT, 33 M parameters |
| Download | ~1 GB | ~140 MB |
| Languages | Thai + English (English words in Latin letters) | Thai only: English words come out in Thai letters, unless they are in your [keyword list](#keyword-boosting-typhoon) |
| My vocabulary | steers recognition (beam search) | not used while recognising; corrections still apply |
| 6.4 s test clip, one Windows laptop (CPU) | 0.6–1.0 s | 0.1–0.22 s |
| App memory | ~1 GB | the whole app used ~235 MB |
| Team server | yes | no (the server runs OpenThai) |
| Licence | OpenMDW-1.1 | CC-BY-SA-4.0 |
| Downloaded from | Hugging Face | this fork's release [model-typhoon-1](https://github.com/doyze/PoodPim/releases/tag/model-typhoon-1) |

The timings come from `tests/audio`. OpenThai was measured in WSL on the same PC, Typhoon on
Windows and in WSL. Accuracy hasn't been benchmarked. On the two test clips, both models got
the Thai sentence right. On the Thai + English one, OpenThai with the vocabulary wrote
"report" and Typhoon wrote "บริโภค". PoodPim runs Typhoon with full attention context on the
whole utterance, not in the model's own chunk-by-chunk streaming mode. The ONNX files are made
with [tools/export-typhoon.py](tools/export-typhoon.py).

### Keyword boosting (Typhoon)

**The problem.** Typhoon hears English words fine but writes them in Thai letters:
"LightRAG" comes out as "ไลต์แร็ก", "Proxmox" as "พร็อกม็อกซ์".

**The fix.** You give PoodPim a list of the English terms you use, and how they sound in Thai.
When Typhoon hears one of them, PoodPim types the English word. A checker (the engine's
verifier) looks at the audio first, so Thai words that only look alike stay Thai: "อดีต" is
not turned into "audit".

**Results** on one user's own voice, 20 sentences not used to make the list, 215 terms:

| | Typhoon | Typhoon + keyword boosting |
|---|---|---|
| English terms typed right | 14% | 79% |
| Character error rate | 38.4% | 10.2% |
| Thai-only sentences | — | unchanged |
| Time per sentence (Windows, CPU) | ~0.1 s | 0.1–0.3 s |

**How to turn it on** (Windows, tested; other systems not tried):

1. Build the `typhoon-kws` branch ([Build this fork](#build-this-fork)) and pick Typhoon in Settings.
2. Export the model for the [typhoon-asr engine](https://github.com/pongib/typhoon-asr-inference):
   run its `engine/tools/export_weights.py` on `typhoon_asr_edge_streaming.nemo` (on Windows,
   set `PYTHONUTF8=1` first).
3. Put these files in `%APPDATA%\poodpim\typhoon-asr\engine\`: `model.safetensors`,
   `config.json` (with `att_context_size` set to `[-1, -1]`), `vocab.json`, `tokenizer.json`,
   `kws_verifier.json`, `kws_verifier_stage1.json`.
4. Write your list in `%APPDATA%\poodpim\typhoon-keywords.txt`, one term per line:

   ```
   LightRAG = ไลต์แร็ก | ไลท์แร็ก
   Proxmox = พร็อกม็อกซ์ | พร็อกซ์ม็อกซ์
   # lines starting with # are skipped
   ```

   Left: how it should be typed. Right: how you say it, in Thai letters; give a few spellings.
5. Restart PoodPim. The log says `keyword boosting: N entries` when the list is loaded.

To turn it off, empty the list, or rename the `engine` folder: PoodPim then runs Typhoon as before.

**Which words, and does it work for you?** [tools/typhoon-kws](tools/typhoon-kws/README.md)
finds the English words you use most in your own AI chats on your computer, and has a
recording page to test the list on your own voice. Nothing leaves your computer.

**Tips**

- Only add the words you really use. A short list of your own words works better than a long one.
- Don't add a Thai word as a sound ("ติดตั้ง" for install): every "ติดตั้ง" would become "install".
- Leave out English words that sound like everyday Thai words, such as log (หลอก) and merge (มืด).
- Loanwords you prefer in Thai (เซิร์ฟเวอร์, อัปโหลด): just leave them out of the list.

## Transcribe a file

Menu › **Transcribe a file…**, then pick a recording or a video. The text goes to a `.txt`
file with the same name next to it (in Downloads if that folder can't be written), part by
part as it goes. The menu shows the progress (`12:30 / 1:02:08`) and turns into Cancel; what
was done stays. An hour of audio takes ~2.5 minutes on an M3.

Formats: .wav, .m4a, .mp3, .mp4, .mov, .webm, .mkv, .opus (from a video, its first audio track).
For YouTube, download the audio only, as is:

```sh
yt-dlp -f ba -o "talk.%(ext)s" <url>      # gives talk.webm or talk.m4a
```

## Command line and AI agents

The app is also a command-line tool, so scripts and AI agents (Claude Code, Codex, …) can
transcribe files without the menu. Nothing else to install, no plugin or skill to write:
`--help` describes every command.

```sh
P=/Applications/PoodPim.app/Contents/MacOS/poodpim       # macOS
$P --help
$P transcribe meeting.m4a talk.webm                       # several files at once
$P transcribe meeting.m4a | cut -f5                       # the text only
```

Windows, in PowerShell:

```powershell
$P = "$env:LOCALAPPDATA\Programs\PoodPim\PoodPim.exe"
Start-Process $P -ArgumentList 'transcribe','meeting.m4a' -Wait -NoNewWindow -RedirectStandardOutput out.txt
```

PoodPim.exe is a windowed app, so on Windows use `Start-Process … -Wait` as above:
`& $P transcribe f > out.txt` and `cmd /c` return at once, before the text is written. Put a
file name with spaces in double quotes inside the single ones: `'"my talk.m4a"'`. out.txt is
UTF-8.

What a program needs to know:

- **Output:** one line per file on stdout, tab-separated: file, audio length, parts, time
  taken, text.
- **Progress and errors** go to stderr. The exit code is 1 if any file couldn't be read, or
  was read only partly; the other files are still done.
- **Model:** the same as the app's (Settings), on this computer; `POODPIM_MODEL=typhoon` or
  `openthai` overrides it. It must be downloaded (`poodpim download`). With OpenThai it uses
  1–2 GB of memory on top of the app.
- **Your vocabulary** from the app is used. Your corrections aren't, unless you pass
  `--corrections <file>`; `poodpim config` shows where the file is.
- `--thai-only`, `--no-digits` and `--no-vocabulary` match the app's settings; `--server`
  uses the team server instead.

| Command | Does |
|---|---|
| `poodpim transcribe <file>...` | transcribe files |
| `poodpim download [--check]` | download the selected model (OpenThai ~1 GB, Typhoon ~140 MB) |
| `poodpim config` | show settings and file locations (API key hidden) |
| `poodpim backend local\|lambda` | choose where speech is transcribed |
| `echo "$KEY" \| poodpim server <url>` | set the team server and its API key |
| `poodpim postprocess` | the app's text clean-up on lines from stdin |

## Local or team server

| | Local (default) | Team server (AWS Lambda) |
|---|---|---|
| Where | this computer | your team's own AWS account (Bangkok region) |
| 6 s sentence | ~0.3 s (OpenThai, M3) | ~0.9 s · +13 s the first time after ~10 min unused |
| Needs | a model (OpenThai 1 GB, or Typhoon 140 MB) and memory to run it | internet, a server URL and API key |
| Model | the one picked in Settings | OpenThai |
| Audio leaves the computer | no | yes, over HTTPS to your account |

Setting up a server takes one command: [deploy/lambda/README.md](deploy/lambda/README.md).

## Privacy

- **Local:** audio and text stay on your computer.
- **Team server:** audio is sent to your team's AWS account and is not stored there.
- **Updates:** the app asks GitHub once a day whether there is a newer version. Nothing about
  how you use it is sent.
- **Log:** timings and errors only, never what was said.

## Update and uninstall

- **Update:** the app checks once a day and asks first (Settings › Check for updates…). In
  this fork it still checks upstream's releases: an update installs upstream PoodPim, without
  Typhoon. Say no to keep this build.
- **Uninstall:** Settings › Uninstall… (asks whether to keep the models). On Windows also
  Settings › Apps › PoodPim. Or (this fork's script, which keeps the Typhoon folder too):
  `curl -fsSL https://raw.githubusercontent.com/doyze/PoodPim/typhoon-asr/uninstall.sh | sh`

## Troubleshooting

- **No icon in the menu bar (Mac):** on a MacBook with a notch, icons that don't fit are hidden
  behind it. ⌘-drag icons you don't need out of the menu bar. Opening PoodPim again says
  "PoodPim เปิดอยู่แล้ว" (already open) if it is running.
- **The key does nothing:** click the icon and read the top line of the menu: it says when
  Accessibility is missing or the model isn't downloaded.
- **Nothing is pasted:** click into a text field first. If the pill says the text was copied,
  press ⌘V / Ctrl+V. On Windows, apps run as administrator can't receive PoodPim's paste.
- **Report a problem:** with the log: `~/Library/Logs/PoodPim/poodpim.log` (Mac),
  `%LOCALAPPDATA%\poodpim\logs\poodpim.log` (Windows). Problems that also happen in upstream
  PoodPim go to its [issues](https://github.com/thirawat/PoodPim/issues). This fork has
  issues turned off, so problems with Typhoon go to the fork's owner (doyze).

## Development

Written in Rust: one binary with ONNX Runtime linked in (~22 MB on macOS, ~29 MB on Windows).

```sh
cargo build --release
cargo test
# a downloaded model on tests/audio (ignored by default):
POODPIM_MODEL_DIR=<model folder> cargo test --release --test model_files -- --ignored --nocapture
```

- [docs/how-it-works.md](docs/how-it-works.md): the pipeline, segmenting, the clipboard,
  numbers and spaces, vocabulary, the model and the measurements behind each choice.
- [docs/building.md](docs/building.md): packages for macOS and Windows, sharing, licences.
- [deploy/lambda/README.md](deploy/lambda/README.md): the team server.

## Thanks

Speech recognition by [OpenThai2.0-ASR-Streaming](https://huggingface.co/iapp/OpenThai2.0-ASR-Streaming-ONNX)
from iApp Technology, released free in the OpenThai project, or, if chosen in Settings, by
[Typhoon ASR Edge Streaming](https://huggingface.co/typhoon-ai/typhoon-asr-edge-streaming) from
the Typhoon team (typhoon-ai). PoodPim itself is by [thirawat](https://github.com/thirawat/PoodPim); this fork adds Typhoon.
Keyword boosting runs Typhoon in the [typhoon-asr engine](https://github.com/pongib/typhoon-asr-inference)
by pongib (Apache-2.0).

## Licence

- **PoodPim** (this code, the logo and the demo): [MIT](LICENSE).
- **Libraries built into the app:** listed with their licences in
  [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt), which ships with the app.
- **The speech models** aren't in this repository: the app downloads them, each under its own
  licence. OpenThai2.0-ASR-Streaming (from Hugging Face): OpenMDW-1.1. Typhoon ASR Edge
  Streaming: CC-BY-SA-4.0; this fork downloads its ONNX export (tools/export-typhoon.py) from
  the fork's release [model-typhoon-1](https://github.com/doyze/PoodPim/releases/tag/model-typhoon-1), shared under the same licence.
