#!/bin/sh
# Builds the Windows install kit of this fork (Typhoon + keyword boosting), on Windows (Git Bash):
#   dist/PoodPim-typhoon-kws-<version>-windows.zip (+ .sha256)
#     PoodPim/              the app (target/release/poodpim.exe), DirectML.dll, icon, notices,
#                           preset.json (local, Typhoon)
#     engine/               the Typhoon model for the typhoon-asr engine (see README, Keyword boosting)
#     typhoon-keywords.txt  the keyword list
#     install.bat, install.ps1, README-TH.txt
# and dist/poodpim-personal.zip: personal/corrections.txt + vocabulary.txt of this computer, for
# your own other computers only (do not publish it; config.json is left out, it may hold an API key).
#
#   sh scripts/package-typhoon-kws.sh [KEYWORDS_FILE]
# Takes DirectML.dll from the installed app (%LOCALAPPDATA%\Programs\PoodPim) and the engine
# files and lists from %APPDATA%\poodpim. Run `cargo build --release` first.
set -eu
cd "$(dirname "$0")/.."

VERSION=$(sed -n 's/^version = "\(.*\)"/\1/p' Cargo.toml | head -1)
APPDIR="$LOCALAPPDATA/Programs/PoodPim"
DATA="$APPDATA/poodpim"
ENGINE="$DATA/typhoon-asr/engine"
KEYWORDS="${1:-$DATA/typhoon-keywords.txt}"
NAME=PoodPim-typhoon-kws-$VERSION-windows
STAGE=dist/$NAME

for f in model.safetensors config.json vocab.json tokenizer.json kws_verifier.json kws_verifier_stage1.json; do
  [ -f "$ENGINE/$f" ] || { echo "missing $ENGINE/$f" >&2; exit 1; }
done
[ -f "$APPDIR/DirectML.dll" ] || { echo "missing $APPDIR/DirectML.dll" >&2; exit 1; }

rm -rf "$STAGE" "dist/$NAME.zip" dist/poodpim-personal.zip
mkdir -p "$STAGE/PoodPim" "$STAGE/engine"
cp target/release/poodpim.exe "$STAGE/PoodPim/PoodPim.exe"
cp "$APPDIR/DirectML.dll" "$APPDIR/LICENSE-DirectML.txt" "$STAGE/PoodPim/"
cp assets/PoodPim.ico THIRD-PARTY-NOTICES.txt LICENSE "$STAGE/PoodPim/"
cat > "$STAGE/PoodPim/preset.json" <<'JSON'
{
  "backend": "local",
  "server_url": "",
  "api_key": "",
  "mixed_english": true,
  "restore_clipboard": true,
  "start_at_login": true,
  "model": "typhoon"
}
JSON
for f in model.safetensors config.json vocab.json tokenizer.json kws_verifier.json kws_verifier_stage1.json; do
  cp "$ENGINE/$f" "$STAGE/engine/"
done
cp "$KEYWORDS" "$STAGE/typhoon-keywords.txt"
cp scripts/share/install-typhoon-kws.ps1 "$STAGE/install.ps1"
cp scripts/share/install-typhoon-kws.bat "$STAGE/install.bat"
cp scripts/share/typhoon-kws-th.txt "$STAGE/README-TH.txt"
(cd dist && python -m zipfile -c "$NAME.zip" "$NAME/")
(cd dist && sha256sum "$NAME.zip" > "$NAME.zip.sha256")

mkdir -p dist/personal-stage/personal
for f in corrections.txt vocabulary.txt; do
  [ -f "$DATA/$f" ] && cp "$DATA/$f" dist/personal-stage/personal/
done
(cd dist/personal-stage && python -m zipfile -c ../poodpim-personal.zip personal/)
rm -rf "$STAGE" dist/personal-stage
ls -la "dist/$NAME.zip" dist/poodpim-personal.zip
