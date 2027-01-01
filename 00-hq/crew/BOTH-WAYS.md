# Claude and Antigravity check each other's work, and the brain keeps it going

Akhil, 31 December 2026: "For the whole kalpalabs use antigravity and fetch and validate everything between the both of your work in between and
brain involved as I said". This holds for every product and team.

## What Antigravity reads before a merge
Every open change by Claude or a free builder that touches one of these:

1. Payments, prices, refunds, licences and what a buyer gets after paying.
2. Customer messages and customer data.
3. Trading and gold rules. A blind check: it gets the rules, never our results first. The brain's own asks leave gold out; a gold check is asked by hand.
4. Legal pages, and pages that sell.
5. The brain's answers and the shared record.

Text for ourselves, research notes and the agents' own data files need no second read.

## What Claude reads
Every change Antigravity makes, small ones too. Claude reads the whole patch before applying it, runs its tests and tries to break it. A patch stays
as Antigravity wrote it in its own commit; Claude's repairs come after it, in theirs.

## How one read goes
1. **The ask** names the pull request and the exact commit. One ask, one job.
2. **The answer** says works, fails or couldn't check, what was run and what came out, and the worst fault with its file and line.
3. **A finding counts when the other side has seen it happen.** "Might" is no finding. The builder answers each one: fixed, with a test that failed
   before, or refused, with the reason.
4. **A new commit makes the old read old.** The next read covers what changed.
5. After three rounds without agreement, both views go to Akhil in one short note.
6. **Nobody reads their own work**, and a read is never a yes. Merging, publishing, spending and messages to customers keep the rules they had.
7. With no answer after three days, the stand-in reader takes it (`README.md`, open models), and the pull request says that Antigravity hasn't read it.

## How it is recorded
Whoever did the reading writes one entry in the shared record (`00-hq/record`), or Claude writes it for Antigravity from its note, word for word on the result:

```
python3 00-hq/record/work.py add --who antigravity:"Google Antigravity" --known-by "Doc note <time>" --asked "Read PR 407 at <commit>" \
  --changed "nothing, a second read" --where PR407 --proof "<what was run>" --result works|fails|partial|unknown --next "<what is left>"
```
The builder's own entry then names the reader in `checked_by`. A read that found faults is recorded too, also when it says that Claude was wrong.

## Where the notes go
- **The shared inbox** (`BRIDGE.md`), on the branch `open-work`: public, so no private word goes there.
- **The private Drive Doc**, for patches and for as long as Antigravity can't write to GitHub. `doc_notes.py NOTES.txt` files its notes in the
  inbox, each one once; gold, and anything private, only as "the answer is in the Doc".
- **The shared record** reads the inbox: `answers.py` gives every ask and answer in the record's own form, so nobody writes them twice. An ask
  without an answer after three days stands there as "not checked".

## What an answer is worth (`answers.py`, twice an hour, no model)
"Works" counts when it names what was run. "Fails" counts with a run, or a file and its line. Everything else is "not checked", however sure it
sounds, and is asked for once more. A fault becomes a job for Claude on the open work list. Every answer gets the brain's receipt.

## When Claude is out of time
The brain's heartbeat runs twice an hour without any model. `review_asks.py` looks at the open changes, riskiest first, and leaves the asks in the
inbox: four at a time, one per commit. Antigravity's own daily runs take them from there. `agy_jobs.py` hands out building jobs the same way
once Antigravity is signed in on the server, and from then on `agy_read.py` there takes the waiting reads too, four a day, and writes each answer
into the inbox by itself. Until that sign-in the answers come through the Doc. `answers.py` collects them either way; nothing merges meanwhile.

## R&D, one product a day
`research_desk.py` (same heartbeat, no model) asks Antigravity for one product a day from `research-desk.json`, the products closest to a sale first: five
rivals, the most used open projects, papers and the month's news, answered as at most three proposals in a fixed form.

A proposal needs who pays, days of work, a small test whose pass mark is set before it, and three sources on three sites that open. Code refuses the
rest, with the reason. What passes is checked again by our own market validator and R&D reviewer on free models: a different maker's model, so nobody
confirms their own find. A proposal is never put on the builder's list by itself. Akhil sees the checked ones, ranked by money, and picks.

The money scout keeps looking for new ideas. This lane improves what we already sell.
