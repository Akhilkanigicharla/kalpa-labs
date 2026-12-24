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
| Plan | 09:40 | the planner model ranks today's top 3 money blockers (only ids code found) and picks up to 3 jobs from the menu (`dispatch_allow`); code drops anything else; **a second model from another family checks the plan and may only remove picks** (never add); rules decide if no model answers; when money-world agent tasks are waiting it starts an extra agents run (3 tasks per world) so the agents work on what can earn first |
| Knowledge | every 3 h | downloads the knowledge base when it changed (see below) |
| Report | 20:45 | one short note: sales 7/30 days, money received, what it fixed, what is still red, cards waiting |
| Chat | always | **the existing Kalpa bot** (one bot, Akhil 22 Dec: "use existing bots and make those bots interactable"): type any question and it answers from live facts plus the knowledge base, citing each source with its date; or `/brain` `/queue` `/agents` `/plan` `/run <job>` `/kb` `/brainpause` `/brainresume`; Yes / Skip on its cards; only Akhil's user id counts |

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

## Knowledge base (23 Dec 2026, Akhil: "teach the brain everything we build so far and line to line next onwards")
`kb_build.py` turns the repo into one SQLite full-text file (FTS5, BM25; standard library): every Markdown doc (products,
worlds, plans, decisions, research, standards, logs, agent drafts), Akhil's rules (`knowledge/owner-rules.md`), his open
CEO queue (ROADMAP), every open agent task, the shop's prices and every merged pull request. Each piece keeps its source
and date, and anything shaped like a key is redacted. Vendor code, node_modules and `.claude/` are left out.
`brain-kb.yml` rebuilds it every night (03:10 IST) and after every merge that changes docs, tasks or prices, and puts it
gzipped on the `brain-kb` data branch (one commit, replaced each time). The brain checks that branch every 3 hours and
downloads only a changed file; a broken or too-small file never replaces a good one. Search ranks Akhil's rules, his
queue, prices, merged PRs and standards above research, logs and agent drafts, and newer pieces above older ones; a
"what's pending for me" question always brings his open queue and the live red jobs and waiting cards.
First build (23 Dec): about 9,800 pieces from 1,676 docs, 95 open CEO-queue items, 587 open agent tasks, 18 prices,
plus the merged pull requests.

## Notion, the docs map and other free tools (23 Dec 2026, Akhil: "Use notion and other tools to help company brain")
- **Notion wiki (private):** with `NOTION_TOKEN` (the wiki's integration, already a GitHub secret for notion-sync; the deploy
  copies it to the server), the brain reads the wiki's pages (newest edits first, only changed pages, 25 per step) into
  a private search file on the server (`notion.sqlite`, never on GitHub: the repo is public). Answers then cite Notion pages
  too. It writes only to its own page, **Company brain**, under the wiki page: the daily plan, the day note and each
  Yes / Skip Akhil taps, so he can read them there. It creates that page once and can touch no other page or row
  (`notion.py`, tested).
- **Docs map (A550, PR 218):** the knowledge base stores which page links to which (`00-hq/tools/docs_map.py`); after the
  best hits, the brain follows those links one hop and adds the linked page's best matching piece.
- **GitHub:** merged PRs and open issues are in the knowledge base; open PRs, checks and runs are read live.
- **Razorpay checkout drop-off (PR 212):** when the Razorpay key is a GitHub secret, the nightly build adds counts per item
  (opened checkout and left / tried and failed / paid / refunded), never a buyer's details.

## Models: one route per job (23 Dec 2026, Akhil: "Use multi model company brain")
Built on the agent team's evidence (`00-hq/agents/runner.py` ROUTES, the 23 Dec bake-off, `00-hq/research/agent-quality-2026-12-22.md`).
| Job | Best first | Then | Why |
|---|---|---|---|
| plan | Groq `qwen/qwen3.8-27b` | gpt-oss-120b (Groq), Gemma 4 31B, Gemini 3.8 Flash, Cloudflare GLM 4.7 / gpt-oss, Flash-Lite, Z.ai GLM-4.7-Flash, local | reasoning: Qwen3.8 GPQA-Diamond 89.2 (vendor card); gpt-oss planned well live on 23 Dec |
| check | Gemma 4 31B | gpt-oss-120b, Gemini 3.8 Flash, Qwen, Z.ai GLM 4.7, Cloudflare, local (Nemotron 3 Ultra :free left OpenRouter, 24 Dec 2026); **never the planner's family** | a second opinion; judges favour their own family |
| ask | Google Gemini 3.8 Flash | Gemma 4 31B, Flash-Lite, Groq, Cloudflare (GLM 4.7 before gpt-oss: ~4x the answers per free neuron), Z.ai, local | long reading with sources: largest free context first; Gemma 4 31B won the 23 Dec bake-off and has the biggest free daily allowance; Groq's free 8K tokens a minute is too small for long questions |
A model whose context is too small is skipped, or its sources are cut from the least relevant end. Each model keeps its own
daily cap (`day_cap`, under its free quota, shared with the agents) and cools for an hour after an error (a day after a
daily-limit 429). Every route ends on the local Qwen3-4B (no quota) once the A1 box exists, then plain rules.

## Fast answers and the council (24 Dec 2026)
- Akhil: "getting very slow response". A timed question took 110 s: Gemma answered 503 (a wait and a retry), Z.ai a per-minute
  429 (20 s wait and a retry), and answers ran to 1,600 tokens. Now a question in the chat is `quick` (40 s per model, no
  second try, the next model at once), answers stop at 900 tokens, and Telegram is read every 3 s on its own thread while
  the minute jobs (heal, watch, plan, report, Notion) run on another (`serve.py`), so a plan never makes a question wait.
- Akhil: "setup andrew karpathy to our company brain". `/council <question>` runs Karpathy's llm-council method
  (github.com/karpathy/llm-council; no licence file, so `council.py` is our own code for the same three steps): three free
  models from three families answer, rank each other's answers with the authors hidden, and a chairman writes the final
  answer with [n] sources. 7 calls a question, all free models; `config.json` `council.per_day` (15) caps it.

## Files
`brain.py` (service, standard library only) · `util.py` (time, redaction, HTTP) · `models.py` (model routes) · `knowledge.py` (knowledge base search) · `talk.py` (answers, knowledge download, plan check, Notion hooks) · `notion.py` (wiki reader, its own page) · `config.json` (allowlists, schedule, limits, model chain) · `kb_build.py` (knowledge base) · `knowledge/owner-rules.md` · `test_brain.py` + `test_models.py` + `test_knowledge.py` (62 offline tests with `test_notion.py`; `python3 test_brain.py` runs all) · `testkit.py` (fakes) · `serverless/` (Telegram Serverless front + 6 node tests) · `kalpa-brain.service` (systemd: own user, 150 MB cap, read-only system, token via `LoadCredential`) ·
`install.sh` · `local_model.sh` · workflows `.github/workflows/brain.yml` and `brain-kb.yml`.

## Switch it on (Akhil)
Nothing new to create: the brain talks through the existing Kalpa bot (@Kalplabsbot, secret `TELEGRAM_BOT_TOKEN`) that
already sends your alerts, and uses the server's existing GitHub token.
1. Merge the brain pull request. That installs it on the Oracle n8n box (`brain` workflow). Or Actions → **brain** → Run
   workflow → `install`.
2. Within a minute the Kalpa bot says "Kalpa brain is running in this bot". Type any question, or `/brain`.

Merge cards need the GitHub token on the server (`GH_DISPATCH_TOKEN`) to have **Contents: Read and write** and **Pull
requests: Read and write** as well as Actions (the same change the night-shift coder is waiting for). Until then a Yes tap
answers "GitHub refused the merge" and nothing changes; healing and starting jobs only need Actions.

Optional, for more free model room: `ZAI_API_KEY` (Z.ai GLM-4.7-Flash, free), `CLOUDFLARE_D1_TOKEN` (needs Workers AI Read + Edit) + `CLOUDFLARE_ACCOUNT_ID`. SambaNova was dropped on 24 Dec 2026: it now needs a card.
Next step, the brain's own server with the no-quota local model (Oracle's unused Ampere A1, 2 Arm cores + 12 GB):
create the A1 (Ubuntu 24.04, 100 GB boot, same SSH key), set the GitHub **variable** `BRAIN_HOST` = its IP, then Actions →
**brain** → Run workflow → `install`, and again with `local-model`. The install stops the copy on the n8n box, so only one
brain runs. Full free-resources map and sizing: `00-hq/research/free-resources-map-2026-12-22.md`.

## Check it
- Actions → **brain** → Run workflow → `status`: memory, service state and the last 25 log lines.
- On the server: `systemctl status kalpa-brain`, `journalctl -u kalpa-brain -n 50`, actions log `/var/lib/kalpa-brain/actions.jsonl`.
- Tests: `python3 00-hq/brain/test_brain.py`.
- Knowledge base: Actions → **brain-kb** → Run workflow; in Telegram `/kb` says what it holds and when it was built. Locally: `python3 00-hq/brain/kb_build.py /tmp/kb.sqlite` then `BRAIN_KB=/tmp/kb.sqlite python3 00-hq/brain/brain.py ask "what's pending for me?" --dry-run`.
