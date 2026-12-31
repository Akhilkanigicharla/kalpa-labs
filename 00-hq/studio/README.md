# Kalpa Studio: pictures and videos from the marketing swarm's scripts

The swarm writes carousel scripts (Chitra) and reel scripts (Natya); legal reads them in the pack. Studio turns them into
files without changing a word: 1080x1350 carousel slides with alt text, and a 1080x1920 reel with an English Kokoro voice
(or captions only). Nothing is posted from here: files go to Akhil's Telegram for Post/Skip.

    python3 00-hq/studio/studio.py carousel --pack <pack.md> --out out/carousel
    python3 00-hq/studio/studio.py reel --pack <pack.md> --out out/reel.mp4 --voice kokoro
    python3 00-hq/studio/studio.py check --path out/reel.mp4
    python3 00-hq/studio/test_studio.py

Runs in `.github/workflows/sales-studio.yml`. Tool choices and sources: `00-hq/research/marketing-sales-tools-2026-12-22.md`.
Not done yet: Telugu/Hindi voice in reels (Indic Parler-TTS needs HF_TOKEN), and posting video/carousels through the
autopilot (it posts text today; YouTube Shorts upload exists in `01-botbhai/botbhai/social/youtube.py`).
