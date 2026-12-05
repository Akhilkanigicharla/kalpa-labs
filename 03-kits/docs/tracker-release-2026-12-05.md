# Exam tracker: release record, 5 Dec 2026

Akhil, 5 Dec 2026: "Font is good now prepare full and final production grade tracker." This is what was checked, what was fixed on the way, and what is honestly still open. Nothing is deployed; going live needs Akhil's "go" for the tracker.

## What the student gets
- One offline phone app per exam (28), in English, Telugu and Hindi, light and dark.
- A plan that fits the exam date: days per topic when there is time, a plain warning when there is not, the last 14 days kept free.
- A job for each day with a topic (try real questions and learn, say it and recall, solve past questions, mistake notebook, timed round), worded for the exam.
- Long official syllabus lines in day-size portions; "My papers" for kits with either/or papers.
- Revisions after 1, 3, 7 and 21 days that a steady student can keep up with; mistake notebook; mock tests; timer; backup.

## Checks run for this release
| Check | Result |
|---|---|
| Logic tests (`core.test.js`) | 46 pass |
| Phone tests, 390 px, light + dark (`test_app.py`) | 52 pass |
| Every kit x English/Telugu/Hindi x 7 screens + topic sheet, Telugu also in dark: tap size, nothing covered or off-screen, no clipped text, no sideways scroll, no script errors | 864 checks, 0 problems (run by hand; a 28-kit slim version is now a test) |
| axe-core, WCAG 2 A/AA + best practice, 8 screens x 4 language/theme sets | 0 violations (1 found and fixed: the page had no h1) |
| Keyboard only: tab order, Enter ticks, Escape closes, focus returns | pass (1 found and fixed: a tick threw the focus away) |
| A year of use simulated on all 28 real kits x 3 loads x steady / half-hearted / chaotic student (252 runs) | 0 crashes, 0 broken numbers; steady students finish the first round before the last 14 days and reach every revision |
| Official dates re-read today | GATE 2027, TGPSC, SSC CGL: kit matches |
| Engineering checks (`eng_check.py b3`) | exit 0 |
| Topic ids frozen (A405) | 2,706 ids in 28 kits, test in place |

## Fixed during this pass
1. Long exam names were cut off in the header ("SSC C…"); the name now has its own row, the streak sits under it.
2. The plan could run the first round into the last 14 days (found by simulation): extra days per topic now come only out of the days before the buffer, a topic never gets more days than are left, and sittings already done today are counted.
3. A keyboard tick lost the focus; the page had no h1.

## Still open (not hidden)
- 8 kits have an unverified syllabus (6 Andhra Pradesh kits, RRB NTPC, RRB Group D): those official sites refuse connections from the build machine.
- Telugu and Hindi sentences are written by Claude; no native reader has signed them off (C107).
- "How to remember it" notes exist for TGPSC Group 2 (106) and Group 3 (70) only.
- Thin official syllabuses stay thin (IBPS RRB Clerk: 10 lines).
- The public kit shop still uses the old font, has no payment link and no delivery step.

## Going live and going back
- Build: `python3 03-kits/tracker-app/build.py` writes `tracker-app/dist/<exam>/` (static files, own `_headers`, no server, no account, no tracking).
- Live needs Akhil's "go", then the usual: `deploy_budget.py`, deploy, `deploys.csv`, smoke, tap sweep on the live URL.
- Back: redeploy the previous commit's `dist`. Student data lives only on the phone under a versioned key; topic ids are frozen, so an older or newer build reads the same ticks.
