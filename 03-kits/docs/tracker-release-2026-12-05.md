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

## Added the same evening: live updates (Akhil: "Enhance existing one for real time production grade")
Reading taken: "real time" = a student who already has the app gets new official facts without reinstalling or being told to refresh.
- Each exam's build now writes a small `live.json` (the dates and two fingerprints of the build). It is never cached (`sw.js` lets it through to the network; `_headers` says `no-store`).
- When the phone is online the app asks for it: on opening, when the phone wakes, when the network comes back, at most once in 6 hours, or when the student taps "Check for updates now" under More.
- If the dates are newer than the app's, they are used at once (countdown and plan change straight away) and a card on Today says what is new, each row with a link to the official notice. The accepted file is kept on the phone, so the news survives going offline until the app itself has updated.
- A student who set an own date keeps it, and is offered "Use the official date". If the topic list changed too, the card offers "Refresh the app"; ticks are safe because topic ids are frozen.
- Everything in the file is treated as hostile: wrong exam, wrong shape, a link that is not https, one odd row, or a broken file and the whole file is refused and nothing changes (tests). Text is shown as text.
- Honest limit: an update reaches phones as fast as we publish it. The `exam-alerts` job finds a change, a person confirms it, the kits are rebuilt and deployed (the free Netlify plan allows about one deploy a day per site). That is same-day, not to-the-second. There is no push notification: that needs a server and the student's permission, and is not built.
- Tests: `core.test.js` 48 (2 new), `test_app.py` 55 (3 new: the whole flow in light and dark including offline, own date and refresh; hostile files).

## Live since 6 Dec 2026
- Akhil, 6 Dec 00:08: "Are you sure about content inside it if are ok then go tracker". Address: https://kalpalabs.dpdns.org/kits/app/ (company site; the separate `kalpa-kits` site is still behind Netlify's login gate).
- Only the 20 kits checked against official documents are live. Held back until their official PDFs are read: ap-dsc-sa, ap-dsc-sgt, ap-police-constable, ap-tet, appsc-group-1, appsc-group-2, rrb-group-d, rrb-ntpc.
- The pages are not indexed and are not linked from the shop. Only the tracker's own scripts may run under `/kits/app/` (the host's injected script is refused by the page's policy; it leaves a console line and nothing else).
- Checked on the live address at 390 px, light and dark: 20 kits listed, note and exam guide open, service worker registered, no tap target under 44 px, nothing off-screen, no page errors. Company home and shop smoke checks pass before and after.
- Back: redeploy `/tmp`-built tree without `kits/app` (the 5 Dec tree), or the previous Netlify deploy from the Netlify deploy list.
