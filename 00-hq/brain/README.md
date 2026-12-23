# Kalpa company brain (A540, 22 Dec 2026)

Akhil, 22 Dec 2026: "I don't want this dependency assign a brain like agent run it on Oracle server which solely purpose is
to make money and run company ... use all free open source and make it possible." That day Claude's usage limit stopped
every Claude task for about 3 hours.

**Short answer:** one small service, `kalpa-brain`, on the second free Oracle server (the n8n box). It keeps the company's
jobs healthy, ranks what stands between Kalpa and its next sale, starts safe jobs, and brings Akhil one Telegram tap for
anything that needs him. It uses free models only, then a local model, then plain rules, so it keeps working with zero
Claude usage and even with every free quota used up.

## What it does
| Job | When (IST) | What |
|---|---|---|
| Heal | every 15 min | newest failed run of a safe workflow on `main` (list in `config.json`): re-runs the failed jobs once, at most 2 a day per workflow; a run stuck over 150 min is cancelled and re-run; red on its last two runs (a real fault, not a flaky runner) is not re-run or started by the plan; still red → on Akhil's list |
| Watch | hourly | reads open PRs (mergeable? checks green?), red workflows, `money.json` / `money-loop.json` (which streams take money and what each waits on), agent queues; a PR that is not a draft, merges cleanly and has no red or running check gets a **Merge / Skip** card |
| Agents | hourly + 09:30 | checks every agent's work in the task queues (last 14 days): stars 1-5 = the judge's rubric score × the share not rejected (fewer than 3 tasks: not rated yet); flags agents at 2★ or below or with 40%+ rejected, money-world tasks waiting, tasks not started for 2 days, money-world drafts waiting for review; `/agents` shows it |
| Plan | 09:40 | the planner model ranks today's top 3 money blockers (only ids code found) and picks up to 3 jobs from the menu (`dispatch_allow`); code drops anything else; rules decide if no model answers; when money-world agent tasks are waiting it starts an extra agents run (3 tasks per world) so the agents work on what can earn first |
| Report | 20:45 | one short note: sales 7/30 days, money received, what it fixed, what is still red, cards waiting |
| Chat | always | **the existing Kalpa bot** (one bot, Akhil 22 Dec: "use existing bots and make those bots interactable"): type any question, or `/brain` `/queue` `/agents` `/plan` `/run <job>` `/brainpause` `/brainresume`; Yes / Skip on its cards; only Akhil's user id counts |

**First day on real data (dry run, 22 Dec 23:35 IST):** 43 agents active, 28 rated, average 3.1★; needs help: Deals ★
(10 of 12 rejected), Oracle ★ (6 of 8), Guard ★★ (7 of 13), Pixel ★★ (5 of 10), Sutra ★★★ (8 of 20); 3 money-world tasks
waiting and 59 money-world drafts waiting for review; 0 sales; 1 failed smoke run to re-run; 3 red workflows.

## Telegram Serverless front (optional, Akhil 22 Dec: "what about telegram serverless we can use that also")
With `TGCLOUD_BRAIN_TOKEN` saved, the brain's bot runs a small front on Telegram's own hosting (`serverless/tgcloud/`):
his taps and commands are answered the moment he sends them and kept for 30 days, `/status` and `/queue` answer from the
brain's last snapshot even while the Oracle server is down, and a watchdog every 30 minutes tells him once if the brain has
not checked in for 45 minutes (and once when it is back). The brain on Oracle syncs with it every minute (sends its cards
and notes through it, takes his taps). Models and GitHub work stay on Oracle: the Serverless runtime has no packages and no
secrets store. Telegram gives Serverless access by request in BotFather for now and publishes no price or quota yet
(checked 22 Dec 2026, see PR 178's notes). Turning Serverless on for a bot sets a webhook, which stops every getUpdates
reader of that bot, so this front is only for the day the whole Kalpa bot moves there together with the marketing cards'
handlers (PR 178's trial). Until then it stays off and the brain reads the Kalpa bot as below.

## One bot, two readers (how the brain shares the Kalpa bot)
Telegram lets one bot have either a webhook or getUpdates readers. The Kalpa bot has no webhook (promo-autopilot log, 22
Dec: "posting bot (TELEGRAM_BOT_TOKEN): @Kalplabsbot; no webhook"); the marketing autopilot reads it every 30 minutes and
confirms updates. The brain reads the same updates every 15 seconds **without confirming them** (short polls, no offset, so
it never cuts off the autopilot's read), remembers the newest update id it has handled, and takes only its own: plain
questions, its commands and its `bk:` card taps. Marketing taps (`ap:` `ch:` `ld:`) and `/status` `/pause` `/resume`
`/ship…` stay with the autopilot, which now skips `bk:` taps without answering them (`autopilot.py poll`).

## Google's free services
Google's free AI API is used three ways in the model chain (Gemini 3.8 Flash, Gemma 4 31B, Gemini 3.5 Flash-Lite), each
with its own free quota, so Groq running out never stops the brain. Google Cloud's always-free VM is not used: Google says
"A Google Cloud billing account is required to access the Google Cloud Free Tier" (docs.cloud.google.com/free, read 22 Dec
2026), and Kalpa only uses tiers with no payment method.

It does not replace what already runs: the Oracle timer still starts jobs on time, `oracle-backup.yml` still starts what the
timer missed, `ceo-autopilot.yml` still assigns the daily money tasks, `worlds-health` still checks pages. The brain sits
above them: it fixes failed runs, connects the money facts to the open decisions, and acts on Akhil's taps.

## Hard limits (in code: `Policy` in `brain.py`; repeated in the planner prompt; tested in `test_brain.py`)
- Never spends, moves or refunds money; no payment API is in its code at all.
- Never posts publicly or messages anyone: Telegram only to Akhil's private chat (a channel or group id is refused).
- Never signs, accepts terms, opens accounts, or changes secrets, settings or account security; it can only read the repo
  through an allowlist of GitHub read paths (no secrets or variables paths).
- Never pushes, deletes or edits files. Its only writes: re-run / cancel a run of a listed workflow, start a listed workflow
  on `main`, and merge a PR.
- A merge or a deploy workflow (`gated_dispatch`) happens only after Akhil taps **Yes** on that exact card, within 48 hours;
  a merge is pinned to the commit he saw and re-checked (still open, same commit, checks green) right before it runs.
- `never_touch` workflows (posters, promo, alerts, trading, store upload, schema, gold deploy...) are refused even if asked.
- Budgets: 30 writes, 40 model calls, 12 `/ask` answers, 3 plans a day. `/pause` (or `touch /var/lib/kalpa-brain/PAUSE`)
  stops every write at once; it keeps answering in Telegram.
- Repo text (PR titles, task names) is treated as data; the model can only pick ids from lists code built; links and
  secret-looking strings are stripped from anything it writes to Telegram.

## Models (best free first; details and sources in `00-hq/research/company-brain-2026-12-22.md`)
| Order | Model | Free limit (checked 22 Dec 2026) | Why |
|---|---|---|---|
| 1 | Groq `openai/gpt-oss-120b` | 100 requests + 200K tokens a day per model, 8K tokens/min | strongest free reasoning model with JSON output that answers on our key; fast |
| 2 | Google Gemini `gemini-3.8-flash`, then Gemma 4 31B, then Gemini 3.5 Flash-Lite | about 20 a day for Flash; Gemma and Flash-Lite much more (Google publishes no number) | another company, so a Groq outage does not stop it |
| 3 | Groq `qwen/qwen3.8-27b` | same as 1, own quota | Chinese open model, separate daily quota |
| 4 | SambaNova `gpt-oss-120b` | 20 a day | needs `SAMBANOVA_API_KEY` (free, no card) |
| 5 | Cloudflare `@cf/openai/gpt-oss-120b` | 10,000 neurons a day | needs `CLOUDFLARE_API_TOKEN` + account id |
| 6 | OpenRouter `nemotron-3-ultra:free` | 50 a day for all free models (shared with the agents) | often 429, so last hosted |
| 7 | Local `Qwen3-4B-Instruct-2507` (llama.cpp, CPU) | no quota | only on the 12 GB Ampere A1 box (`local_model.sh install`) |
| 8 | Plain rules | none | always works |
The brain uses about 2-6 model calls a day, so the agent team's quotas are barely touched.

## Files
`brain.py` (service, standard library only) · `config.json` (allowlists, schedule, limits, model chain) · `test_brain.py`
(38 offline tests) · `serverless/` (Telegram Serverless front + 6 node tests) · `kalpa-brain.service` (systemd: own user, 150 MB cap, read-only system, token via `LoadCredential`) ·
`install.sh` · `local_model.sh` · workflow `.github/workflows/brain.yml`.

## Switch it on (Akhil)
Nothing new to create: the brain talks through the existing Kalpa bot (@Kalplabsbot, secret `TELEGRAM_BOT_TOKEN`) that
already sends your alerts, and uses the server's existing GitHub token.
1. Merge the brain pull request. That installs it on the Oracle n8n box (`brain` workflow). Or Actions → **brain** → Run
   workflow → `install`.
2. Within a minute the Kalpa bot says "Kalpa brain is running in this bot". Type any question, or `/brain`.

Merge cards need the GitHub token on the server (`GH_DISPATCH_TOKEN`) to have **Contents: Read and write** and **Pull
requests: Read and write** as well as Actions (the same change the night-shift coder is waiting for). Until then a Yes tap
answers "GitHub refused the merge" and nothing changes; healing and starting jobs only need Actions.

Optional, for more free model room: `SAMBANOVA_API_KEY`, `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`.
Next step, the brain's own server with the no-quota local model (Oracle's unused Ampere A1, 2 Arm cores + 12 GB):
create the A1 (Ubuntu 24.04, 100 GB boot, same SSH key), set the GitHub **variable** `BRAIN_HOST` = its IP, then Actions →
**brain** → Run workflow → `install`, and again with `local-model`. The install stops the copy on the n8n box, so only one
brain runs. Full free-resources map and sizing: `00-hq/research/free-resources-map-2026-12-22.md`.

## Check it
- Actions → **brain** → Run workflow → `status`: memory, service state and the last 25 log lines.
- On the server: `systemctl status kalpa-brain`, `journalctl -u kalpa-brain -n 50`, actions log `/var/lib/kalpa-brain/actions.jsonl`.
- Tests: `python3 00-hq/brain/test_brain.py`.
