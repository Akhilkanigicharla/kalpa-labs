# Exam Kits (b3) handoff, 4 Dec 2026

Read this first in a new chat. Akhil (4 Dec) wants a genuinely useful product, worth ₹199: the latest official syllabus checked 3 times, world-class but simple for a layman, the full Kalpa 153-check standard, and something unique. **Nothing is public until he says "go".**

## 1. Where the work is
- **`main` (finished and tested):** A364, A365, A366, A367, A368, A369 and A372, plus the customer audit.
- **Branch `wip/b3-kits-2026-12-04` (commit a7046903):** unfinished agent work, NOT reviewed. Never merge it blind. For each part, check it, run the tests, then merge:
  - **A160/A370, banks only so far:** ibps-po, ibps-clerk, ibps-rrb-po, ibps-rrb-clerk and sbi-po JSON (full syllabus + resources). CTET and UPSC are not done.
  - **A368 follow-up (tracker buyer fixes):** core.js, app.js, labels.json and tests changed. The agent stopped just before running the full suite.
  - **A369:** `manual/contact.json` with support email **hustlerlobo29@gmail.com**. Telegram shows "coming soon".
  - **A371 (153-check hardening):**
    - shop: CSP/_headers, legal, privacy and refunds pages, test_shop.py;
    - 05-deals/site delivery: `guard.ts` (rate limit, idempotency), `hardening.test.ts`, webhook changes.
    - The agent stopped while updating `test_shop.py`.
  - **A373 design (finished doc):** `03-kits/research/kit-v3-learning-design-2026-12-04.md`.
  - **Shared brief for the syllabus agents:** `03-kits/research/kit-depth-brief-2026-12-04.md`.
- **Lost when the agents hit the usage limit (not on any branch):** Telangana (8 kits), Andhra (6 kits) and SSC/RRB (5 kits) were not yet written to disk. Redo them from the brief.

## 2. Done (on main)
- **27 Sheets kits** (`03-kits/exam-kits/`, build.py, test_build.py PASS) plus GATE 2027 CS (`03-kits/gate-2027/`).
- **Final Stretch sheet** (A365): appears when the exam is 90 days away or less. It has a day plan weighted by marks and weakness, 1/3/7 revisions, mock rows, and an exam-week/day checklist, in English and Telugu.
- **dates.json** (A364): 15 verified rows. See `03-kits/research/near-exams-2026-12-04.md`.
  - Left out on purpose: UPSC 22 vs 23 May (sources disagree).
  - Official site was down: APPSC G1/G2, AP Police, AP DSC, RRB NTPC (retry these).
- **Tracker app** (`03-kits/tracker-app/`, A368):
  - 28 offline PWAs in English, Telugu and Hindi;
  - Today screen, 25-minute timer, streak, progress rings, mock chart, backup;
  - node 18 tests and pytest 16 tests pass, including the 390 px tap sweep; eng_check b3 has 0 FAIL;
  - screenshots in `screens/`.
- **Manual** (`03-kits/manual/`, A369): in-app How-to plus A5 PDFs in English, Telugu and Hindi (built into a git-ignored `dist/`).
- **Research:**
  - `market-teardown-2026-12-04.md` (A366): competitors, gaps, price; keep ₹199, with ₹99 early-bird for AP/TS.
  - `go-to-market-2026-12-04.md` (A367): Razorpay Payment Pages, a Telegram alert channel, institute packs, Shorts.
  - `customer-audit-2026-12-04.md`: **verdict: not worth ₹199 yet**, with the top 15 fixes.
  - `00-hq/research/reel-trials-2026-12-04.md` (A372): no new tool adopted.

## 3. What is left, in order
1. **Full syllabus + resources for every kit (A370 + A160):** follow `kit-depth-brief-2026-12-04.md`, with the official site plus 2 sources ("check thrice"). Split by family:
   - **TS (8):** tgpsc-group-1..4, tslprb-constable, tg-tet, ts-dsc-sa, ts-dsc-sgt. **Fix the error in tgpsc-group-2: there is no "interview 75"** (notification 28/2022 has written exam + document verification only).
   - **AP (6):** appsc-group-1/2, ap-police-constable, ap-tet, ap-dsc-sa/sgt.
   - **Central:** ctet, upsc-cse, ssc-chsl, ssc-gd, ssc-mts, rrb-ntpc, rrb-group-d.
   - **Leave alone:** ssc-cgl is lane B's pilot (`00-hq/TEAM.md`).
2. **Finish and merge the WIP tracker fixes:**
   - "My exam date" setting;
   - "start where you are" step plus a light/normal/intense daily load;
   - Telugu as default for TS/AP kits;
   - "% done";
   - daily-alarm .ics file;
   - support email in Help.
3. **Finish and merge A371 (153 checks):** delivery rate limit, signature, idempotency, signed links, alerts retries, shop headers/legal/SEO, every eng-check row filled.
4. **Build kit v3 (A373 design, about 22 h):**
   - F1 Mistake Notebook (错题本) with spaced re-tries;
   - F2 Recall Check before a revision is ticked;
   - F3 3-Round Plan from days left;
   - F4 If-Then Study Plan;
   - F5 Sunday Review (PDCA);
   - F6 Kind Streak (6 of 7 days; rest days don't break it).
   The evidence and the honest claims for each are in the design doc.
5. **Align the Sheet and app topic counts** (the audit found 88 in the app vs 58 in the Sheet for TGPSC G2).
6. **Re-run the customer audit as a fresh reviewer**, then show Akhil screenshots before any "go".

## 4. Akhil's items
- **C106:** Telegram exam channel + `EXAM_CHANNEL_ID` secret + "go".
- **C107:** a Telugu and a Hindi speaker read the manual and labels.
- **Later, about 2 h once on a PC:** Razorpay KYC and payment pages, Topmate, YouTube/Instagram accounts (A367 plan).
- **Prices approved:** ₹199 single, ₹499 bundle, ₹99 institute (minimum 30). The ₹99 early-bird needs his yes.

## 5. Working notes
- **Usage limit:** 7 parallel agents hit the 5-hour limit twice. Run 2–3 agents at a time.
- **Lanes:** b3 belongs to lane B by `00-hq/TEAM.md`. Lane A claimed A364–A373 and took A160 for every kit except ssc-cgl (4 Dec, Akhil's request).
- **Tests:**
  - `python3 03-kits/exam-kits/test_build.py`
  - `python3 -m pytest -q 03-kits/exam-kits/test_alerts.py`
  - `cd 03-kits/tracker-app && node --test tests/core.test.js && python3 -m pytest -q tests`
  - `python3 -m pytest -q 03-kits/manual`
  - `python3 03-kits/shop/test_shop.py`
  - `python3 00-hq/tools/eng_check.py b3 --md`
