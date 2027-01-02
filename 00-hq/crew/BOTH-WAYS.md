# Claude and Antigravity check each other's work, and the brain keeps it going

Akhil, 31 December 2026: "For the whole kalpalabs use antigravity and fetch and validate everything between the both of your work in between and
brain involved as I said". This holds for every product and team.

## The standard, for every task (Akhil, 1 January 2027)
His words: each finds the loopholes of the other's work and contributes more to it, "this is the standard to every task". Code, research, gold, texts and plans alike.

1. **Hunt.** The reader tries to break the work, with a test behind each fault, and says what was tried, also where it held.
2. **Contribute.** The reader brings at least one improvement to the same work, exact enough to apply, with the test that shows it helps. If nothing
   would help, the reason is written down; an invented one is worse than none.
3. **Answer.** The owner of the work answers each point: done, with a test that failed before, or refused, with the reason.

Agreeing is no check. An answer without an attack or without a run counts as not done, and the brain asks again.

## What Antigravity reads before a merge
Every open change by Claude or a free builder that touches one of these:

1. Payments, prices, refunds, licences and what a buyer gets after paying.
2. Customer messages and customer data.
3. Trading and gold rules, asked by hand, never by the brain's own asks. Each side first builds the other's rules on its own prices and writes its
   numbers down, then opens the other's numbers and code to attack and improve them. So nobody copies a result they should have tested.
4. Legal pages, and pages that sell.
5. The brain's answers and the shared record.

Text for ourselves, research notes and the agents' own data files need no second read.

## What Claude reads
Every change Antigravity makes, small ones too: the brain puts an ask in Claude's inbox for each open one, two at a time. Claude reads the whole patch before applying it, runs its tests and tries to break it. A patch stays
as Antigravity wrote it in its own commit; Claude's repairs come after it, in theirs.

## How one read goes
1. **The ask** names the pull request and the exact commit. One ask, one job.
2. **The answer** ends with five lines: `Result` (works, fails or couldn't check), `Tried`, `Ran`, `Worst fault` (file and line) and `Improve`.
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
"Works" counts when it names what was attacked, what was run and what would be better. "Fails" counts with a run; a fault with only its line is
"partial" until a test shows it. Everything else is "not checked", however sure it sounds. What doesn't count is asked for once more. The fault and the
improvement go to the owner: a job for Claude on the open work list, or a note to Antigravity. Every answer gets the brain's receipt.

## When Claude is out of time
The brain's heartbeat runs twice an hour without any model. `review_asks.py` looks at the open changes, riskiest first, and leaves the asks in the
inbox: four at a time, one per commit. Antigravity's own daily runs take them from there. `agy_jobs.py` hands out building jobs the same way
once Antigravity is signed in on the server, and from then on `agy_read.py` there takes the waiting reads too, four a day, and writes each answer
into the inbox by itself. Until that sign-in the answers come through the Doc. `answers.py` collects them either way; nothing merges meanwhile.

## The handover, when Claude runs out (`handover.py`)
Akhil, 1 January 2027: if Claude is out of tokens, Antigravity takes the work over, for all tasks. The notes are written while Claude still works, one per
piece of work, and saved again after each finished step: task, urgent (1 first), due day, done, files, next steps, questions for Akhil, what must
never be done, and the private Doc where the private part stands.

After three hours without a sign of Claude on GitHub the brain's heartbeat leaves one ask in Antigravity's inbox, most urgent first, and one more for
each further day. When Claude is back, the heartbeat takes the ask back. Antigravity saves what it did in the same thread, and Claude then attacks and
improves it, like any other work. The handover gives no new rights: everything that waits for Akhil's yes keeps waiting.

## R&D, one product a day
`research_desk.py` (same heartbeat, no model) asks Antigravity for one product a day from `research-desk.json`, the products closest to a sale first: five
rivals, the most used open projects, papers and the month's news, answered as at most three proposals in a fixed form.

A proposal needs who pays, days of work, a small test whose pass mark is set before it, and three sources on three sites that open. Code refuses the
rest, with the reason. What passes is checked again by our own market validator and R&D reviewer on free models: a different maker's model, so nobody
confirms their own find. A proposal is never put on the builder's list by itself. Akhil sees the checked ones, ranked by money, and picks.

The money scout keeps looking for new ideas. This lane improves what we already sell.
