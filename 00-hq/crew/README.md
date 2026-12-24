# The crew: who builds what, and how they stay out of each other's way (A616, 24 Dec 2026)

Akhil, 24 Dec 2026: "I want to combine antigravity and Claude and make a powerful company what we are building we no or lower cost".

## Who does what

| Builder | Best at | Gets | Costs | Limit |
|---|---|---|---|---|
| **Claude** | hard design, money, legal and security code, checking others' work | anything touching payments, prices, legal pages, customer messages, trading, workflows; the final review of every Antigravity change | Akhil's Claude plan | the plan's usage limit |
| **Antigravity** (Google, Gemini models) | jobs that need a whole machine: install packages, build, run a browser, update libraries, fix a failing test, draft long study notes from official sources | `queue.json` here, inside the folders in `lanes.json` | ₹0 on the free plan | a weekly allowance; Google prints no number |
| **Free builder** (PR 257, GitHub + open models) | small jobs with one test file, day and night, no tap | `00-hq/autoship/build-tasks.json` | ₹0 | 3-4 files a job, 6 merges a day |
| **Company brain and agents** (Groq, Gemini API, OpenRouter) | planning, watching, drafts, reviews by a second model | `00-hq/tasks/*.json` | ₹0 | daily limits per model |

Pick from the bottom up: words go to the agents, a one-file job to the free builder, a whole-machine job to Antigravity,
and only what is left to Claude.

## What it could save (from `00-hq/log/tokens.csv`)

- 5 to 18 Dec 2026: 111 Claude build sprints. 55 of them wrote study notes (A418): 47% of the output tokens and 40% of the
  cached reads. That is the biggest block another tool could draft, with Claude only checking facts.
- An average sprint: about 20,000 output tokens, 142,000 new input and 6.5 million cached reads.
- Build sprints were paused on 18 Dec and today's Claude threads are not in that log, so today's saving is **unknown**. Each
  hand-over records time and Antigravity quota, and the reviewer adds Claude's tokens, so real numbers build up job by job.

## One job, start to finish

1. `python3 00-hq/crew/crew.py next` shows the job.
2. `python3 00-hq/crew/crew.py claim <id> --who antigravity`. If it is refused, stop. GitHub accepts one claim per job, so two
   builders can never hold the same one. A claim runs out after 24 hours.
3. Branch `agy/<id>` from the newest `main`. Change only the job's files. Run every check in the job.
4. Write `00-hq/crew/handover/<id>.md` from `handover/TEMPLATE.md`.
5. `python3 00-hq/crew/crew.py check <id>` must say "Ready to push."
6. Commit, push the branch, open a **draft** pull request into `main`. If you can't open one, push and say so.
7. On GitHub: Kalpa quality (every world's tests, secret scans, engineering checks) and Crew rules must be green.
8. Claude reads the diff, repeats the job's checks and finishes the job's `after` step. Nobody merges their own work.
9. After the merge: `python3 00-hq/crew/crew.py release <id> --who antigravity`.

Claude sessions claim too, before they edit files that others may touch:
`python3 00-hq/crew/crew.py claim A617 --who claude --files 03-kits/engine/`. Free builder: its waiting jobs in
`00-hq/autoship/queue.json` count as busy, and `crew.py busy <paths>` tells it what others hold.

**Known gap:** `main` has no branch protection (the agents push to it all day), and a personal GitHub repo can't let them
through while blocking one tool. So "never push to main" rests on the rule, on the hook that `claim` installs in that clone
and on review. Look at the commit list after the first Antigravity job.

## What Google allows (read 24 Dec 2026; copies fetched 23-24 Dec)

| Question | Answer | Source |
|---|---|---|
| Free plan | Agent quota "refreshed weekly", models Gemini Helium and Hydrogen. Google prints no number. One tester's one-word prompt used 1.1% of a free week, and the week starts at first use | antigravity.google/docs/plans, /pricing; dev.to/its-tahir (one person's test) |
| No install | Yes. Antigravity Web runs the agent on Google's own cloud machine ("Remote Agents"). Free accounts got it on 20-21 Dec 2026 | antigravity.google/docs/remote-agents; digitaltrends.com, 21 Dec |
| India | Listed. 18 or older | antigravity.google/docs/faq |
| Paid | Google AI Pro: $19.99 a month on Google's page, ₹1,950 in India (second-hand: swapbiswas.com, 23 Dec; Google's page showed no rupee price to us). Adds a 5-hour refresh, bigger models, and jobs on a schedule | antigravity.google/pricing |
| Running by itself | Headless `agy` and "calling it as a tool or subagent from another harness" are allowed. Not allowed: its sign-in inside other software, using it as a raw model feed, sharing or pooling accounts | antigravity.google/terms, section 6 |
| Repeating jobs in the cloud | Paid plans only ("Cloud Automations"). The pricing page also lists "scheduled tasks" under Free, so Google's own pages disagree | /docs/remote-agents, /pricing |
| Used for a business | **Unclear.** Personal Gmail accounts may use any individual plan, and nothing we read bans commercial work, but Google points companies with work accounts to business plans | /docs/faq |
| Training on our code | On unless turned off: "Enable Telemetry". The desktop app has it under Settings > Account, phones under Settings > Data & privacy. **Google doesn't say where it is on the web** | /docs/settings, /terms sections 3 and 5 |
| Penalty | Antigravity access can be suspended, with an appeal; Google says the rest of the Google account is not affected | /docs/faq |

So: the brain must never use Antigravity as a model. One account only: Akhil's.

## Three ways to run it

1. **Web, started by Akhil (now, ₹0).** He pastes one line, closes the laptop, and Google's machine works on.
2. **By itself on our server (later, ₹0).** `agy -p` on the Oracle A1 server once that exists, signed in once by Akhil. The
   terms allow it. Not on the small Oracle box: 952 MB is already shared by n8n and the brain. Google prints no memory need
   and doesn't say how long a sign-in lasts, so this needs its own test.
3. **By itself in Google's cloud (paid).** Google AI Pro. Only if the free week keeps running out, and only on Akhil's yes.

Not used: `agy` with our Gemini API key. It needs no sign-in, but it spends the same free quota that the brain already empties.

## Never give Antigravity
Keys, tokens, passwords, customer names or numbers, buyer files, Gmail, Drive or Telegram access. Leave its "Network secrets",
"Environment variables" and plugins empty. It needs this repo and nothing else.

GitHub access comes from a GitHub App called "Antigravity for GitHub", where one repository can be picked. Known fault: in an open
report from 3 Dec 2026 the project page kept saying "Not connected" after a good sign-in (google-antigravity/antigravity-cli
issue 2192, private repo, `agy` 1.5.23). If that happens, the job can still run, because the repo is public to read, but it can't
push; Claude then takes the change from the hand-over.
