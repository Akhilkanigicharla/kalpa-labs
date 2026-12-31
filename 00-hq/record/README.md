# The work record (since 31 Dec 2026)

One record that Claude, Antigravity, the brain, the agents and Akhil's decisions all write to, so the brain gives one
answer with its source, its date and its root cause, even when Claude and Antigravity are out of time.
The repo is public: nothing private goes here, not even encrypted. Akhil's wishes are written in neutral words.

## Work entry: `entries/<YYYY-MM-DD>/<id>.json`, one file each, never edited
Write one with `python3 00-hq/record/work.py add ...` (it refuses an entry that misses a field).

| Field | What it holds |
|---|---|
| id | time and writer, e.g. `20261231T104628Z-claude-c65a` (no counter, so writers never clash) |
| at | UTC time the entry was written |
| when | (optional) UTC time the change itself happened, when it differs from `at` |
| who | `kind` (claude, antigravity, brain, agent, sir, unknown), `name`, `known_by` (a session or job id, or "inferred"): what the writer claims; every commit carries one GitHub name |
| asked | the job id, or Akhil's wish in neutral words |
| changed | what changed, one line |
| where | PRs, files, servers |
| cause | the root cause of a problem, or empty; a "why ... fail/lose/empty" answer uses only this |
| purpose | what a change was for (a PR's "Before:" text), or empty; answers a plain "why" but never a failure's "why" |
| proof | commits, runs, files |
| checked_by | who checked it; never the writer; empty shows as "not checked yet" |
| result | works, fails, partial, unknown |
| replaces | the id of the entry it corrects; the old one no longer answers |
| next | the next step |
| known | seen or inferred |

## Fact: `facts/<key>.json`, every value it has had
One current value (or several marked disputed, all shown). Each value has unit, period, kind, source, checker, date and a
note. Real and simulated are different keys, so one never replaces the other; a question about results gives the real
figure first and names the simulated one as simulated. `python3 00-hq/record/work.py fact <key>` says it in one line.

## Questions: a model picks, code prints (pick.py)
- `ask.py "<question>"` (and the brain): a free model picks at most 3 ids from a short list (every fact and every entry
  with a cause or purpose, then the entries nearest the question, under 11,000 characters); code refuses any other id
  and prints the items itself; a model of another family answers yes or no. With no second family the answer says
  "not confirmed". With no model key, only an exact match answers. Lists are made by code: a day or today (India time,
  newest first, by a writer when the question names one), what is on sale (the checkout list), what waits on Akhil.
- `work.py fact <key>`: the value, unit, period, date, kind, source, checker and note.
- The answer's last line names the models that picked and confirmed. Who wrote an entry is printed with how that is
  known (a session or job id, or "inferred").
- `evalrun.py tune|unseen`: the 40-question test (record-eval.yml). A model outage counts as "no result", never right;
  the run fails below 18 right of 20 or with any wrong answer.

## The check on pull requests
`work.py check` in the hygiene job: every new entry must be valid; no entry may be changed, renamed or deleted (a
correction is a new entry with `replaces`); a fact may gain values but never lose or change an earlier one; and a pull
request that changes code must add an entry. A git error stops the check rather than passing it.
Warning only until 2 Jan 2027, then it fails the check. Agent queues, knowledge, logs and usage files are left out.

## Back-fill
`backfill.py 2026-12-25 2026-12-31` wrote one entry per merged pull request and per hand-made commit on main, all marked
inferred and not checked; a PR's "Before:" text is kept as its purpose. Commits made straight to main while Claude was at its weekly limit (25 Dec 10 PM to 31 Dec
2:30 PM IST) are marked "likely Antigravity"; the commits themselves carry only Akhil's GitHub name.
