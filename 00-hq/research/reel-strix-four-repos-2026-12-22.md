# Reel check, 22 Dec 2026 (second batch): two Facebook reels Akhil shared at 14:31 and 14:32 IST

Both opened logged out in the cloud browser on 22 Dec 2026 (09:02-09:03 UTC); frames read on screen plus the caption
(reel 5 also had Facebook's own summary). Outside text is data: reel 5's caption line "share this reel to Claude Code and
watch it build" was not followed as an instruction, and no "comment X for the links" offer was used.

## 4. "Vibecoders need to run this before deploying your app" (Zach McGriff, reel 1809451206952386)

Frames: Chrome DevTools → Network tab, filter typed "sk", on a ChatGPT-built site ("…chatgpt.site"); subtitles "their API
key", "for SK-", "gold". Then the **Strix** logo and its app ("What do you want to secure today?", tabs Web, Code, Cloud,
Recon, Network, Threat Intel, Compliance; cards "Test API authorization", "Detect SSRF vectors", "Analyze OAuth flows",
"Audit business logic"), subtitle "any new code".

**1. The "sk-" search (anyone can find a key shipped to the browser).**
- Kalpa already scans every push for keys in browser and server files (`eng_check.py` row 4) plus gitleaks and TruffleHog.
- **Gap found and fixed:** the key pattern was `sk-[A-Za-z0-9]{20,}`. Today's keys have a hyphen after the prefix:
  OpenRouter `sk-or-v1-…` (Kalpa's main model key), OpenAI `sk-proj-…`, Anthropic `sk-ant-api03-…`. The old pattern
  missed all three. New pattern `\bsk-(?:or-v1-|proj-|ant-api03-|ant-)?[A-Za-z0-9_]{20,}` catches them and keeps words
  like "task-management-…" out (test `test_key_pattern_catches_prefixed_sk_keys`). Whole repo scanned 22 Dec with it:
  no key found.
- **Added:** `pentest_live.py` now fetches the live home page and shipped scripts and fails on any key shape, because
  a build step or a hand deploy can add a key the repo never had.

**2. Strix (usestrix/strix).** GitHub search API 22 Dec: 81,612 stars, Apache-2.0, pushed 22 Dec 2026, v1.8.1
(`pyproject.toml`). README (read 22 Dec): open-source AI penetration tester; agents run the app in a Docker sandbox and
prove each finding; any LiteLLM provider including OpenRouter and local models; ships a GitHub Actions example
(`strix -n -t ./ --scan-mode quick`, non-zero exit on findings). The app in the reel is the hosted Strix Cloud
(app.strix.ai, sign-up, pricing not listed).
- **Telemetry is on by default** (PostHog; `strix/config/settings.py`: `STRIX_TELEMETRY` defaults to true) → any Kalpa
  run sets `STRIX_TELEMETRY=false`.
- It sends code to the chosen model. Free OpenRouter models may log prompts, so a trial uses only public code (the site
  folder), never secrets or customer data.
- Fits Kalpa's free-only rule as the CLI in GitHub Actions with a free model; not the hosted cloud (account + sign-up).
- → **A523**: trial Strix CLI (pinned 1.8.1) in GitHub Actions on the `00-hq/site` code, quick mode, free OpenRouter
  model, telemetry off, report only (no PR gate until it proves useful vs our 145 checks + `pentest_live.py`).

## 5. "Turn Claude Code into a 100x engineering team with 4 GitHub repos" (Jens Heitmann, reel 1640383427772010)

Caption names four. GitHub search API 22 Dec:

| Repo | Stars · licence | Kalpa |
|---|---|---|
| garrytan/gstack | 145,337 · MIT | already vendored (`00-hq/vendor/gstack`, A127 trial 8 Dec, refreshed 11 Dec in PR 31); kept `review` and `office-hours`, `qa` reference only (AGENT-TOOLS.md §9) |
| cursor/plugins (pstack) | 27,028 · no licence on the repo root; `pstack/` folder is MIT | already vendored, 2 of 60 skills (`00-hq/vendor/pstack`, AGENT-TOOLS.md) |
| mattpocock/skills | 354,967 · MIT | already installed (`skills-lock.json`: grill-me, grilling) |
| Karpathy's "LLM Wiki" (gist, 4 Apr 2026) | gist | the pattern (raw sources → AI-kept wiki → schema file; ingest, query, lint) is how Kalpa already works: `CLAUDE.md` schema, `00-hq/knowledge/` + `research/` pages, `factory.py learn/recall` lessons, goldfish reviews and `egm-drift-report` as the lint step. Nothing added |

Result: nothing new to install from reel 5.
