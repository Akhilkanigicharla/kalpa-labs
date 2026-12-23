# Reel check, 19 Dec 2026: "10 things to tell Claude before you ship your app"

Akhil sent a Facebook reel (Braxton Bruzzy, public, ~30 s loop) at 9 AM IST. Opened logged out in the cloud browser; frames 1/10, 3/10, 6/10, 9/10 and the end card were read on screen, and Facebook's own video summary lists all ten. Caption: "All full prompts are FREE, no signup" with a link to the creator's prompt page, plus "Comment VAULT" (engagement bait). The prompt page was not opened: the full prompts are only longer versions of the ten lines.

## What the reel shows
No tools, repos, apps or models are named or shown. Each card is one prompt to Claude: (1) hide my API keys, (2) protect my admin routes, (3) add proper authentication, (4) users see only their own data, (5) lock down my database, (6) add rate limiting, (7) validate every input, (8) check git for leaked secrets, (9) update risky dependencies, (10) run a full security audit.

## Against the Kalpa standard (143 engineering checks)
Nine of ten were already rows with machine checks or done proof (mapping at the end of `00-hq/design/ENGINEERING-CHECKS.md`). The gap was item 9: row 33 only audited npm lockfiles (`dep_audit.py`, A311). No Python package was ever checked for known holes, though BotBhai's voice server, the trading code, FinOps and many CI jobs are Python.

## What a first Python audit found (pip-audit 2.10.1, PyPI advisory data, 19 Dec 2026 ~03:40 UTC)
| Where | Package | Known holes | Fixed in | Done |
|---|---|---|---|---|
| BotBhai voice server (`voice/requirements.txt`, via fastapi 0.115.6) | starlette 0.41.3 | 7 (e.g. GHSA-2c2j-9gv5-cj73 multipart DoS, GHSA-7f5h-v6xp-fcq8 Range header DoS, GHSA-86qp-5c8j-p5mr Host header) | 1.3.1 | fastapi 0.168.3 + starlette 1.10.0 pinned |
| BotBhai voice server (via pipecat-ai 1.13.0, which caps Pillow<13) | pillow 12.3.0 | 42 | 13.0.0 | allowed to 31 Jan 2027, A505 (voice code never opens images) |
| 9 CI workflows | pillow 11.0.0 / 11.3.0 / 12.3.0 | 42–59 | 13.0.0 | all pins now 13.0.0 |
| quality.yml (test_inbox_pwa) | pypdf 6.17.0 | 25 | 6.21.4 | pinned 6.21.4 |
| gold-ml-feed.yml (test step only) | pytest 8.3.3 | 1 | 9.0.3 | pinned 9.1.1 (same as the rest of the repo) |
| telugu-voice.yml, social-voiceover.yml (manual) | torch 2.5.1 | 20 | 2.13.0 | allowed to 31 Jan 2027, A505 (needs a real render check) |

All other trees (trading 55 packages, FinOps 56, dhan-cloud 24, reel tools 24, captions 23) had 0 known holes.

Sources, each checked three ways: pip-audit's own run; PyPI's per-version JSON (`pypi.org/pypi/<pkg>/<ver>/json`, field `vulnerabilities`); and the projects' own release notes (Pillow `docs/releasenotes/13.0.0.rst` lists the same CVEs; starlette fix versions match the GHSA entries on PyPI). pip-audit: Apache-2.0 (PyPI classifier, GitHub licence API and LICENSE file agree), PyPA project, ~1.4k stars, last push 16 Dec 2026. osv.dev is not reachable from this session, so the PyPI service (pip-audit's default) was used; CI uses the same default.

## Tests run for the bumps
- Voice server with fastapi 0.168.3 + starlette 1.10.0 (pip check clean): `test_prompt.py`, `test_turns.py`, `test_recorded_tts.py` pass; a TestClient smoke run boots the app (startup hook runs), `/health` 200, `/voicenote` without key 401, unknown path 404; a WebSocket smoke run sends a Twilio-style start message, pipecat parses it and the server closes cleanly (1000) when no client row is found.
- Pillow 13.0.0: no use of the APIs it removed (`fromarray(mode=)`, `get_child_images`, `_show`, I-mode PNG). Ran `tools/test_cards.py`, `tools/test_glowup.py`, `social/test_social.py`, `social/test_voiceover.py`, `00-hq/marketing/test_marketing.py`, `autopilot/test_autopilot.py`: all pass. The quality.yml jobs that use Pillow/pypdf run on the PR.

## Seen while checking, not changed (Karpathy rule: mention, don't tidy)
- `voice/agent.py` `/voicenote` compares the key with `!=`, not a constant-time compare (row 137 is a WARN rule).
- `voice/agent.py` `/ws` takes `?client=<id>` with no signature check, so anyone who learns a client id could open a call session. Row 142 says "none today" for WebSockets; the voice server is not deployed (Pro plan only). Worth a line in A505 before it goes live.
