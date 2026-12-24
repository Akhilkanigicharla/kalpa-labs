# Study app: what the research says and what we built from it (23 Dec 2026)

Source list: `/mnt/project-files/guides/papers-2026-12-23.md` ("Exam study app" section; every source opened on 23 Dec 2026,
preprints marked) and the market rows of `product-audit-2026-12-23.md`. This note maps each finding to the code that
follows it, so a later builder can check the app against the papers. App: `03-kits/study-app/`.

## Why a study app, not another sheet
| Fact | Source |
|---|---|
| Kit Sheets (₹199): 0 paid sales so far | Razorpay API, read 23 Dec 2026 (product audit) |
| Testbook charges ₹797 a year for about 1.5 lakh mock tests: practice is what people pay for | product audit, 23 Dec 2026 |
| Tracker-only apps stay small (TrackyyIO about 50K installs); "no sync between devices" is the top complaint | product audit, 23 Dec 2026 |

So the app is practice + planning first; the syllabus checklist is only the frame.

## Findings -> decisions
| Finding | Source | What the app does | Where |
|---|---|---|---|
| Practice testing and spaced practice have high utility; highlighting and rereading low | Dunlosky et al. 2013, Psychological Science in the Public Interest | Every topic ends with "Test yourself" and a grade; the Study screen says testing beats reading again | `web/js/ui/session.js`, `recall.js` |
| Testing helps (g = 0.61); mixed formats best (0.80); the next test 1-6 days later works best | Adesope et al. 2017, Review of Educational Research | Formats rotate per review (recall, explain, example, solve, use-the-words, MCQ where checked questions exist); FSRS short-term steps off, so the first re-test after "Got it" lands at 1-6 days at 90% (unit test) | `recall.js formatFor`, `scheduler.js`, `tests/scheduler.test.js` |
| Interleaving helps (0.42) but hurts word lists (-0.39) | Brunmair & Richter 2019, Psychological Bulletin (PubMed 31556629) | Subjects take turns in the daily plan (stride order by marks); reviews alternate subjects; vocabulary, idioms, synonyms and similar word lists are kept together at the end of a day and of a review run | `planner.js queue/arrangeDay`, `store.js interleave` |
| Trained memory models beat fixed intervals | FSRS (Schill, arXiv 2610.10548, preprint); SSP-MMC, KDD 2022; Duolingo HLR, ACL 2016 | ts-fsrs 5.4.2 (MIT, vendored unmodified, sha256 pinned in a test); target retention 90% default, 75-97% allowed, 80/85/90/95% offered; every review logged (topic, time, grade, rating, state, stability, difficulty, elapsed days, next interval, format, retention) so a per-user fit can run after about 1,000 reviews | `scheduler.js`, `store.js review`, IndexedDB `reviews` store |
| Broken streaks make people quit; streak repair helps; one missed day does not matter for habits; leaderboards distract | Silverman & Barasch, JCR 2023; Lally et al. 2010, EJSP; Hadi Mogavi et al., L@S 2022 | Weekly goal (3-7 days, default 5) instead of a daily streak; "good weeks in a row"; one free repair every 28 days for a week that ended one day short; no leaderboard, nothing shared | `streak.js`, `ui/today.js` |
| Teaching at the student's real level: +0.37 SD in maths | Mindspark RCT (J-PAL) | Placement per subject: a 5-question check where checked questions exist (TGPSC Group 4 Paper II today), self-rating (never studied / a little / well / can teach it) everywhere else. The level changes the order only; nothing is skipped | `placement.js`, `ui/onboard.js` |
| About 37-39% of aspirants screen positive for depression/anxiety; 19% sleep under 6 h | Ramteke et al. 2025, IJCMPH (n = 310) | Daily load cap: at most 6 new topics a day, reviews at most half the day (the rest wait for tomorrow), at most 10 h a day; a missed day re-plans quietly ("nothing to catch up by force"); a test bans guilt and rank words in the copy | `planner.js`, `tests/i18n.test.js` |
| AI-written MCQs vary in quality; distractors are weak | Biancini et al., arXiv 2506.04851 (preprint) | No AI questions. Only the checked practice paper is used: its answers are worked out by code and re-checked on every build (`engine/tests/test_tgpsc_group4_practice_paper.py`); each question shows its source. Other exams get recall prompts that ask the student to recall their own book, never invented facts | `recall.js questionsByTopic`, `build.py practice_papers` |

## Assumptions (ours, not from a source)
- A topic part takes about 50 minutes (40 with the book + 10 testing) and a review about 4 minutes. No notification gives
  hours per topic; the tracker already uses part size as a proxy. These numbers set the daily load only.
- Marks weight the plan: a subject's official marks are shared by its topics; a 0-mark qualifying subject still counts a little.
- The last ~15% of days (7-30, at most a third), fixed when the plan starts, are kept for revision and full mocks.

## Not done yet (honest gaps)
- Per-user FSRS fit (needs about 1,000 logged reviews per student and the FSRS optimizer; logs are ready).
- More checked questions: only TGPSC Group 4 Paper II has a checked paper. A new paper must follow the same rule (answers
  worked out by code or checked twice, source on every question) before the app shows it.
- Sync (Supabase, off) and Pro (payments off): see `03-kits/study-app/README.md`.
- No study of Indian aspirants' study habits beyond the survey above was found (papers file, "Gaps").
