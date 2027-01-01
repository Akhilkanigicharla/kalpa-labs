# BotBhai Social Team (add-on)

A "social media team with zero employees" for a BotBhai client. It reads the client's `setups/<setup>/bot.config.json`
(services, prices, FAQs, WhatsApp) and makes a month of Instagram/Facebook content. The owner approves on WhatsApp.

```
strategist (plan) → copywriter → compliance → designer → owner OK on WhatsApp → publisher → analyst
```

## Run it (in Codespaces or GitHub Actions, nothing on Akhil's PC)
```bash
cd 01-botbhai/botbhai
python3 -m social.team --setup salon --start 2026-10-19 --weeks 4 --out out/social
#   → out/social/plan.csv, manifest.json, approval.txt, images + Reel MP4s
python3 -m social.team --out out/social --reply "skip 3, rest ok"      # owner's WhatsApp answer
python3 -m social.team --out out/social --publish --base-url https://<public-folder>/ --ig-user <IG user id>
#   dry run by default; add --live only when the client's IG_ACCESS_TOKEN secret is set
KL_ACTIVITY_URL=https://<site>/.netlify/functions/activity KL_AGENT_KEY=<secret kla_ key> \
  python3 -m social.team --out out/social --feed            # A136: each ready draft → "OK?" card in the owner app
python3 -m social.team --out out/social --feed --publish --live ...   # posts ONLY what the owner OK'd there, reports back
python3 -m social.team --insights results.json                          # weekly report + new pillar mix
python3 -m social.team --setup realestate --views insights.csv            # posting time per format learned from real views (8+ posts)
python3 -m social.walkthrough --setup realestate --photos listing/ --rooms "Living room,Kitchen,..." \
    --title "3 BHK, Kondapur" --out out/walk.mp4 [--voice voice.mp3]   # 6-12 listing photos -> 9:16 walkthrough Reel
python3 social/voiceover.py --lang te --script script.txt --out out/voice-te.wav  # free voice-over (A98)
python3 social/captions.py --video out/walk.mp4 --lang te --script script.txt --out out/walk-cc.mp4
#   2-line Kalpa captions burned in (A99, replaces CapCut). faster-whisper (MIT) times English/Hindi;
#   Telugu needs --script (Whisper's Telugu spelling isn't good enough) and is timed by the speech itself.
#   --srt out/walk.srt also writes an SRT. pip install -r social/requirements-captions.txt
python3 -m social.hfvideo build --template offer --data social/video-samples/offer-salon.json --out out/offer
python3 -m social.hfvideo render --project out/offer --out out/offer.mp4 && python3 -m social.hfvideo check --video out/offer.mp4
#   A612: --template product shows a Kalpa product's real screen (data checked in social/product_video.py, shots in shots.py, 15 s).
#   Shots adapted from Vincentwei1021/video-shotcraft (Apache-2.0), pacing from iart-ai/motion-skills (MIT).
#   A118: 12 s 9:16 offer / Telugu stickman explainer videos with HyperFrames (Apache-2.0, pinned); CSS animations,
#   local fonts, no paid API. Workflow social-videos.yml renders the samples + checks frames (private artifact).
python3 -m social.youtube shorts segments.json price parking   # A102: best 15-58 s Shorts + 9:16 ffmpeg commands
python3 -m social.youtube retention studio.csv 120             # biggest drops in a Studio retention export
python3 -m social.youtube upload out/walk.mp4 meta.json        # YouTube upload plan; --live needs YT_OAUTH_JSON
#   (client_id, client_secret, refresh_token) + KL_YT_GO=go; always private unless the owner says public
```

## Tests
`python3 social/test_social.py` and `python3 social/test_youtube.py` (offline; part of `tools/test-all.sh`).
`python3 social/test_captions.py` (offline) and `python3 social/test_captions_timing.py` (real Telugu, Hindi and English clips: captions within 0.5 s; needs faster-whisper, else it skips; runs in the "Social captions" Action).

## Rules it keeps
- Never invents reviews or results: review/photo posts wait for the owner's real content.
- Blocks ad claims Indian rules forbid (ASCI, Drugs & Magic Remedies Act, CCPA coaching guidelines, RERA).
- Posts only with Meta's official API, only approved items, only with the client's own token.

Research and sources: `../../research/social-team.md`.
