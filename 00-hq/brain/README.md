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
| Heal | every 15 min | newest failed run of a safe workflow on `main` (list in `config.json`): re-runs the failed jobs once, at most 2 a day per workflow; a run stuck over 150 min is cancelled and re-run; still red → on Akhil's list |
| Watch | hourly | reads open PRs (mergeable? checks green?), red workflows, `money.json` / `money-loop.json` (which streams take money and what each waits on), agent queues; a PR that is not a draft, merges cleanly and has no red or running check gets a **Merge / Skip** card |
| Plan | 09:40 | the planner model ranks today's top 3 money blockers (only ids code found) and picks up to 3 jobs from the menu (`dispatch_allow`); code drops anything else; rules decide if no model answers |
| Report | 20:45 | one short note: sales 7/30 days, money received, what it fixed, what is still red, cards waiting |
| Chat | always | its own Telegram bot: `/status` `/queue` `/plan` `/ask <question>` `/run <workflow>` `/pause` `/resume`; only Akhil's user id counts |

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
| 2 | Gemini `gemini-3.8-flash` | about 20 a day (Google publishes no number) | different company, so a Groq outage does not stop it |
| 3 | Groq `qwen/qwen3.8-27b` | same as 1, own quota | Chinese open model, separate daily quota |
| 4 | SambaNova `gpt-oss-120b` | 20 a day | needs `SAMBANOVA_API_KEY` (free, no card) |
| 5 | Cloudflare `@cf/openai/gpt-oss-120b` | 10,000 neurons a day | needs `CLOUDFLARE_API_TOKEN` + account id |
| 6 | OpenRouter `nemotron-3-ultra:free` | 50 a day for all free models (shared with the agents) | often 429, so last hosted |
| 7 | Local `Qwen3-4B-Instruct-2507` (llama.cpp, CPU) | no quota | only on the 12 GB Ampere A1 box (`local_model.sh install`) |
| 8 | Plain rules | none | always works |
The brain uses about 2-6 model calls a day, so the agent team's quotas are barely touched.

## Files
`brain.py` (service, standard library only) · `config.json` (allowlists, schedule, limits, model chain) · `test_brain.py`
(33 offline tests) · `kalpa-brain.service` (systemd: own user, 150 MB cap, read-only system, token via `LoadCredential`) ·
`install.sh` · `local_model.sh` · workflow `.github/workflows/brain.yml`.

## Switch it on (Akhil, laptop, about 10 minutes)
1. Telegram → @BotFather → `/newbot` → name it (for example "Kalpa Brain"). Copy the token it gives you.
2. GitHub → kalpa-labs → Settings → Secrets and variables → Actions → New secret `BRAIN_BOT_TOKEN` = that token.
3. Open your new bot in Telegram and press **Start** (a bot can only message you after that).
4. Merge the brain pull request. That installs it on the Oracle server (`brain` workflow). Or run Actions → **brain** →
   Run workflow → `install`.
5. Within a minute the bot says "Kalpa brain is running". Send `/status`.

Merge cards need the GitHub token on the server (`GH_DISPATCH_TOKEN`) to have **Contents: Read and write** and **Pull
requests: Read and write** as well as Actions (the same change the night-shift coder is waiting for). Until then a Yes tap
answers "GitHub refused the merge" and nothing changes; healing and starting jobs only need Actions.

Without step 1-2 it still runs, sends its notes through the existing Kalpa bot, but cannot take taps (no Merge cards).
Optional, for more free model room: `SAMBANOVA_API_KEY`, `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`.
Optional, for the no-quota local model: create the Ampere A1 server (C109), then run the brain there with
`brain` workflow `install` and host = its IP, and once on that box `sudo bash ~/kalpa-brain/local_model.sh install`.

## Check it
- Actions → **brain** → Run workflow → `status`: memory, service state and the last 25 log lines.
- On the server: `systemctl status kalpa-brain`, `journalctl -u kalpa-brain -n 50`, actions log `/var/lib/kalpa-brain/actions.jsonl`.
- Tests: `python3 00-hq/brain/test_brain.py`.
