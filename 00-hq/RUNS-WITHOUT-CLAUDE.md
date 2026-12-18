# What keeps running when Claude usage runs out (18 Dec 2026)

Akhil, 18 Dec 2026: "Every world needs to run on workflows and etc not on Claude token; if my token burnt out still my
worlds need to function." On 18 Dec the Claude limit was hit and every Claude session stopped. This page lists, per
world, what does the daily work and whether it needs Claude.

**Short answer:** no world needs Claude to *run*. Websites, payments, bots, posts, trading checks and the 22-agent team
run on Netlify, GitHub Actions, the two free Oracle servers and free models (OpenRouter, Groq, Gemini, Cloudflare).
Claude is only used for *building and fixing* (threads, build sprint) and for 5 scheduled Claude tasks listed below.

## Per world

| World | Daily work | Runs on | Needs Claude? | Watched by |
|---|---|---|---|---|
| HQ website + Kalpa Bhai chat | pages, chat replies, callback saves | Netlify + functions; chat on Groq gpt-oss-20b → Groq qwen → OpenRouter free | No | worlds-health (hourly), smoke (6 h), daily-brief |
| b1 BotBhai | demo bot, add-ons page | Netlify | No | worlds-health |
| b3 Exam kits | shop, tracker, pay page, Razorpay functions, exam alerts | Netlify functions, `exam-alerts.yml` | No | worlds-health, smoke |
| b4 Tab Lifeboat | extension (runs in the buyer's browser), site, store listing, licence functions | Chrome Web Store, GitHub Pages, Netlify functions | No | worlds-health |
| b5 Telugu deals | pick + post deals | `deals-picker.yml`, `deals-poster.yml` (Cuelinks, tag kalpalabs-21) | No | worlds-health |
| b6 FinOps | site page, demo | static | No | (nothing live to watch) |
| b7 Trading Lab | gold bot on Oracle 1; Nifty paper bot; demo-vs-replay check | MT5 on Oracle; `b7-bot.yml`, `paper-trade.yml`, `gold-demo-daily.yml` | No | worlds-health (read-only SSH every hour) |
| b8 Micro-apps | QR + apps pages and checkout | Netlify (when deployed) | No | add a check once live |
| Agent team (22 agents) | task queue, drafts, reviews | `agents.yml` on free models, each job type with 3-4 providers as fallbacks (`00-hq/agents/runner.py`) | No | heartbeat (after every run), worlds-health |
| Marketing | daily posts drafted, cards sent | `promo-autopilot.yml` | No (public posts still wait for his tap) | worlds-health |
| Live robot rooms | CEO Room data | `live-rooms.yml` → Cloudflare D1 | No | worlds-health |
| Night-shift coder | one queued fix → draft PR, twice a day | Claude Code **program** on Oracle 2, driven by free OpenRouter models, not Anthropic | No Claude usage | its own Telegram line |
| On-time clock | starts agents, heartbeat, daily brief, worlds-health, live rooms, gold check | `kalpa-timer` on Oracle 2 | No | worlds-health "Backbone" |

## Claude scheduled tasks (these DO use Claude usage)

| Task | How often | Model | Free replacement | Action |
|---|---|---|---|---|
| Live robot rooms refresh | 8× a day | Opus | `live-rooms.yml` already does the same push (green 17 Dec) and the Oracle timer now starts it on time | **Pause** (pure duplicate) |
| Morning CEO brief (Kingdom game) | daily 07:47 IST | Sonnet | `worlds-health` 08:35 IST all-worlds note + `daily-brief` 21:00 IST on Telegram | **Pause** (game stats stop updating) |
| Build sprint | every 2 h, 24×7 | Opus | Night-shift coder on Oracle 2 (free models, draft PRs) + agents | **Pause or cut to once a day**; it is building, not running |
| Fact-check & audit | every 2 days | Opus | `kit-factcheck.yml`, Kalpa quality checks, agent reviews (free) | **Pause**; last run already failed on the usage limit |
| Gold bot demo week review | Fridays 18:00 IST | default | `gold-demo-daily.yml` now sends the full report on Fridays 22:00 IST | **Delete** after one Friday of the new report |
| Gold 6-month report | once, 25 May 2027 | Opus | keep (one run) | keep |
| Claude's own morning brief + check-ins | daily + 5× a day | app | Telegram notes above cover the worlds | keep (this is how Claude talks to you) |

## The new pieces (18 Dec 2026)

- `00-hq/tools/worlds_health.py` + `00-hq/status/health-checks.json`: one block of checks per world (pages, workflow
  freshness, free-model keys without spending tokens, gold bot over read-only SSH). Hourly Telegram only when a world
  breaks or recovers (repeat every 12 h while broken); one all-worlds note at 08:35 IST.
- `.github/workflows/worlds-health.yml`: runs it; GitHub cron is only the backup clock.
- `00-hq/n8n-oracle/kalpa_timer.py`: now also starts worlds-health (hourly), live-rooms (every 2 h) and gold-demo-daily
  (22:00 IST weekdays) on time. Takes effect after **Actions → n8n-oracle-deploy → Run workflow**.
- `gold-demo-daily.yml`: on Fridays sends the whole demo-vs-replay report as the weekly review.

## Only Akhil can do (phone is fine for the first two)
1. Claude app → Scheduled: pause "Live robot rooms refresh", "Morning CEO brief", "Fact-check & audit"; pause or slow
   "Build sprint" (or tell Claude to pause them for you).
2. Merge the pull request, then run **n8n-oracle-deploy** once so the timer picks up the new starts.
