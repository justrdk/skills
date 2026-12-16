#!/usr/bin/env bash
# Create a work dir for a new video: new.sh <dir> <brand-dir> [example]
# Records the brand kit in <dir>/.brand and copies the starter template (or examples/<example>).
# Existing script.json / scenes.py / audio.py are never overwritten.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
DIR="$1"; BRAND="$2"; EX="$3"
[ -n "$DIR" ] && [ -f "$BRAND/brand.json" ] || { echo "usage: new.sh <dir> <brand-dir with brand.json> [example]" >&2; exit 1; }
SRC="$HERE/../templates"; [ -n "$EX" ] && SRC="$HERE/../examples/$EX"
mkdir -p "$DIR"/{vo,out,assets/clips}
(cd "$BRAND" && pwd) > "$DIR/.brand"
for f in script.json scenes.py audio.py; do
  [ -e "$DIR/$f" ] && continue
  if [ -e "$SRC/$f" ]; then cp "$SRC/$f" "$DIR/$f"; else cp "$HERE/../templates/$f" "$DIR/$f"; fi
done
echo "$DIR"
