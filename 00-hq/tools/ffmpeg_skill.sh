#!/usr/bin/env bash
# Fetch kajisho5/ffmpeg-skill (MIT) at one pinned commit into the git-ignored folder .cache/ffmpeg-skill (A622).
# It is a local video editor: Python standard library + ffmpeg, no network, no keys. Cloud sessions and Actions only.
# Prints the folder. Use: DIR=$(bash 00-hq/tools/ffmpeg_skill.sh) && python3 -E -s "$DIR/scripts/probe.py" clip.mp4 --compact
set -euo pipefail
COMMIT=1613a319640d3c7795ead88772e50317bb980723
ROOT="$(git rev-parse --show-toplevel)"
DEST="$ROOT/.cache/ffmpeg-skill"
if [ "$(git -C "$DEST" rev-parse HEAD 2>/dev/null || true)" = "$COMMIT" ]; then echo "$DEST"; exit 0; fi
rm -rf "$ROOT/.cache/ffmpeg-skill"
mkdir -p "$DEST"
git -C "$DEST" init -q
git -C "$DEST" remote add origin https://github.com/kajisho5/ffmpeg-skill
git -C "$DEST" sparse-checkout set --no-cone /scripts/ /references/ /templates/ /SKILL.md /LICENSE /SECURITY.md
git -C "$DEST" fetch -q --depth 1 origin "$COMMIT"
git -C "$DEST" checkout -q FETCH_HEAD
test "$(git -C "$DEST" rev-parse HEAD)" = "$COMMIT" || { echo "ffmpeg-skill: wrong commit" >&2; exit 1; }
echo "$DEST"
