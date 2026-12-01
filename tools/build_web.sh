#!/usr/bin/env bash
# Build the browser version with pygbag.
#   tools/build_web.sh            -> build/web/ (index.html, mrarrow.apk, ...) and build/mrarrow-web.zip
# Only the game files are copied into a staging folder, so docs and tools stay out of the bundle.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
STAGE="$ROOT/build/stage/mrarrow"
rm -rf "$ROOT/build"
mkdir -p "$STAGE"
cp main.py "$STAGE/"
cp -r mrarrow assets "$STAGE/"
find "$STAGE" -name '__pycache__' -prune -exec rm -rf {} +
python -m pygbag --build --title "MrArrow" --app_name mrarrow \
  --template "$ROOT/tools/web/template.tmpl" --icon "$ROOT/assets/icon.png" "$STAGE"
mkdir -p "$ROOT/build/web"
cp -r "$STAGE/build/web/." "$ROOT/build/web/"
# itch.io wants a zip with index.html at its root
(cd "$ROOT/build/web" && zip -qr "$ROOT/build/mrarrow-web.zip" .)
echo "Built build/web and build/mrarrow-web.zip"
