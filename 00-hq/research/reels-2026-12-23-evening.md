# Four reels from Akhil, 23 Dec 2026 evening (thread cmsg_…RuvpvQ7RB4V1AM6AW8WgQy)

Read signed out in the cloud browser (Facebook blocks the shell, so no download; frames sampled on screen). Every
claim below checked on the project's own page plus at least one other source on 23 Dec 2026.

## 1. "Fresh Website SEO Process" (Ghulamalishorts) → standard + SEO rows 22-25
13 on-screen steps (full list comment-gated). Mapped in `00-hq/standards/fresh-site-seo-13-2026-12-23.md`.
New automatic checks in `00-hq/site/tests/seo_extra.py` (unique titles, site name, search/AI-search bots, redirects).
**Before → after on our own site:** 24 SEO problems found by the new rows → 0 (21 pages had no og:site_name; the
BotBhai page reused the home page's title and description, which tells Google the two pages are the same).
Not taken: Google Analytics (we use cookieless PostHog, A270), Google Business Profile for Kalpa Labs (it needs a
public address; Akhil's rule is never to show his).

## 2. Sellbird (Nick Saraev) → research only, nothing installed
ethanplusai/sellbird: about 12,300 stars, AGPL-3.0 (MIT up to 0.3.x as "Harvey"), v0.5. Finds businesses on
OpenStreetMap, reads their sites, verifies emails, writes and sends cold email from your mailbox after approval,
drafts replies, honours opt-outs, pause switch. Needs a Claude Pro/Max or ChatGPT plan driven through the CLI.
Verdict: **SKIP for now.** (a) It runs on a Claude or ChatGPT consumer plan; Akhil's rule is that worlds run on free
models, not Claude tokens, and explainx (Dec 2026) notes the README does not say whether this use fits the plan's
terms. (b) AGPL: fine to run as a tool, never copied into a sold product (CLAUDE.md rule 3). (c) Cold email in his name
reaches people, so each send needs his yes; Kalpa's legal rules (CLAUDE.md rule 4) already limit
how we reach people. **Ideas worth borrowing later (no code copied):** a model-free
pre-send check (merge tags left, banned words, too many links, undeliverable address) and one "pause all sending"
switch for the marketing autopilot.
Sources: github.com/ethanplusai/sellbird README; explainx.ai Sellbird risks post; scriptbyai.com write-up.

## 3. "20 Micro-interactions" (@davidm_ai, screenshot) → standard + kit
`00-hq/design/MICRO-20.md` (all 20 rows with a status) and the kit `micro.css` + `micro.js`: accordion, bell ring,
toast stack, undo countdown, slide to confirm, streak flame, swipe to delete. Our own code; the reel's source is
comment-gated. Tests: `test_micro.py` (static) and `test_micro_feel.py` (390 px, light/dark, reduced motion, CI).

## 4. "5 Claude plugins" (AIwithchan) → nothing new to add
| # | Tool | Facts (23 Dec) | Kalpa |
|---|---|---|---|
| 1 | obra/superpowers | MIT | already vendored and used (CLAUDE.md Workflow) |
| 2 | OmniRoute (cheaper-inference/OmniRoute) | about 95,800 stars, MIT, pushed today | **rejected 7 Nov (A172)**: headline free tokens rest on one-time grants and consumer-plan OAuth (terms risk); our own `00-hq/llm-router` covers routing |
| 3 | Graphify (Graphify-Labs) | Apache-2.0 | handled this morning (PR 218, docs map) |
| 4 | chrome-devtools-mcp (Google) | about 63,500 stars, Apache-2.0 (the reel says BSD-3; GitHub says Apache-2.0); usage statistics on by default, sends trace URLs to Google's CrUX API unless `--no-performance-crux` | LEARN: Playwright MCP + Lighthouse CI already cover our tests; if ever used, run with `--no-usage-statistics --no-performance-crux` |
| 5 | microsoft/markitdown | about 202,000 stars, MIT | LEARN: no PDFs to convert in our kit pipeline today; first pick if a kit needs an official PDF turned into Markdown |
