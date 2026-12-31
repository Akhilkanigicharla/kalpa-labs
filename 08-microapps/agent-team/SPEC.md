# Agent Team Template v1.0: product spec (24 Dec 2026)

Status: built and tested, **off sale** until Akhil says go. Research: `08-microapps/research/agent-team-template-research-2026-12-23.md`.
The sold source lives only in the private pack (`/mnt/project-files/agent-template-pack/agent-team-template-v1/`, zip
`agent-team-template-v1.0.0.zip`, built by `build-v1.py`). This public repo holds the storefront, checkout items, delivery
functions, upload guard and tests, never the template's code.

## What a paying buyer gets
A GitHub repository template that runs a small AI team on GitHub Actions with free models (Groq, Gemini, OpenRouter):
chief of staff, researcher, writer, marketer, engineer, and a checker on a different provider. Tasks, lessons memory,
recurring jobs, three presets (solo founder, small agency, content creator), two Claude Code skills, and:

| Part | What it does |
|---|---|
| Setup doctor `agents/setup.py` | One command: files, config, presets, and with `GITHUB_TOKEN` the repo's Actions permission, secrets by name (never values), labels (`--fix` creates them), Pages, last runs; `--live` messages every model |
| Setup page `docs/setup.html` | Six steps, each ticked when GitHub confirms it; token in the browser only; "Check my models now" runs the `doctor` workflow so keys stay in GitHub, then lists which models answered and how fast |
| Live dashboard `docs/index.html` | KPIs (waiting, queued, approved this week, live runs, failed runs, calls vs budget, cost $0.00), task board, draft reader, Approve (5-second undo) and Send back (note required), runs with retries, problems, free-model meters, integrations, audit log; polls every 20 s with ETags, 5 s after a press, backs off on errors, waits out GitHub's rate limit, pauses in hidden tabs; read-only mode on Pages; sample-data mode |
| Real-time integrations | GitHub Issues inbox (`agent-task` label; `/approve`, `/redo`, `/status` comments act in seconds); Telegram notices with Approve / Send back buttons (read hourly, or every 10 min on public repos); Slack and Discord webhook notices linking to the dashboard; daily plain-text email digest via Resend free tier or the buyer's SMTP. Each is off until its secret exists |
| Safety | Untrusted text fenced as data; actions are a fixed list in code; write-access-only commands; action words flagged, never done; daily and per-run call budgets; repeat-draft detector; Retry-After and jittered backoff; daily-limit skip; hash-chained audit log with `audit.py verify` |
| Tests | 78 Python + 21 dashboard tests inside the template, run by its own `ci.yml` |

## Screens and states (storefront, this repo)
- `/agent-team/`: hero with the Kalpa tree, live demo dashboard on sample data (Approve with undo, Send back with a required note, Read, Run the team now plays a run and a Telegram notice), what you get, how it works, prices in ₹ and $ (region.js), "opening soon" notice, FAQ, refund/terms/privacy links, support email. No repo link, no street address.
- `/agent-team/download/` (noindex, no-store): no purchase → Restore links for all four items; paid → Download button → 10-minute signed link, countdown, Copy link for another device; setup tier → how to book the 20-minute call (mailto with the payment ID). Errors are plain sentences (refunded, expired, not ready, connection dropped).
- Checkout: the existing `/apps/pay/<item>/` page (Razorpay in India, PayPal abroad, Dodo for EU/UK when on). Restore by payment ID.

## Pricing (Akhil approved 12 Dec 2026; unchanged)
| Item | India | Abroad |
|---|---|---|
| Template | ₹299 (`agentteam-in`) | $9 (`agentteam-intl`) |
| Template + 20-minute setup call | ₹499 (`agentteam-setup-in`) | $15 (`agentteam-setup-intl`) |
Proposal only (research note section 4): keep these for the first 10 buyers, then test $19 for the template if the refund rate is low.

## Delivery and licence check
`POST /agent-team/api/link {unlock}` → `checkUnlock` (signature, not refunded, right item) → link `/agent-team/api/file?t=<exp>.<nonce>.<hmac>` valid 10 minutes, no payment ID inside. `GET /agent-team/api/file` → zip from Blobs `agentteam/zip:v1` with its versioned name and sha256 header. Rate limit 20/min per visitor on both. Refund → unlock ends → link refused.

## Admin needs (Akhil)
1. Say go: flip `on_sale` to true for the four items in `_apps/catalog.json` (PayPal items also need the PayPal keys).
2. Upload the zip once per version: `node 08-microapps/agent-team/tools/upload_zip.mjs <zip>` with his `NETLIFY_SITE_ID` and `NETLIFY_AUTH_TOKEN` (the guard refuses caches, logs, build paths and wrong names).
3. Legal read of LICENSE.md v1.3 (refund line now names Razorpay/PayPal) and a privacy-notice line for this product.
4. Setup calls: answer the support mail within one working day; refund the call part if not held in 14 days.

## Tests
`node --test 00-hq/site/tests/agentteam.test.mjs 00-hq/site/tests/agentteam-demo.test.mjs 08-microapps/agent-team/tools/upload_zip.test.mjs` (delivery, catalog, tokens, pages, demo in a fake DOM, upload guard),
`python3 00-hq/site/tests/test_agentteam_demo.py` and `test_tap_sweep.py /agent-team/ /agent-team/download/` (Playwright, CI),
`python3 00-hq/site/tests/test_seo.py`, `python3 00-hq/site/test_headers.py`.
