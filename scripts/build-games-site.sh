#!/usr/bin/env bash
# Builds the published games site from games/ into the given (new) folder.
#   scripts/build-games-site.sh _site
# Copies the games without tests and READMEs, then writes the version and the list of files
# to keep offline into sw.js.
set -euo pipefail
out=${1:?usage: build-games-site.sh OUTPUT_FOLDER}
[ ! -e "$out" ] || { echo "$out already exists" >&2; exit 1; }
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$out"
cp -R "$root/games/." "$out/"
find "$out" -type d \( -name tests -o -name node_modules \) -prune -exec rm -rf {} +
find "$out" -type f -name README.md -delete
cd "$out"
# the hash changes when any file does; the date is only there for people
hash=$(find . -type f | LC_ALL=C sort | xargs -d '\n' sha256sum | sha256sum | cut -c1-7)
version="$(date -u +%F) $hash"
# folders are listed by address ("juice-time/"), other files by name
files=$(find . -type f ! -name 'LICENSE*' ! -name '*OFL*' ! -name sw.js | LC_ALL=C sort \
  | sed -e 's|^\./||' -e 's|index\.html$||' -e 's|^$|./|' -e "s|.*|'&'|" | paste -sd, -)
sed -i -e "s|^const VERSION=.*|const VERSION='$version';|" -e "s|^const FILES=.*|const FILES=[$files];|" sw.js
grep -q "^const VERSION='$version';" sw.js && grep -q "^const FILES=\['" sw.js || { echo "sw.js was not filled in" >&2; exit 1; }
echo "Game time $version"; grep '^const FILES' sw.js
