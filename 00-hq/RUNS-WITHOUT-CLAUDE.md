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
| b5 Telugu deals | pick + post deals | `deals-picker.yml`, `deals-poster.yml` (Cuelinks, tag kalpalabs21-21) | No | worlds-health |
| b6 FinOps | site page, demo | static | No | (nothing live to watch) |
| b7 Trading Lab | gold bot on Oracle 1; Nifty paper bot; demo-vs-replay check | MT5 on Oracle; `b7-bot.yml`, `paper-trade.yml`, `gold-demo-daily.yml` | No | worlds-health (read-only SSH every hour) |
| b8 Micro-apps | QR + apps pages and checkout | Netlify (when deployed) | No | add a check once live |
| Agent team (22 agents) | task queue, drafts, reviews | `agents.yml` on free models, each job type with 3-4 providers as fallbacks (`00-hq/agents/runner.py`) | No | heartbeat (after every run), worlds-health |
| Closing agent drafts | after every agents run | `closer.py` in the `agents.yml` editor job: code checks (missing file, stale repeat, invented claims, legal answer) plus a free judge from another model family; public copy still waits for legal and Akhil's Post/Skip | No | closer usage file, REVIEW-QUEUE.md |
| Marketing | daily posts drafted, cards sent | `promo-autopilot.yml` | No (public posts still wait for his tap) | worlds-health |
| Live robot rooms | CEO Room data | `live-rooms.yml` → Cloudflare D1 | No | worlds-health |
| Private dashboard and game | fresh numbers, the brain claims quests with proof | `office.yml`, every hour right after `worlds-health` (started by the Oracle timer); GitHub cron is the backup | No | worlds-health; no green run for 5 h: it starts one itself |
| **Free builder** (24 Dec 2026) | takes the most important task from `00-hq/autoship/build-tasks.json`, builds it, runs its tests, passes Kalpa quality and a second model's review, merges; writes new small tasks from the ROADMAP when fewer than 3 wait | `autoship.yml`, ten times a day from the Oracle timer; hosted free models, then gpt-oss-20b on the runner itself when every quota is used up | No, and no tap (going live still follows Akhil's live rules) | worlds-health, `night-report.yml` 08:15 IST |
| **Open work list + stop note** (24 Dec 2026) | keeps every Claude job's next step on the branch `open-work`; when Claude stops, starts the free builder and tells Akhil what goes on | `heartbeat.yml` → `00-hq/tools/carry_on.py`, about twice an hour | No | heartbeat |
| Night-shift coder (spare) | one queued fix → draft PR, twice a day | Claude Code **program** on Oracle 2, driven by free OpenRouter models, not Anthropic | No Claude usage | its own Telegram line |
| On-time clock | starts agents, heartbeat, daily brief, worlds-health, live rooms, gold check | `kalpa-timer` on Oracle 2 | No | worlds-health "Backbone" |

## What did not run without Claude, and what changed (24 Dec 2026)

On 23-24 Dec Claude was out from 9 PM to 2:30 PM IST. The free jobs kept running (200 runs), but no build task was finished: building,
fixing and merging only happened in Claude sessions, the midnight site deploy was a Claude routine, autoship had never merged a
change, and the spare coder had one task it could not do. Green runs are not finished tasks. Since then the free builder above does
the building, the teams leave part of the free quota for it (`00-hq/agents/quota_share.py`), and the morning report counts only finished
work. Still only in Claude sessions: large rebuilds of a whole product. The builder does small steps (at most 4 files, 450 lines).

## Claude scheduled tasks (these DO use Claude usage)

| Task | How often | Model | Free replacement | Action |
|---|---|---|---|---|
| Live robot rooms refresh | 8× a day | Opus | `live-rooms.yml` already does the same push (green 17 Dec) and the Oracle timer now starts it on time | **Paused 18 Dec** (pure duplicate) |
| Morning CEO brief (Kingdom game) | daily 07:47 IST | Sonnet | `worlds-health` 08:35 IST all-worlds note + `daily-brief` 21:00 IST on Telegram | **Paused 18 Dec** (game stats stop updating) |
| Build sprint | every 2 h, 24×7 | Opus | Night-shift coder on Oracle 2 (free models, draft PRs) + `coder-backup.yml` + agents | **Paused 18 Dec**; it is building, not running |
| Fact-check & audit | every 2 days | Opus | `facts-audit.yml` (free models, every 2 days) | **Paused 18 Dec**; last run already failed on the usage limit |
| Gold bot demo week review | Fridays 18:00 IST | default | `gold-demo-daily.yml` now sends the full report on Fridays 22:00 IST | **Delete** after one Friday of the new report |
| Gold 6-month report | once, 25 May 2027 | Opus | keep (one run) | keep |
| Claude's own morning brief + check-ins | daily + 5× a day | app | Telegram notes above cover the worlds | keep (this is how Claude talks to you) |

## Free backups for the paused Claude tasks (18 Dec 2026, Akhil: "Yes build it I will pause those")

The Oracle timer is the first clock; when a job fails in 2 hourly checks in a row, `worlds-health` starts it from GitHub
with GitHub's own token and tells Akhil on Telegram. Free runners and free models only; no Claude usage anywhere.

| Paused Claude task | Free job now doing it | First clock | Backup when it fails twice |
|---|---|---|---|
| Live robot rooms refresh | `live-rooms.yml` (D1 push) | Oracle timer, every 2 h 08:41-22:41 IST | GitHub starts `live-rooms.yml` (cooldown 2 h) |
| Morning CEO brief | `worlds-health` all-worlds note | Oracle timer 08:35 IST | GitHub cron 08:33 IST, then any hourly check after 09:30 IST sends it |
| Build sprint | night-shift coder (`00-hq/oracle-coder`, free OpenRouter models, draft PRs) | systemd on Oracle 2, 08:00 + 20:00 IST | `coder-backup.yml`: same coder on a GitHub runner (cooldown 12 h) |
| Fact-check & audit | `facts-audit.yml` + `00-hq/tools/free_audit.py` (Gemini with Google Search → Groq → OpenRouter) | Oracle timer, even days 12:05 IST | GitHub starts it when it has not run for 50 h (cooldown 24 h) |
| (the clock itself) | Oracle `kalpa-timer` | systemd every 5 min | GitHub starts `agents.yml` when the timer has started nothing for 2 h |

## The new pieces (18 Dec 2026)

- `00-hq/tools/worlds_health.py` + `00-hq/status/health-checks.json`: one block of checks per world (pages, workflow
  freshness, free-model keys without spending tokens, gold bot over read-only SSH). Hourly Telegram only when a world
  breaks or recovers (repeat every 12 h while broken); one all-worlds note at 08:35 IST.
- `.github/workflows/worlds-health.yml`: runs it; GitHub cron is only the backup clock.
- `00-hq/n8n-oracle/kalpa_timer.py`: now also starts worlds-health (hourly), live-rooms (every 2 h) and gold-demo-daily
  (22:00 IST weekdays) on time. Takes effect after **Actions → n8n-oracle-deploy → Run workflow**.
- `gold-demo-daily.yml`: on Fridays sends the whole demo-vs-replay report as the weekly review.

## Oracle first, GitHub as the backup (18 Dec 2026)
Akhil, 18 Dec: "pause all the CEO update jobs, they are handled in Oracle; GitHub checks the availability of the Oracle
jobs, and if they are not available, triggers them with no tokens burned".
- **Paused by Claude on 18 Dec 2026 (17:53 IST):** Live robot rooms refresh, Fact-check & audit, Build sprint and Morning
  CEO brief. The one-time Gold 6-month report (25 May 2027) stays on. To turn one back on: Claude app → Scheduled →
  that task → Resume (or ask Claude).
- **One clock, one backup:** the workflows in the Oracle timer's list (agents, heartbeat, worlds-health, live-rooms,
  daily-brief, gold-demo-daily, facts-audit) lost their own GitHub crons, so nothing runs twice (worlds-health keeps
  only its 08:33 IST daily-note cron). `oracle-backup.yml` runs about every 15 min: for each workflow it finds the
  newest slot the timer should have started (15 min to 6 h ago); if no run was started since, Oracle missed it and
  GitHub starts it once (`00-hq/tools/oracle_backup.py`, reusing the timer's own schedule). Free: GitHub API reads,
  no Claude, no model calls. Every run that happens is a real run, so a failed job is never hidden by a skipped one.
- worlds-health's "Backbone" row still warns on Telegram when the Oracle timer has started nothing for 2 hours (starts
  made by GitHub's own backups no longer count as the timer).
- The night-shift coder has its own GitHub backup (`coder-backup.yml`, see the table above).

## The money loop (19 Dec 2026)
The daily CEO job (`ceo-autopilot.yml`, 09:10 IST) reads real sales, gives the agent teams up to 3 money tasks on free
models and sends the money note. Every way Kalpa earns, step by step, and Akhil's gates: `00-hq/MONEY-LOOP.md`.

## The company brain (22 Dec 2026)
Akhil, 22 Dec 2026, after Claude's limit stopped every Claude task for about 3 hours: "I don't want this dependency".
`kalpa-brain` (`00-hq/brain/`) runs on Oracle 2 all the time with free models, then a local model, then plain rules: it
re-runs failed safe jobs, ranks the blockers between Kalpa and its next sale, starts menu jobs, sends a day note, answers
plain questions and `/brain` in the existing Kalpa bot, and merges a PR or starts a deploy only after Akhil taps Yes on that card.
Switch-on (merge only): `00-hq/brain/README.md`.

## Only Akhil can do (phone is fine)
1. ~~Pause the 4 Claude scheduled tasks~~ (Claude did it on 18 Dec 2026).
2. Merge the pull request, then run **n8n-oracle-deploy** once so the timer picks up the new starts.
