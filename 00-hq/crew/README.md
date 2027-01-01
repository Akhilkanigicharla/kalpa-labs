# The crew: Claude builds, Antigravity finds what is wrong (A620, 24 Dec 2026)

**Since 31 Dec 2026 Antigravity may build as well** (Akhil: "I want brain to work with and antigravity"): jobs from the open work list, back as
drafts. Design, Google's rules and the Google tools table: `00-hq/antigravity/README.md`. Its own work is reviewed by somebody else,
and it signs what it does in the shared record (`AGENTS.md`). The rule for reading each other's work, for all of Kalpa: `BOTH-WAYS.md`.

Akhil, 24 Dec 2026: "Work like this you do all the work antigravity act as review or adult or person who always finds problems or
loopholes is your code or system what ever and enhance it pass my instructions what I asked to antigravity you work and verify and
again show me final results".

## Who does what

| Who | Job | Costs |
|---|---|---|
| **Claude** | Plans and builds the hard work, answers every finding, fixes, tests, writes the final report | Akhil's Claude plan |
| **Free builder** (PR 257, open models on GitHub) | Small jobs with one test file, day and night | ₹0 |
| **Company brain and agents** (open models) | Planning, watching, drafts | ₹0 |
| **Google Antigravity** | The strict outside reviewer. Reads Akhil's own words and the work, and reports bugs, loopholes, security holes, false claims, missed asks and improvements. Builds jobs from the list as drafts. Never merges, deploys, messages or spends | Akhil's Google plan |
| **Stand-in reviewer** (`standin.py`) | The same job on free open models, whenever Antigravity isn't signed in or its week is used up | ₹0 |

## One job, start to finish

1. **Claim.** `python3 00-hq/crew/crew.py claim A621 --files 00-hq/sales/desk/` before editing. GitHub accepts one claim per job, so two
   builders never edit the same files. It runs out after 24 hours; `release` ends it sooner. The free builder's queue counts as busy.
2. **Build and test**, as always.
3. **Pack.** A job file holds Akhil's words exactly as he wrote them, what was built, how it was tested, the commit and the files,
   with the lines that call the new code (`path.py:700-745`); round one of our first job lost a finding to a missing caller.
   `review.py pack` turns it into one text with `REVIEWER.md` on top. It refuses to pack keys, tokens or real email addresses.
4. **Review.** Antigravity, or the stand-in (below). The answer is a list of findings; each must quote the line it is about.
5. **Take.** `review.py take JOB.json answer.txt`. A finding whose quote isn't in the file is marked NO QUOTE and needs no answer.
6. **Answer every real finding**: `fixed` with the test that failed before and passes now, `refused` with the reason, or `akhil`
   when only he can decide. Check the claim yourself first: reviewers are often wrong, and a wrong fix is a new bug.
7. **Second round** with the fixed code and the answers. At most **three rounds**. What is still open after that goes to Akhil.
8. **Report.** `review.py report JOB.json` prints it only when every finding is answered, every fix names its test and every
   critical or high finding has been looked at again. Then the pull request goes to Akhil's yes, as before.

## The open work list (24 Dec 2026)
Akhil: "I want our brain to run company when Claude is out of token". On 24 Dec every Claude session stopped for an hour with its
next steps only in its own head. Now each session saves them as it goes, on the branch `open-work`, outside `main` and any one session.

`python3 00-hq/crew/open_work.py save A621 --title "Sales desk" --next "answer finding 4" --pr 290` · `list` · `done A621`

| `--waits` | Who carries on | How |
|---|---|---|
| `builder` + `--spec task.json` | the free builder | its next start puts the task on its work list; refused at once, with the reason, when it is out of the builder's limits |
| `builder` | the free builder | a free reasoning model first turns it into one small task |
| `antigravity` | Google Antigravity | moved there and back by the heartbeat while it has room; don't set it yourself |
| `team` + `--world b4` | the free teams | joins that team's queue on its next run (twice an hour) |
| `claude` | the next Claude session | stays marked as waiting |
| `akhil` | Akhil | money, accounts, terms, secrets, legal, public posts, customer messages |

One file `<id>.json` per job (plus `state.json`, which stop was already handled). Stable: add fields, never rename one. `id` · `title` ·
`start` and `due` (days, IST: no free agent takes it before `start`; the list and the morning message say LATE after `due`) ·
`next` (steps left, the first is next) · `waits` · `status` (`open`, `done`) · `at`, `touched` (UTC) · optional `world`, `pr`, `owner`, `read`,
`spec` (a task as in `build-tasks.json`). Read it with `open_work.items(root)` or `list --json`; write only with `save` and `done`. Job `X` becomes
the builder's task `T-X` (`00-hq/autoship/queue.json`) or the team's `W-X` (`00-hq/tasks/<world>.json`); when `T-X` is merged, `X` closes itself.

When Claude's work stops for 40 minutes with its jobs open, `00-hq/tools/carry_on.py` (in every heartbeat) starts the builder at once
and sends Akhil one Telegram note: what goes on, what waits. The branch is public, so keys, addresses and phone numbers are refused.

## Which work gets reviewed

`review.py rank` lists the merged pull requests of the last 7 days, riskiest first (payments and trading 9, licences and secrets 8,
sales and messages 8, legal 7, databases 6, workflows 5). On 24 Dec it counted 90 merges in 7 days, 73 of them in risky places. No free allowance covers all of
that, so the rule is: **before merge** for payments, licences, customer messages and trading; the rest from the top of the list.

## Keep it safe in a public repo

This repo is public, and so are its Actions logs, downloads and caches.
- Job files, packs and answers never go into git, logs or pull requests until their security findings are fixed.
- The stand-in prints its answer only encrypted, for the session that asked (its public key is in the request).
- Antigravity gets the public code, review packs and one private Drive folder for notes and patches (Akhil set it up on 31 Dec 2026), never this
  repo's settings, secrets, Gmail or Telegram.

## The stand-in reviewer

```
openssl req -x509 -newkey rsa:3072 -nodes -keyout key.pem -out cert.pem -days 7 -subj "/CN=crew-review"
git checkout -b review/A621-r1 && mkdir -p 00-hq/crew/request     # request.json = the job file, cert.pem = the public key only
git add 00-hq/crew/request && git commit -m "review request" && git push origin review/A621-r1
```
`crew-review.yml` runs it. Copy the block between ANSWER-BEGIN and ANSWER-END from the log, then
`openssl cms -decrypt -inform PEM -inkey key.pem -in answer.pem`. Never merge a `review/` branch.

Two open models read each pack at the same time: the best hosted one that answers, and Qwen4-35B-A3B on GitHub's own machine, which has no
key and no daily or weekly limit. When every hosted one is used up, the job asks again at
05:37 IST, and at 07:13 and 09:43 because GitHub can skip a scheduled run (it did on 25 December).

24 Dec 2026, all on the old sales desk code (18 real problems known):

| Reader | Findings | Real | Time | Limit |
|---|---|---|---|---|
| GLM-5.3, OpenRouter free | 12 | 10 | minutes | 50 requests a day, shared with the agents |
| Qwen4-35B-A3B, 2-bit, capped thinking, GitHub machine, two runs | 12 and 9 | 7 different ones, 2 of them new | 37 and 33 min | none; 20 jobs at once, 6 hours each |
| Gemma 4 31B, Gemini API free | 11 | 4 | minutes | daily, often busy |
| GLM-4.7-Flash, Z.ai free, no thinking | 12 | 0 | 1 min after 5 refusals | "overloaded" most of the time |
| Qwen4 with long thinking, gpt-oss-20b, Gemma 4 26B 3-bit, Gemma 4 E4B, all on a GitHub machine | none | | 53 to 90 min, no answer | none |
| bandit and ruff (rules, no model) | 1 | 0 | seconds | none |

On real work, 24 and 25 December (sales desk, rounds 2 and 3): Qwen4 answered 2 of 3 times, in about 53 minutes. The miss was before its thinking was
capped. GLM-5.3 answered 1 of 6 times: three times it was used up for the day, once it ran out of room and once it was busy. With more room and longer waits it
answered in minutes, with 8 points, 4 of them real.

One run each except Qwen4, scored by the builder. Open-source review tools (alibaba/open-code-review, PR-Agent, Kodus, OpenCode) are wrappers: they bring no
model, so the model behind them sets the limit. Our loop already does their job.

Best hosted first: GLM-5.3 (found 86 of 250 planted bugs in Kodus's test of 21 Dec 2026; the best
closed model 144, Qwen3.8-27B 46), Gemma 4 31B, Qwen3.8-27B, GLM-4.7-Flash, gpt-oss-120b. So a clean stand-in review
is a second opinion, not proof. Send packs after 5:30 AM IST: Cloudflare and OpenRouter start their day at 00:00 UTC, and on 24 Dec every free
model was used up or busy by 6:45 PM.

## What Google allows (read 24 Dec 2026; page copies of 23-24 Dec)

| Question | Answer | Source |
|---|---|---|
| Free plan | Agent quota "refreshed weekly", Gemini Helium and Hydrogen models. Google prints no number. One tester's one-word prompt used 1.1% of a free week | antigravity.google/docs/plans, /pricing; dev.to/its-tahir (one person's test) |
| No install | Antigravity Web runs on Google's own cloud machine; free accounts since 20-21 Dec 2026 | antigravity.google/docs/remote-agents; digitaltrends.com, 21 Dec |
| India | Listed, 18 or older | /docs/faq |
| Paid | Google AI Pro, $19.99 a month: a 5-hour refresh, bigger models, jobs on a schedule | /pricing |
| Being called by another tool | "calling it as a tool or subagent from another harness" and headless `agy` are allowed. Not allowed: its sign-in inside other software, using it as a raw model feed, sharing or pooling accounts | /terms, section 6 |
| Business use on a personal account | **Unclear.** Nothing we read bans it; Google points companies with work accounts to business plans | /docs/faq |
| Training on our text | On unless "Enable Telemetry" is off. Google doesn't say where that is on the web | /docs/settings, /terms sections 3 and 5 |
| Penalty | Antigravity access can be suspended, with an appeal; the rest of the Google account is not affected, says Google | /docs/faq |

So the brain never uses Antigravity as a model, and there is one account only: Akhil's.

**Running it without Akhil's paste** needs the official `agy` program, signed in once by him, on the Oracle A1 server (not made yet; the small
servers have 1 GB). Google prints no memory need and doesn't say how long a sign-in lasts, so that gets its own test.
