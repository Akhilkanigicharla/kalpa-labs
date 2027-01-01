# Antigravity as a worker of the company (31 Dec 2026)

Akhil, 31 Dec 2026, 3:35 PM: "I want brain to work with and antigravity even if you two are out of token brain continuously need to work
so enhance brain with that capability". 3:38 PM: "As I purchased antigravity we can use some google tools also right check again and made
this possible use full potential of you and antigravity".

So Antigravity may now build too, not only review. Everything it builds comes back as a draft pull request with our tests run on it, and
the usual reviewer, checks and yes stand in front of `main`.

**State: built and tested with a pretend Antigravity. Not switched on: it needs Akhil's one sign-in on a server (`SIGN-IN.md`).**

## How a job runs

1. A job waits on the open work list (branch `open-work`) for the free builder, with a full task: files, change, test.
2. Twice an hour the heartbeat runs `carry_on.py`. While Antigravity's door is open it moves up to 3 of those jobs to it, first the ones the free
   builder already failed (`00-hq/crew/agy_jobs.py`). The builder's own list skips a job while it is there (`plan_tasks.hold`).
3. Every 30 minutes the server's timer runs `agy_worker.py`. It asks `agy usage --json` what is left. That is no model call.
4. With room, it runs Google's own `agy` once in a throwaway copy of this public repo, takes back only the job's own files, holds them to the
   free builder's rules (`00-hq/autoship/policy.json`), runs the job's test as a user that has no keys, and opens a draft pull request.
5. The result is written on the job: `pr`, or `tries` and `last` (the reason).

## When the limit is used up, or it is signed out, or the server is gone

| What is seen | What happens |
|---|---|
| The week's share goes faster than one seventh a day | Door shut until the even pace has caught up |
| Less than 25% of the week or 10% of the 5 hours is left (kept for Akhil's own use) | Door shut until Google's reset time; no job is started |
| The limit runs out in the middle of a job | The job is not blamed; door shut |
| Signed out | Door shut; one private note a day, 8:30 AM to 8:30 PM |
| Nothing heard from the server for 100 minutes | Counts as shut |
| 8 jobs done today | Door shut until 5:30 AM IST |
| A job is cut off in the middle (memory, restart) | Counts as one failed try |
| A job unanswered for 6 hours, or failed twice | Goes on to the next worker |
| Its draft is closed without a merge | The job goes to Claude; a merged draft closes the job |
| `/shipoff` | Every waiting job leaves at the next heartbeat |

Every waiting job then goes back to the free builder at the next heartbeat, or to Claude when the free builder already failed it. A job that
was tried here doesn't come in again. Nothing in the company waits for Antigravity. (Merge pull request 409 first: without it the builder still
drops jobs from its own full list, and a job that goes back there would lie still.)

## The job and the result (shared with the brain; add fields, never rename one)

`door-antigravity.json`: `status: "door"` · `state` (`open`, `no_room`, `signed_out`, `old_version`, `off`) · `left` (`weekly`, `5h`, 0 to 1) · `until` (UTC or null) · `at`.
The job is the one of `open_work.py` plus: `waits: "antigravity"` · `given` (when it went in) · `running` (being built now) · `pr` or `tries` + `last` (what came of it) ·
`back` + `moved` (when and why it left). To know whether a hard job may go there now: `agy_jobs.door_shut(door, now)` is `""`.

## What it can't see or do

- It sees this public repo and the job, nothing else. A job with a key, address, phone number or other private detail is refused first (`private.py`), and so is code that
  brings one back, Google's sign-in keys included.
- It has no GitHub token, model key or server password. Root holds the token and does the push.
- Its sign-in stays inside Google's program. Our code never reads, copies or prints it, and no other tool uses it.
- No bought credits (`useG1Credits: false` in every run), no web, no other tools, 30 minutes a job, one at a time.
  Eight jobs a day is our own ceiling, not Google's number: how many really run is set by what `agy usage` says is left.
- Not in its reach: payments, prices, legal text, workflows, the checks themselves, the site, the gold bot.

## What Google's pages say (read 31 Dec 2026)

| Question | Google's words | Page |
|---|---|---|
| May our program call it? | Allowed: "calling it as a tool or subagent from another harness", "using the Antigravity CLI in headless mode" | antigravity.google/terms, section 6 |
| What is not allowed | "using entitlements or credentials (such as OAuth tokens) provided by the Antigravity service" in other software; "act as a raw model proxy for an external agent loop"; "sharing, pooling, or reselling individual entitlements across multiple users" | same |
| So here | It does whole jobs with its own tools, through its own program, on Akhil's one account | |
| Our text | "We use Interactions to evaluate, develop, and improve Google and Alphabet research"; Akhil can turn it off with **Enable Telemetry** | /terms section 5, /docs/cli/settings |
| May its answers train our model? | **No.** Not allowed: using "AI-generated content from our services to develop machine learning models or related AI technology" | policies.google.com/terms |
| How much Pro gives | No number is printed. "Every 5 hours (up to a higher weekly limit)"; "Limits correlate with the amount of work the agent performs per prompt". A trial gets a "Lower trial entitlement" | /docs/plans, /pricing |
| At the limit | With overages off, "requests wait until baseline quota refreshes" | /docs/plans |
| Business use on a personal account | Not forbidden on any page we read, and not promised either. Company accounts have their own plans | /docs/plans |

## Google tools in the plan

| Tool | What a paid AI Pro plan gives | Company or automatic use | Job here | Needs from Akhil |
|---|---|---|---|---|
| **Antigravity** | A share every 5 hours, up to a weekly limit; Google prints no number | Allowed as above | Hard code jobs, drafts only | One sign-in on the server |
| **Colab** | 200 compute units a month, better graphics cards; not in a trial | Google's own `google-colab-cli` is for "headless automation, and AI agent integrations". Colab "prioritizes interactive compute"; remote control is barred only without paid units. Company use is not mentioned | Machine for training or testing an open model; never fed Google's answers | A sign-in for that program, when a training plan is ready |
| **Google Cloud credit** | $10 a month through the Developer Program | Allowed, normal cloud terms | None yet | Needs a billing account with a payment card, so spending could follow. Left out: "stay fully free" |
| **Flow** (video) | Monthly credits | Google "won't claim ownership"; videos made in India carry a visible mark. Automatic use not described | Short clips by hand | Check that Flow opens for his account |
| **Flow Music** | 10,000 credits | Commercial use rights are listed | Music for our videos | His press |
| **Gemini Notebook** | Higher limits | Not described | Reading long papers, by hand | Nothing |
| **Jules** | Closes on 31 Dec 2026 | | None | Nothing |
| **Gemini CLI** | Stopped for personal plans on 18 June 2026; Antigravity replaced it | | None | Nothing |

Sources: support.google.com/googleone/answer/14534406, research.google.com/colaboratory (terms and FAQ), github.com/googlecolab/google-colab-cli.
Akhil's plan is Google AI Pro (5 TB), since 25 December 2026 (his picture, 31 December). Whether it is a trial isn't shown there.

## Where it runs

The bigger free Oracle server (12 GB) doesn't exist yet (pull request 406 tries to make it). Until then: the second small server, 1 GB, beside the
night coder. **Not proven there**: Google doesn't say how much memory `agy` needs, so it gets 700 MB at most, and only a smoke
test that passes switches the timer on. If it doesn't
fit, the same steps are done once more on the bigger server.

`antigravity-worker.yml`: `look` (memory, disk, services; changes nothing), `link` (does the sign-in show a link), `install`, `install-agy` (also Google's program), `status`, `smoke`, `off`. Tests: `python3 00-hq/crew/test_agy_jobs.py`,
`python3 00-hq/antigravity/test_agy_worker.py`.

Not known until the first real run: memory, how many jobs a week holds, how long a sign-in lasts (Google doesn't say), and whether `agy` keeps
its sign-in in a file on a server without a desktop (`GEMINI_FORCE_FILE_STORAGE` comes from users' reports, not from Google's docs).
