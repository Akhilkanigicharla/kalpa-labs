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
| cause | the root cause, or empty; a "why" answer uses only this |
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

## Questions answered by code
- `work.py fact <key>`: the value, unit, period, kind, source, checker and date.
- `work.py who "<words>"`: who changed it and when, with how the writer is known.
- `work.py why "<words>"`: the recorded root cause; with none it says so and a job to find it is needed. No guessing.

## The check on pull requests
`work.py check` in the hygiene job: every new entry must be valid, and a pull request that changes code must add one.
Warning only until 2 Jan 2027, then it fails the check. Agent queues, knowledge, logs and usage files are left out.

## Back-fill
`backfill.py 2026-12-25 2026-12-31` wrote one entry per merged pull request and per hand-made commit on main, all marked
inferred and not checked. Commits made straight to main while Claude was at its weekly limit (25 Dec 10 PM to 31 Dec
2:30 PM IST) are marked "likely Antigravity"; the commits themselves carry only Akhil's GitHub name.
