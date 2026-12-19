#!/usr/bin/env bash
# Fetch logo-design's reference SVGs (other companies' trademarks) into the git-ignored folder.
# Pinned to the same commit as the vendored skill. Study and look-alike checks only: never copy or commit them.
set -euo pipefail
COMMIT=9e92d677c1c4b971c13f492d62d81a3de7d27442
ROOT="$(git rev-parse --show-toplevel)"
DEST="$ROOT/.claude/skills/logo-design/assets/library/svg"
if [ -n "$(ls -A "$DEST" 2>/dev/null)" ]; then echo "already there: $DEST"; exit 0; fi
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
git -C "$TMP" init -q
git -C "$TMP" remote add origin https://github.com/kaankiziltug/logo-design-skill
git -C "$TMP" sparse-checkout set --no-cone /skills/logo-design/assets/library/svg/
git -C "$TMP" fetch -q --depth 1 origin "$COMMIT"
git -C "$TMP" checkout -q FETCH_HEAD
mkdir -p "$DEST"
cp "$TMP/skills/logo-design/assets/library/svg/"*.svg "$DEST/"
echo "fetched $(ls "$DEST" | wc -l) reference SVGs into $DEST (git-ignored)"
