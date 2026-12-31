---
name: video-edit
description: Use when cutting, trimming, joining, captioning, resizing, checking or exporting a video file for any Kalpa product (shorts, reels, store videos, demos). Runs the pinned ffmpeg-skill tools in a cloud session or GitHub Actions.
---

# Video edit (ours; wraps kajisho5/ffmpeg-skill, MIT)

1. Fetch the tools once: `DIR=$(bash 00-hq/tools/ffmpeg_skill.sh)`. It checks out one pinned commit into the git-ignored `.cache/ffmpeg-skill` and fails if the commit differs.
2. Read `$DIR/SKILL.md` and follow its workflow: probe first, prefer lossless, one edit is one call, verify the output.
3. Run every tool as `python3 -E -s "$DIR/scripts/<name>.py" ... --json-brief` (`--help` lists the flags). Not `python3 -I`: the tools import their own `_common` folder, which isolated mode hides. `ffmpeg` must be on PATH (`sudo apt-get install -y ffmpeg` on a runner).
4. Report the numbers the tool returns (length, size, frame rate), never a guess.

Kalpa rules:
- Cloud sessions and Actions only; nothing is installed on Akhil's PC (rule 2).
- Never run its `npx ffmpeg-skill setup`: that installs into the home folder. The script above is the only way in.
- Only our own files or footage whose licence is recorded in `00-hq/marketing/`. No downloads from Instagram, Facebook or YouTube (rule 4).
- A finished video is shown to Akhil before any use (rule 9), with the AI label where AI made the pictures or voice.
- To move the pin: read the diff between the two commits first, change `COMMIT` in the script and this skill's row in `THIRD_PARTY.md` in one commit.
