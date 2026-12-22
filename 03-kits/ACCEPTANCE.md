# Exam kits: acceptance checklist (22 Dec 2026)

Why this file: Akhil, 22 Dec 2026: "we did this literally 29th time now and again you making huge mistakes in syllabus and
tracker and payments and everything". A kit is **not promoted, demoed or sold** until every row below is PASS for that kit
and Akhil has signed it off. Each row names its proof: a tool run, a test, or a screenshot. "Looks fine" is not proof.
TG TET first (exam 3–7 Jan 2027).

Status words: PASS (proof attached) · FAIL (broken, see note) · OPEN (not yet checked) · N/A.

## 1. Syllabus: every line traced to the official PDF

| # | Check | Tool / proof | TG TET | TGPSC G2 | TGPSC G3 |
|---|---|---|---|---|---|
| 1.1 | Official PDF saved with URL, date read and sha256 | `research/official/*.txt` header | PASS | PASS | PASS |
| 1.2 | Every kit line traced to an official line number | `python3 03-kits/research/syllabus-trace/trace.py <kit>` | PASS (301 lines: 242 exact, 31 spelling only, 9 reworded) | OPEN | OPEN |
| 1.3 | Every reworded (CHECK) line read against the PDF by a person | trace report, "Lines a person must read" | OPEN (9 lines) | OPEN | OPEN |
| 1.4 | Telugu-language lines checked against the PDF page images (pdftotext breaks Telugu letters) | page screenshots in `research/official/` | OPEN (19 Language I lines) | N/A | N/A |
| 1.5 | No official line left out | test_official_coverage_* | PASS | PASS | PASS |
| 1.6 | Latest notification checked this week (no newer syllabus or notification) | sources file | PASS (22 Dec) | PASS (22 Dec: no notification after 28/2022) | PASS (22 Dec) |
| 1.7 | Exam days are the official paper-wise ones | `exam-kits/dates.json` + schedule PDF | PASS after PR 179 (was 3 Jan for everyone) | N/A (no exam date) | N/A |

## 2. Study material: facts checked, not just tips

| # | Check | Tool / proof | TG TET | TGPSC G2 | TGPSC G3 |
|---|---|---|---|---|---|
| 2.1 | Each syllabus unit has a full chapter + at least 10 practice questions with answers | `python3 03-kits/research/coverage/audit_coverage.py` | FAIL (0 of 301 units; 1 partial) | FAIL (5 of 61) | FAIL (0 of 46; 1 partial) |
| 2.2 | Every fact has two independent sources (official or primary first) | `research/<topic>/sources-*.md` | OPEN | PASS for Paper IV §I only | OPEN |
| 2.3 | Free-model third check (Gemini with search + another family) has no open WRONG/UNSUPPORTED | `kit-factcheck` run log | OPEN | OPEN (re-running) | OPEN |
| 2.4 | List of what could not be verified is printed in the chapter, not guessed | "Where these facts come from" section | OPEN | PASS for Paper IV §I | OPEN |
| 2.5 | Telugu version matches the English (TELUGU_MISMATCH = 0) | `kit-content` + `kit-factcheck` | OPEN | OPEN | OPEN |

## 3. Tracker: tested as a buyer on a phone

Live site, 22 Dec 2026, remote browser (500 px wide), TG TET:

| # | Check | Result |
|---|---|---|
| 3.1 | Setup (language, date, already studied, daily load) works | PASS |
| 3.2 | Setup asks which paper and option before it makes the plan | FAIL: not asked in setup; the first plan holds all 301 topics of both papers and warns "181 topics will not fit". The paper picker is on the next screen. |
| 3.3 | Countdown is to the student's own paper | FAIL on live ("Exam on 3 Jan 2027" for everyone); fixed in PR 179 (Paper I 3 Jan, Social 4 Jan, Maths & Science 6 Jan), needs deploy + re-test |
| 3.4 | Paper picker saves; plan drops the papers left out | PASS (Paper II Social: 133 topics) |
| 3.5 | Tick a topic, reload: tick and streak stay | PASS |
| 3.6 | A ticked topic's label changes from "New topic" | FAIL (still says "New topic", struck through) |
| 3.7 | Works offline after first load; reset works | OPEN (needs Playwright run: `tracker-app/tests/test_app.py` in CI) |
| 3.8 | 390 px light + dark tap sweep, 20 UX patterns | OPEN (CI job; manual rows in `design/ux-check.md`) |

## 4. Payments: whole flow, no real money

| # | Check | Result |
|---|---|---|
| 4.1 | Price on kit page = price on pay page = catalog | PASS (₹199 G2, pay page ₹199) |
| 4.2 | Pay button works in test mode | OPEN: live site has live keys; sales are closed by design (`KIT_SALES` off, Akhil 17 Dec). Unit tests: kit-pay 21 pass, kit-delivery 34 pass. |
| 4.3 | After payment the kit reaches the buyer by itself | FAIL until the kit mailer is set up (Akhil's laptop step); 17 Dec live test got 502 on every webhook and no kit went out. Code fix exists (`_kits/deliver.mjs`). |
| 4.4 | Buyers outside India can pay (PayPal) | FAIL: kits have no PayPal checkout (apps have one: `app-paypal-*.mjs`) |
| 4.5 | Refund page matches the kit promise (7 days, fix in 48 h or refund) | PASS |
| 4.6 | One real ₹199 test sale by Akhil, then refund | OPEN (his step) |

## 5. Product honesty

| # | Check | Result |
|---|---|---|
| 5.1 | What the paid kit gives is more than what is free | FAIL: the paid kit is planner + tracker + date alerts, and the same tracker is free at /kits/app/ |
| 5.2 | TG TET, the nearest exam, is offered | FAIL: no TG TET kit; only free tracker and notes |
| 5.3 | Pages agree with each other (Telegram "opens soon" vs notes page link; "notes for 5 exams" vs 7 pages) | FAIL |

## Sign-off

| Kit | All rows PASS | Akhil's sign-off |
|---|---|---|
| TG TET | no | – |
| TGPSC Group 2 | no | – |
| TGPSC Group 3 | no | – |
