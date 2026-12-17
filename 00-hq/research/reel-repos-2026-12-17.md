# Reel repos and tools, re-check of 17 Dec 2026

Research only. Nothing installed, run, signed up for or committed. Kalpa repo read (not edited) to see what was already decided.

## How this was checked (read first)

- **GitHub API was not reachable from this session** (`gh api` and plain `api.github.com` both returned 403 from the session's proxy), and the Firecrawl GitHub provider refused for lack of credits. So "last push" could **not** be re-read today.
- Stars, licence and "archived" below come from **GitHub repo pages fetched through WebFetch**, which served **stored copies** (copy date given as "page DD Mon"). Stars move daily, so treat them as approximate.
- **Second source:** Kalpa already checked most of these on 10 Dec 2026 with the GitHub search API (`00-hq/research/reels-2026-12-10.md`, "API 10 Dec"). Where both exist, both are given. "Last push" is the 10 Dec API value or "unverified".
- Pricing pages were fetched as stored copies dated 16-17 Dec 2026 (the provider's own pages).
- Licence rule applied: MIT/Apache/BSD/ISC copy with attribution; MPL/LGPL only as unmodified libraries; GPL/AGPL/no-licence/Commons Clause/proprietary never copied. Nothing on the owner's PC.

Verdicts: **ADOPT** (take something, say where) · **IN USE** (already in Kalpa) · **REFERENCE** (ideas only) · **SKIP** (why).

## 1. Reel repos

| Repo | Stars | Licence | Last push | Archived | What it is | Verdict |
|---|---|---|---|---|---|---|
| open-jarvis/OpenJarvis | 20.4k (page 6 Dec) | Apache-2.0 (verified) | unverified | No notice | "Personal AI, On Personal Devices": local-first agent framework; installers for macOS/Linux/WSL/Windows, desktop GUI | **REFERENCE.** Runs on a local device, so no install (rule 2; also skipped 20 Nov). Idea worth taking into docs only: its evals score cost, latency and energy **alongside** accuracy. That fits Kalpa's "best free model per task" choice in `00-hq/agents/runner.py` / LLM router: record cost-free-ness, latency and pass rate per job type when picking a model. |
| citrolabs/ego-lite | 20.7k (page 29 Oct); 27,258 (API 10 Dec) - reel's 27.2k matches the API | MIT for the repo files; the browser app is a separate download with its own terms | 10 Dec (API) | No notice | Desktop browser (macOS/Windows) for AI agents; repo holds the connector/skill, not the browser engine | **SKIP (stays rejected, AGENT-TOOLS.md s10).** Desktop install + gives agents your logged-in browser (Chrome logins/cookies). Benchmarks are self-reported. |
| garrytan/gstack | 143.4k (page 4 Dec) | MIT | unverified | No notice | Slash-command "virtual engineering team" skills + hooks for Claude Code/Codex | **IN USE.** `review` + `office-hours` vendored (A127); destructive-command guard trial A484 still open. Nothing new to take. Never run its install/telemetry scripts. |
| cursor/plugins (`pstack/`) | 13.5k (page 22 Oct) | MIT | unverified | No notice | Cursor's official plugin repo; `pstack` = Lauren Tan's "go deep first" agent-workflow skills | **IN USE.** 2 of ~60 pstack skills vendored 11 Dec (`principle-make-operations-idempotent`, `unslop`). Note: `dyl-stack` folder is built on pstack; not needed. |
| forrestchang/andrej-karpathy-skills | 237.5k (page 30 Nov) | MIT | unverified | No notice | One CLAUDE.md with 4 rules (think first, simplicity, surgical changes, goal-driven) | **IN USE (A300 done 27 Nov, commit 0edabbc; rules in CLAUDE.md).** New fact: the page now shows the repo as **multica-ai/andrej-karpathy-skills** (owner changed; old link still resolves). Rules unchanged. Optional tiny fix: CLAUDE.md attribution could name the new owner. **Flag:** 237k stars on 28 commits is an extreme ratio - popularity only, not quality. |
| mattpocock/skills | 329.3k (page 21 Nov) | MIT | unverified | No notice | 27 agent skills (engineering + productivity) | **IN USE** (`grill-me`, `grilling` in `skills-lock.json`). REFERENCE for `writing-for-agents` (could improve briefs to free-model agents) and `handoff`; `tdd`/`diagnosing-bugs` duplicate Superpowers. **Flag:** star count looks unusually high for a skills folder; unverified today. |
| rohitprasad-code/tredye-noti (Order Block Terminal) | 28 (API 10 Dec) | Reel says MIT; GitHub shows NOASSERTION (10 Dec) | 28 Nov (API 10 Dec) | unverified | Local Node dashboard for NSE F&O order blocks; needs broker token + Tredye login/cookie | **SKIP the app (unchanged).** Full name is `tredye-noti` (per 10 Dec check). Could not re-open today (GitHub profile blocked to the fetcher; guessed `tredye-notifier` 404s). Idea already queued as A476 (gold break-of-structure test). Education-only; not a scam signal, just tiny. |

## 2. The "20 Claude repos" list (reel links checked; deltas since 10 Dec in bold)

| # | Repo as typed | Real repo / status | Stars | Licence | Last push (API 10 Dec) | Verdict |
|---|---|---|---|---|---|---|
| 1 | anthropics/claude-code | OK | 159.3k (page 15 Dec) | **Proprietary**: "(c) Anthropic PBC. All rights reserved. Use is subject to Anthropic's Commercial Terms" | 10 Dec | IN USE (build sessions). Never copy code. |
| 2 | anthropics/claude-cookbooks | OK | 55.2k (page 25 Nov) | MIT | 10 Dec | REFERENCE (already). New folders `managed_agents`, `skills`, `claude_agent_sdk`. |
| 3 | anthropics/claude-quickstarts | OK | 19.0k (page 27 Oct) / 22,324 (API) | MIT | 10 Dec | REFERENCE (customer-support agent pattern for BotBhai). Calls paid Claude API: take the design only. |
| 4 | anthropics/claude-desktop-extensions | **Wrong link** (404). DXT renamed to MCPB; `anthropics/mcpb` redirects to **modelcontextprotocol/mcpb** | 2.2k (page 31 Oct) | Apache-2.0 for new code, existing code MIT (README) | 26 May | SKIP: desktop MCP installer (rule 2). |
| 5 | hesreallyhim/awesome-claude-code | OK | 56.8k (page 29 Oct) / 59,795 (API) | Not a standard licence (unverified terms) | 10 Dec | REFERENCE, link only; never copy text. Only collaborators can open PRs. |
| 6 | punkpeye/awesome-mcp-servers | OK | 96.9k (page 27 Oct) / 99,021 (API) | MIT | 9 Dec | REFERENCE (already 2nd place agents look for a free tool). Each pick still needs its own licence/safety check. |
| 7 | SuperClaude-Org/SuperClaude_Framework | OK (reel typed "SuperClaudeOrg") | 23.9k | MIT | 3 Dec | SKIP: Superpowers + gstack cover it; installs via pipx on a machine. |
| 8 | musistudio/claude-code-router | OK | 37.9k (page 27 Oct) / 38,560 (API) | MIT | 21 Nov | SKIP (idea kept): our LLM router + `runner.py` already route free models by job type. Supports OpenRouter, DeepSeek, Gemini, Kimi, Z.AI. Never use its Chrome login import. |
| 9 | eyaltoledano/claude-task-master | OK | 28.3k | **MIT + Commons Clause** (not open source; no selling/hosting) | 2 Dec | SKIP (4th check): licence blocks reuse in sold products; `tasks.js` covers it. |
| 10 | Doriandarko/claude-engineer | OK | 11.2k | README says MIT but **no licence file** (API 10 Dec) | 12 Dec 2024 | SKIP: stale 2 years; no licence file = do not copy. |
| 11 | parallaxsys/claude-swarm | **Dead link** (404 today and 10 Dec) | - | - | - | SKIP. Nearest real: affaan-m/claude-swarm (526 stars, MIT, last push 11 Feb 2026). |
| 12 | zebbern/claude-dev-tools | **Dead link** (404) | - | - | - | SKIP. Not a real project. |
| 13 | liuyoshio/mcp-compass | OK | 247 (page 27 Oct) / 259 (API) | MIT | 7 Jan 2025 | SKIP: 16 commits, stale. |
| 14 | anaisbetts/mcp-installer | OK | 1.5k | MIT | 26 Nov 2024 | SKIP (rejected 10 Dec): AI installs MCP servers unchecked; 12 commits, stale. |
| 15 | idosal/mcphub | **Wrong link** (404). idosal's real repo is **idosal/git-mcp** (8.5k, Apache-2.0); "MCPHub" is **samanhappy/mcphub** (2.7k, Apache-2.0) | - | - | git-mcp 8 May; mcphub 10 Dec | SKIP for now: mcphub needs an always-on server; git-mcp only if docs are missing. |
| 16 | continuedev/continue | OK | 36.3k | Apache-2.0 | 9 Dec | SKIP. **New: README (page 27 Oct) says the repo "is no longer actively maintained and is read-only".** Conflicts with the 9 Dec push in the API; treat as winding down. |
| 17 | cline/cline | OK | 70.9k | Apache-2.0 | 10 Dec | SKIP: editor agent on a PC (rule 2). |
| 18 | OpenInterpreter/open-interpreter | Moved (API 10 Dec: openinterpreter/openinterpreter) | 68.8k | Apache-2.0 | 9 Dec | SKIP. **New: now a Rust rewrite "based on Codex"; old Python version lives on as community fork endolith/open-interpreter.** |
| 19 | Aider-AI/aider | OK | 49.8k | Apache-2.0 | 22 May 2026 (slowing) | SKIP: same job as Claude sessions. |
| 20 | OpenDevin/OpenDevin | Renamed **OpenHands/OpenHands** (note: not All-Hands-AI any more) | 94.0k (page 22 Nov) | MIT (page; an enterprise folder under another licence is unverified) | 10 Dec | IN TRIAL: A475 (GitHub Actions + free OpenRouter model, draft PRs only) still open. Check the repo for any `enterprise/` folder licence before copying anything. |

**Wrong/dead links in the reel:** #4 (renamed, 404), #11 (404), #12 (404), #15 (404, wrong owner), #18 (moved), #20 (renamed). #7 typed without the hyphen.

## 3. Solo-startup tools (provider's own page, stored copies 16-17 Dec 2026)

| Tool | Genuinely free plan? | Key free limits (own page) | Works for an Indian sole proprietor? | Kalpa verdict |
|---|---|---|---|---|
| **n8n** | **Self-host: yes** (Community Edition, "the free edition", docs page). **Cloud: no free plan** - only a trial: 1,000 executions, 5 concurrent, 180 s timeout, 1 project, no card; trial length not stated. Paid from EUR 20/mo (annual). | Community lacks: SSO, Git version control, environments, external secrets, log streaming, sharing, team projects. Free licence key adds folders + debug in editor. | Yes (self-host). | **IN USE.** **Licence: Sustainable Use License (fair-code, not open source)**: use/modify for your own internal business, non-commercial or personal use; distribute only free and non-commercial; `.ee.` files need a paid Enterprise licence. So: OK to run Kalpa's own agents; **do not** sell n8n hosting or hand clients an n8n instance, and never copy n8n source into a sold product. Whether a paid product whose backend calls n8n counts as "internal business" is **unverified** (n8n's FAQ not fetched) - read it before BotBhai-for-clients relies on n8n. **Flag:** `kalpalabs.app.n8n.cloud` (LINKS.md) is on Cloud, which has no free plan: it is a trial and will stop; A374 move to the Oracle box is the right fix. |
| **Supabase** | Yes, $0. Card needed: unverified (page silent). | 2 active projects; 500 MB DB/project; 1 GB storage; 50k MAU; 5 GB egress (+5 GB cached); 500k edge function calls; **no automatic backups**; **paused after 1 week of low activity** (email a week before; restorable - page says 1 year in the text but its heading says 90 days, inconsistent). Pro from $25/mo. | Yes (in use). | **IN USE.** Keep `db-backup.yml` (free plan has no backups) and a daily keep-alive query on each free project. |
| **Claude** | Yes, Free plan (limited use per 5 h/week). **Claude Code is not on Free.** Pro $20/mo or $17/mo annual. No free API credits listed. | - | Yes. | **IN USE** (owner's plan). Not a free tool for agents: agents stay on OpenRouter/free models. |
| **Codex (OpenAI)** | ChatGPT **Free includes Codex "for quick coding tasks"** (subject to rollout); no numeric limits given. Plus $20/mo. API key use is paid. | Limits unverified. | Probably (ChatGPT is available in India; not checked for Codex specifically). | **REFERENCE.** Could be a free second coding agent in OpenAI's cloud, but needs an OpenAI login (laptop step) and limits are unstated. Not worth adding now; revisit only if Claude limits bite. |
| **Vercel** | Hobby is free, **but Terms s4: "You shall only use the Services under a Hobby plan for your personal or non-commercial use."** Vercel may remove Hobby deployments "with or without notice". | 100 GB transfer, 1M function calls, 4 CPU-h, 100 deploys/day. | Not for a paid product on Hobby. | **SKIP.** Kalpa sells, so Hobby is not allowed; Netlify stays. |
| **Stripe** | No monthly fee, but **Stripe support page: "Businesses from India are not able to sign up for a new Stripe account through our website"; invite-only.** | - | **No** (invite-only). | **SKIP.** Razorpay stays (in use). |
| **Resend** | Yes. Card: unverified (page silent). | 3,000 emails/month, **100/day**, 3 domains. Pro $20/mo for 50k. (Same as Kalpa's 8 Nov check.) | Likely (sending service, no country limit seen; unverified). | **REFERENCE / ready when needed.** Fits kit-delivery and receipt mail; needs DNS (SPF/DKIM) on kalpalabs.dpdns.org first (blocker noted 8 Nov). 100/day caps a launch spike. |
| **Framer** | Yes. | Free Framer subdomain only (**no custom domain**), 1,000 pages, 5 GB bandwidth, 500 AI credits/mo. Cheapest paid: Basic $10/mo. | Yes. | **SKIP.** No custom domain on free; Kalpa's site is on Netlify with its own domain. |
| **PostHog** | Yes, **"No credit card required."** | Monthly free: 1M analytics events, 5k session recordings, 1M flag requests, 1,500 survey responses, 100k exceptions; **1 project** on free; 1-year retention. | Yes. | **IN USE** (Tab Lifeboat). Note: free plan = 1 project, so all worlds share it; tag events by world. Session replay must not record payment/personal fields (DPDP). |
| **Cloudflare** | Yes (Workers Free). Card: unverified. | Workers 100k requests/day, 10 ms CPU/request; KV 100k reads + 1k writes/day, 1 GB; D1 5M rows read + 100k written/day, 5 GB, 10 DBs. Paid min $5/mo. Free CDN/DNS/WAF details not on the fetched page (unverified today). | Yes (in use). | **IN USE.** Workers Builds has no free tier listed: build in GitHub Actions and deploy, not in Cloudflare's builder. |

## 4. MetaTrader 5 build 6380

**Confirmed** on MetaQuotes' own release notes (metatrader5.com/en/releasenotes/terminal/2492): **Build 6380, published 3 Dec 2026**, title "Over 40 New AI Tools". Second source: Finance Magnates, 3 Dec 2026 (same facts; says it extends build 6030 from July, which added the built-in assistant and MCP for outside agents like Codex and Claude Code).

What it added (from the notes):
- **AI/MCP: "over 40 new tools"** so AI agents work "directly in the terminal": services, charts/templates, graphical objects, market depth, **trade checks** (margin, potential P/L, pre-screen orders "without sending real trade requests"), chart profiles, alerts, terminal status, news, test-result windows. MT5's MCP help page separately says an AI "executes and manages trades" through MCP, with user-set permissions.
- **Complex numbers:** new file read/write and string conversion functions; complex matrix support in many methods. (Reel claim confirmed.)
- **Matrix/vector:** several methods "optimized", plus stability fixes. **No speed figures given** - the reel's "speedups" is not quantified by MetaQuotes.
- **Strategy Tester:** many simulation fixes (first-day commission, Close By, Stop Out, rollovers, swaps, OrderCheck), tick generation and history fixes, better cache/memory. (Reel claim confirmed.)
- Also: MQL5 string constants up to 1M chars; ONNX GPU on CUDA 13/TensorRT 11; **minimum Wine 11 on macOS/Linux**; **breaking change: inherited struct alignment with `pack(N)` changed `sizeof`**.

Kalpa impact (checked in the repo, read-only):
- Gold bot runs MT5 on **wine-staging 11.22** (`07-trading/HANDOFF-gold-bot-2026-12-04.md`) - meets the new Wine 11 minimum.
- `grep` found **no `pack(` and no struct binary file I/O** in `07-trading` MQL code, so the alignment change should not affect the EA. Still re-run the replay/backtest once after the terminal auto-updates.
- Verdict: **REFERENCE.** The trade-check tools (margin/P&L without sending orders) could help the gold research agent on the demo account, but MCP can also place trades. Any agent hookup to the terminal stays off unless the owner says yes, and then read-only/check tools only, demo account, trading permission disabled. No new task without his word.

## 5. Flags

- **Star counts that look inflated or unusual (popularity only):** andrej-karpathy-skills 237.5k on 28 commits; mattpocock/skills 329.3k; gstack 143.4k. No scam signs found (real code, standard licences), but stars prove nothing about quality.
- **ego-lite:** vendor-run benchmarks; browser binary not in the repo; wants your logged-in Chrome data. Not a scam signal, but a security risk for Kalpa's rules.
- **Commons Clause (task-master)** and **proprietary (claude-code)** licences: never copy.
- **Continue** appears to be winding down (read-only notice).

## 6. Unverified today

Last-push dates (GitHub API blocked; 10 Dec values used); exact current star counts; tredye-noti licence file; OpenHands enterprise folder licence; whether card is needed for Supabase, Resend, Cloudflare free; Codex Free limits; n8n FAQ on using n8n inside a sold product; Cloudflare free-plan network features.

## Sources (fetched 17 Dec 2026, stored copies)

GitHub pages of each repo above; arxiv.org/abs/2605.17172 (OpenJarvis paper, submitted 16 May 2026; authors incl. Christopher Re, Azalia Mirhoseini); n8n.io/pricing; docs.n8n.io community-edition-features; n8n LICENSE.md; supabase.com/pricing and free-project-pausing docs; claude.com/pricing; learn.chatgpt.com/docs/pricing; vercel.com/docs/plans/hobby and vercel.com/terms; support.stripe.com "Stripe accounts are invite-only in India"; resend.com/pricing; framer.com/pricing; posthog.com/pricing; developers.cloudflare.com/workers/platform/pricing; metatrader5.com release notes 2492 and MCP help page; financemagnates.com (3 Dec 2026). Kalpa repo: `00-hq/research/reels-2026-12-10.md`, `00-hq/AGENT-TOOLS.md`, `CLAUDE.md`, `skills-lock.json`, `00-hq/ROADMAP.md`.
