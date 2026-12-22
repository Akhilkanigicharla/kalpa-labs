# The money loop on autopilot (19 Dec 2026)

Akhil, 19 Dec 2026: "I want you to develop in such a way company run its self with all the agents even your tokens are out
like a company in autopilot which only goal to earn money."

**Short answer:** no step of the money loop needs a Claude session. Finding buyers, checkout, delivery, improving and
reporting run on GitHub Actions, the two free Oracle servers, Netlify functions and free models. What still waits is
(a) Akhil's own gates, which stay by his rules, and (b) a few steps nobody does yet (support inbox, affiliate earnings).
Machine-readable map: `00-hq/status/money-loop.json` (the daily CEO job reads it).

**Rule (Akhil, 19 Dec 2026: "Run everything on Oracle or n8n or GitHub"):** every product and every loop, old and new,
runs on the Oracle servers, n8n or GitHub Actions with free models, never on Claude. `00-hq/tools/test_no_claude_runtime.py`
fails Kalpa quality if a workflow, Oracle job or site function calls Claude or needs an Anthropic key. A new product
joins by adding its row to `money-loop.json` (all 6 steps, each marked free / gate / manual); the same test checks that.

## The daily CEO job (`ceo-autopilot.yml`, 09:10 IST)

| Step | What it does | Runs on |
|---|---|---|
| Read | real sales from the checkout's own records (Netlify Blobs, read-only: `sales_ledger.mjs`); opens each buy page to see if it takes money; agent queues; marketing swarm; deals posted; red workflows | GitHub runner |
| Decide | up to 3 tasks that most raise the chance of the next sale, picked by a free reasoning model from a fixed menu of agents (`recurring.json`); code refuses any pick that would deploy, publish, change a price, pay or read no file; if no model answers, simple rules pick | free models (`runner.py` "reasoning" route) |
| Assign | puts the tasks in the world queues as drafts; `agents.yml` works them within the hour | GitHub |
| Report | one money note to Akhil's private Telegram: sales today / 7 / 30 days, what takes money, what is closed and why, marketing state, red jobs, today's picks, his Post/Skip taps; `00-hq/log/ceo/<date>.md` + `00-hq/status/money.json` | GitHub |

Clock: Oracle timer (`kalpa_timer.py`); `oracle-backup.yml` starts it from GitHub if Oracle misses; `worlds-health`
warns if it has not run green for 28 h.

## Improve and ship without Claude: autoship (19 Dec 2026)

Akhil, 19 Dec 2026: "searching enhancing and updating and pushing into production all in automate jobs even your tokens out
the deployment must be happen". `00-hq/autoship/` finds improvements for the live site (Lighthouse, Kalpa checks, GitHub),
codes one small change at a time with free models, gates it (rules, Kalpa quality, sloplint, lighthouse, an independent
free-model review), merges it, and deploys once a day with a draft check and automatic rollback. Telegram `/shipoff`
pauses it; changes not made by autoship wait for `/shipgo`. Needs the `NETLIFY_AUTH_TOKEN` secret to deploy.

## Each way Kalpa earns, step by step

`free` = runs by itself on free tools · `gate` = waits for Akhil by his rule · `manual` = nobody does it yet

| Stream | Find buyers | Convert | Deliver | Support | Improve | Report | Takes money today? |
|---|---|---|---|---|---|---|---|
| Exam kits ₹199 (b3) | free: marketing swarm, exam alerts | free: Razorpay checkout | gate: kit email needs the mailer + 2 Netlify values | manual | free | free | No: KIT_SALES off until the kit email works |
| Photo Studio ₹99 / $4.99 (b2) | free | free: Razorpay / PayPal | free: unlock in the browser | manual | free | free | No: micro-apps PR + deploy; PayPal keys |
| PinVeil PIN pad (b8, planned) | free: once live | gate: plans and payments not set | free: web component in the browser | manual | free: pinveil.yml | free | No: built and tested, not live |
| Tab Lifeboat Pro (b4) | free: store listing | gate: payments to wire | free: licence key | manual | free | free | No: Google store review |
| Telugu deals (b5) | free: deals-picker | free: deals-poster (live) | free: the store delivers | free | free | manual: commission only in Cuelinks / Amazon dashboards | Yes (affiliate) |
| BotBhai for shops (b1) | free: lead lists + outreach drafts | gate: each message and call | manual: shop setup | manual | free | free | No: first shop owner |

## Changed on 19 Dec 2026

- **Daily CEO job** (above): `00-hq/tools/ceo_autopilot.py`, `00-hq/tools/sales_ledger.mjs`, tests, workflow, timer slot,
  health row.
- **Marketing packs get their own legal lane** (`team_watch.py` `PACK_CAP = 2` a day): on 18 Dec a finished pack waited
  15 hours because the 4 daily legal slots were used before it arrived, so no post could reach Akhil's Post/Skip card.

## Akhil's gates (kept on purpose)

| Gate | Why | How often |
|---|---|---|
| Public posts | his rule: each one waits for his Post or Skip tap in Telegram | a few taps a day |
| Turning a sales switch on | real money: he tests one real sale first | once per product |
| Payment keys, accounts, secrets | only he can sign in to Razorpay, PayPal, Netlify, Google | laptop time |
| Legal sign-off | terms, refunds and claims are his to accept (the AI legal review is not an advocate's opinion) | once per page |
| Merging code | nothing reaches the live site without his yes | a yes per pull request |
| No real-money trading | the gold bot stays on demo; Trading Lab is never sold | none |

## Not automated yet (and why)

- **Support inbox**: the support Gmail has no free agent reading it; a reply goes out in his name, so drafts would still
  wait for him.
- **Affiliate earnings**: Cuelinks and Amazon show commission only in their dashboards; no free API key is set for it.
- **Traffic**: no free analytics is live on the site, so the CEO job cannot see visitors yet.
