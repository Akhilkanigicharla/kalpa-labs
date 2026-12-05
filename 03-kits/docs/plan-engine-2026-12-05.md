# Tracker plan engine v2: a plan that fits the exam date and the size of each topic (5 Dec 2026)

Akhil, 5 Dec 2026: "Fix it for production." This note is the draft that was reviewed before building.

## What the app does today (read from `tracker-app/web/core.js`, not assumed)
- New topics a day = the load the student picked (Light 1, Normal 2, Intense 4).
- If an exam date is known (official, or the student's own), the pace is **raised** so the topics left fit into `days left − 14`, capped at 10 a day.
- A ticked topic comes back for revision after 1, 3, 7 and 21 days.

## What is wrong for a paying student
1. **One official line = one topic, whatever its size.** TS DSC SA has 147 lines over 220 characters (longest 1,405, about 60 items). "2 topics a day" then means anything from 20 minutes to a week.
2. **The pace is only ever raised, never spread.** UPSC CSE (101 lines) is "finished" in 50 days and IBPS RRB Clerk (10 lines) in 5 days, even when the exam is months away. After that the app has nothing new to give.
3. **The cap is silent.** If the date needs 23 topics a day the app shows 10 and never says the rest will not fit.
4. **No finish date.** The student cannot see where the plan ends.

## Change 1: day-size parts (build time, `build.py`)
- A line of 220 characters or less stays one topic.
- A longer line with no Telugu text is cut into parts of at most about 180 characters, only at a separator that already exists in the official text (`, ` `; ` ` – ` ` - ` `. `), never inside brackets.
- **Nothing is rewritten:** joining the parts gives the official line back, character for character (tested for every kit). The workbook and the official-coverage tests keep using the whole line.
- Each part is a topic of its own in the app (own tick, own revisions), shown as "Part 2 of 7" with the line's lead words so it keeps its context.
- Size is a proxy taken from the length of the official line. Official documents give no marks or hours per topic, so the app does not claim any.

## Change 2: days per topic (run time, `core.js`)
Words: a **sitting** = one day's work on one topic. `m` = sittings a day from the load (1 / 2 / 4). `D` = days left − 14 (the 14 days stay for revision and mocks, as today).
- **Date known, time is short** (`topics left > m × D`): as today, pace = `ceil(left / D)`, capped at 10. New: the app says so, and if even 10 a day does not fit it says how many topics will be left over.
- **Date known, time to spare:** each new topic gets `q = floor(m × D / left)` days, capped at 5. The student still does `m` sittings a day; the task reads "Day 2 of 3". The topic counts as studied (and revisions start) after its last day. `q` is fixed when the topic is started, so it does not jump about later.
- **No date:** as today (`m` new topics a day), plus a line asking for a date.
- **Finished early?** A button in the topic's help sheet marks it studied now.
- A **finish date** for the first round is shown in the plan card ("around", because it assumes the student keeps the pace).

## Honest limits (written, not hidden)
- Days per topic come from time available, not from a study of how long each topic takes.
- A thin official syllabus (IBPS RRB Clerk: 10 lines) stays thin; the cap of 5 days means its first round still ends early, and the app then points to mock tests and the mistakes list. Whether such kits are sold is Akhil's call.
- Telugu and Hindi labels are written by Claude, not yet read by a native speaker (C107).

## Saved data
Topic record gains `k` (sittings done), `q` (sittings planned), `kd` (day of last sitting). A topic in progress is `s = 1` with no first-study date, so no revision is scheduled until its last day. Old backups load unchanged. Import keeps the three fields only when they are whole numbers in range and a real date.

## Tests
- Node: plan numbers for short time, spare time, no date, exam day; in-progress topics over several days; undo on each kind of day; import of good and hostile values.
- Build: split keeps every character; parts within the cap; lines with Telugu are not split.
- Phone (390 px, light + dark): plan card, "Day 2 of 3", "Part 2 of 7", finished-early button, the too-little-time warning, long text does not push sideways.

## After the fresh review (one no-context reviewer, 5 Dec 2026) and a simulation
Accepted and built:
- **Short time closes open topics.** When the date leaves no room for extra days, a topic already started needs one more sitting, not its old number.
- **No finish date when it cannot fit**; the warning counts against the real days to the exam.
- **Import cross-checks:** `q` 2–5, `k` below `q` (or equal when closed), a real date; anything else is dropped. A record left "learning" with no date (old backups with a broken date) now shows as one day left instead of being stranded.
- **Safer cuts:** no cut after `e.g.`, `Dr.`, initials, `Art.`, a number, before a year (`15 August, 1947`), or inside a range (`1857 – 1947`, `Classes VI - X`); a comma followed by a capital is preferred over one inside a small list; brackets are cut only as a last resort.
- **Day 15 is not a one-day cram.** Study days = days left − 14, or half the days when under 28 are left.

Found by simulating a student who does every task, every day (not raised by the reviewer):
- **The flat cap of 5 revisions a day could never keep up.** Two new topics a day create about 8 revisions a day, so the waiting pile grew for the whole first round (106 topics, Normal: 47 waiting, up to 10 days late; 350 topics in 90 days: 315 waiting, 42 days late). The cap is now 1.5 × what the pace creates, never under 5, never over 20, and the plan card says how many revisions a day to expect. The same simulation now ends with 0 waiting and 0 days late at Light, Normal and Intense (node test).

Found while looking at the screens:
- **"My papers".** TS DSC School Assistant holds six subjects and a candidate takes one; TET and CTET hold Paper I and II (and Paper II has either/or sections); SSC CGL has the Statistics paper. The plan counted all of it (TS DSC SA: 593 topics instead of about 116). The student now unticks what they do not take (papers, and sections where the kit has either/or sections); those topics leave the plan and nothing is deleted. Kits in `build.py PICK` ask on the Today screen.

Not taken:
- "Do not split, give a long line more days instead": the student would still face a 1,400-character task and a useless video search. Parts stay.
- **Open point before the first sale:** part ids come from the text of the cut. Changing the cutter later would orphan saved ticks for split lines. No customer has the app yet; freeze the ids (a checked-in id list + test) before the tracker is sold.

## Second pass, same day (Akhil: "not friendly", "psychology of Japanese", "content with detailing")
The first build counted days but did not say what to do on them, and it spoke like a machine. Changed:
- **Every day with a topic has a job, taken from the kit's 10 sourced methods** (`research/study-methods-japan-china-2026-12-05.md`): Day 1 try real questions, then learn (過去問 kakomon); Day 2 say it aloud, then recall with the book closed (音読 ondoku); Day 3 solve past questions; Day 4 mistake notebook (错题本 cuotiben); Day 5 one timed round (公文 Kumon, plus point-and-say for OMR or CBT). One-day topics get all of it in one sitting; a studied topic shows how to revise (温故而知新). Text is worded for the exam: its name, negative marking, OMR or computer.
- The task says the job ("Day 2 of 4 · Say it, then close the book"); the topic's help sheet lists all its days with today marked, the method's home and name, and the free links on the day they are used.
- **Honest label in the app:** each method has a checked source; spreading them over the days is our own plan, not a research result.
- **Friendlier words** in English, Telugu and Hindi: a short line for the day ("Today: 2 topics and 3 short revisions. Old ones first, then the new. Small steps, every day."), good news when there is time, "do not panic" with clear choices when there is not, and one warning at a time on Today.
- **Still missing, said plainly:** "How to remember it" notes exist for TGPSC Group 2 (106) and Group 3 (70) only. The other kits show the method for each day but no topic-by-topic memory note yet.
