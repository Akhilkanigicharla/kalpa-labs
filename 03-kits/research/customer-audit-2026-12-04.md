# b3 Exam Kits: customer audit (4 Dec 2026)

Fresh, no-stake review, done as two paying customers:
- **Ravi:** a TGPSC Group-2 aspirant who studied in Telugu medium and uses a cheap Android phone.
- **Sneha:** a GATE 2027 CS aspirant, 64 days before the exam.

**What was checked:**
- **Tracker app.** Built with `python3 03-kits/tracker-app/build.py`, served from a temp copy of `dist/`, and tested with Playwright at 390×844 (touch, 2× DPR). Both exams, in Telugu and English, on every screen: welcome, today, timer, progress, mock log, how-to-use, backup. Dark mode, offline reload and the hostile inputs were also tested.
- **Sheets kits.** `exam-kits/build.py --only tgpsc-group-2` and `gate-2027/build_kit.py` were built to `/tmp`, then rendered in LibreOffice.
- **Manual PDFs** in `manual/dist/`.
- **Sales pages** in `shop/dist/`, tested at 390 px.
- **Market teardown:** `research/market-teardown-2026-12-04.md`.

No product files were edited. Screenshots are in `research/audit-shots/`.

## Verdict: not worth ₹199 today, and it can't be bought yet

- **You can't pay or sign up yet.** Every price card on the shop says "Payment page opens soon. Join the Telegram channel below". The Telegram block says "Telegram channel opens soon". So the buyer has no way to pay and no way to be told when they can (shot 06).
- **The app itself is solid.** It loads fast and works offline after the first visit. The XSS (script-in-input) test (`<img onerror>`) was printed as plain text. Bad backup files were rejected with a clear message, and an emoji or very long mock name wrapped cleanly. No console errors, and every tap target was at least 44 px. The Telugu is natural and the tone is honest ("no account, nothing leaves this phone", "not an official app").
- **For ₹199 it feels thin.** Today's screen holds a 25-minute timer and **2 topics**. The rest is a checklist, a mock-score log and a backup button. The free planner apps in the teardown already have most of this (§5: syllabus tracking, timer, streaks, charts, reminders). There are three gaps a buyer will feel:
  - **No date of your own.** TGPSC Group 2 has no official date, so the countdown, the area at the top of Today, says "not announced" forever and the pace stays at 2 topics a day.
  - **No "I've already studied this" start.** Sneha, 64 days out, is told to "learn" Discrete Maths topic 1 as if she were starting from zero.
  - **No reminders.** Nothing brings a buyer back each day.
- **Trust breaks in the paid extras:**
  - The manual's "Need help?" page prints **"[support contact]"** in red, and "[channel link]" also appears, in all 3 languages (shot 07).
  - The TGPSC Sheet's **Resources sheet is empty** and 0 of 58 topic links are filled (shot 08), even though the kit promises "best material and YouTube videos".
  - The Sheet says Group 2 has **"+ interview 75"**. The official Notification 28/2022 selects on the written exam plus document verification, with no interview (tgpsc.gov.in notification PDF; New Indian Express, 25 Apr 2022, on the 600-mark pattern; sarkaarnaukri.com: "purely through the written examination"). A Group-2 aspirant spots that at once.
  - The app and shop say **88 topics**, but the Sheet has **58**.
- **Ravi (Telugu):** I'd pay ₹99, not ₹199, and only once the date, reminder and resource links exist. Sakshi sells 2,500 Telugu videos for ₹534 (teardown §2).
- **Sneha (GATE):** I would not pay. 65 topics is coarse, the plan starts from zero, and the countdown shows 6 Feb though my paper's date is unknown. A Testbook Pass is ₹799/yr, and sale prices of ₹263–399 are seen (teardown §2), with mocks included.

## What each buyer hit, screen by screen

| Screen | What happened | Why the buyer cares | Shot |
|---|---|---|---|
| Welcome step 1 (TGPSC) | The first screen is English. Telugu is chosen only at step 2, because `kit.lang` is `en` for tgpsc-group-2. | A Telugu-medium buyer's first impression is "this isn't for me". | 01 |
| Today (TGPSC) | The countdown area says "Exam date not announced yet". There is no way to type a target date. The list is 2 topics (both current affairs), then a big empty space. | It looks empty, and the plan has no deadline. | 02 |
| Header chip | Day 1 says "0-day streak" (వరుసగా 0 రోజులు). | It's a negative first message. | 02 |
| Today (GATE) | "64 days to the exam", plus a final-stretch warning, then 2 *new* topics from Discrete Maths. | It assumes no prior study, so a serious buyer can't use it as-is. | 03 |
| Timer running | The clock, the topic and the button sit in one row, so a long topic is squeezed into a narrow column. Telugu "చదువుతు / న్నది" breaks mid-word. | It looks broken on a cheap phone. | 10 |
| Progress | The big ring is "% of the syllabus **started**". Picking "Learning" counts the same as "Confident". | Buyers asked for **% completed** (teardown §3: an Adda buyer; §7 #1). | 09 |
| Mock tests | The chart works. Two mocks on the same day show "4 Dec 2026" twice on the x-axis. The "Marked done · Undo" toast from Today stays 10 s and covers list items on the next tabs. | Small, but it feels unfinished. | 05 |
| More (GATE) | Six identical rows of "Exam day (one session per paper…)". GATE event names have no Telugu. There is no support contact or refund info anywhere in the app. | Confusing, and there's no one to ask. | 04 |
| How to use | Good content. The examples are IBPS Clerk for every buyer. | Generic. | – |
| Backup | Export filename `kalpa-<exam>-backup-<date>.json`. Bad JSON, a non-tracker JSON and a binary file were each refused with "Nothing was changed". The good file restored. | Works well. | – |
| Airplane mode | Reloads fully from the service worker. | Works well. | – |
| Sheets (TGPSC) | Resources sheet is empty ("checked on (not yet)"). The video-link column is 0/58. The pattern text says interview 75. Printed (LibreOffice) pages split columns. | A paid feature is missing, plus a factual error. | 08 |
| Sheets (GATE Kit) | Final Stretch exam date shows `###`, and labels are cut ("Exam date (cha…"). Plan dates are fixed values from the build day (03 Dec), so anyone who buys later starts with past rows. | It looks broken, and late buyers get a stale plan. | 08 |
| Manual PDFs | "[support contact]" ×3 and "[channel link]" in en/te/hi (`content.json` lines 89, 118, 134 + te/hi copies). | Instant distrust. | 07 |
| Shop pages | No buy path. No product screenshot or demo link. The fonts aren't shipped, so headings fall back to Georgia. GATE dates are in ISO form (`2027-02-06`). "Dates checked 2026-10-16" is shown in public. The institute ₹99 card sits beside the student price. No contact for the 7-day refund. | No reason to trust it and no way to buy. | 06 |

## Top 15 fixes (ranked by buyer impact ÷ effort)

| # | Fix | File(s) | How to test | Effort |
|---|---|---|---|---|
| 1 | **Fill both manual placeholders.** Put a real support email/WhatsApp in place of "[support contact]". Replace "[channel link]" with the real link, or cut the Telegram step until the channel exists. Add the same contact in the app (More screen footer) and on every shop page next to the refund line. | `03-kits/manual/content.json` (en/te/hi), `03-kits/tracker-app/web/app.js` `more()`, `03-kits/shop/build_shop.py` footer | `pdftotext manual/dist/*.pdf - \| grep -c "\[support contact\]\|\[channel link\]"` = 0. Playwright: More shows a contact. | 30 min + CEO gives contact |
| 2 | **Give the shop a real buy path,** or no public page. Wire the Razorpay Payment Page (`delivery.md`). Until it's live, the pages should not show ₹199 with a dead button. | `03-kits/shop/shop.json`, `build_shop.py`; CEO: Razorpay KYC | `test_shop.py`: every price card has an `https://` pay link. 390 px tap sweep on the live URL. | CEO + 1 h |
| 3 | **"My exam date" setting.** Default to the official date and let the buyer override it, so TGPSC gets a countdown and GATE buyers can pick their own paper day. `countdown()` and `perDay()` should read `S.target` first. | `03-kits/tracker-app/web/core.js` (`countdown`, `perDay`), `app.js` (`more()`, `hero()`), `labels.json` | `core.test.js`: target set gives days left and a higher perDay. Playwright: set a date in More, and Today shows N days. | 2–3 h |
| 4 | **Start where you are.** Add a welcome step: "Already studied some subjects? Tick them". It bulk-sets them to Revised and asks for daily load (2/4/6 topics). | `app.js` `welcome()`, `core.js` (`perDay`, bulk `setStatus`) | Playwright: tick 3 subjects at welcome. Progress then shows them, and Today shows revisions, not those topics as new. | 3 h |
| 5 | **Telugu first for TS/AP kits.** Set `lang: 'te'` for tgpsc-*, appsc-*, tslprb, ts-*/ap-* and tg-tet/ap-tet. Show the language picker as step 1. | `03-kits/tracker-app/build.py` (`from_json` / `from_yaml`), `app.js` `welcome()` | Playwright in a fresh context: the first welcome text contains Telugu script for tgpsc-group-2. | 30 min |
| 6 | **Fix the Group-2 pattern:** remove "+ interview 75". Write "600 marks, written exam + document verification (Notification 28/2022)". Other agents are editing these files, so coordinate. | `03-kits/exam-kits/exams/tgpsc-group-2.json` `pattern` | `grep -c interview exams/tgpsc-group-2.json` = 0. Rebuild and check the Start sheet. | 10 min |
| 7 | **Fill the Resources sheet and the per-topic link column,** or drop the promise. This is the one thing ₹199 can give that free planners can't (teardown §6 #10). | `exam-kits/exams/tgpsc-group-2.json` (add `resources`), `exam-kits/build.py`. Delegate link-finding to n8n (DELEGATE.md). | openpyxl: Syllabus col H non-empty ≥ 90%, and the Resources sheet has ≥ 3 checked links per block with a date. | 4–6 h (mostly delegated) |
| 8 | **One syllabus everywhere.** Build the Sheet from the same YAML syllabus the tracker uses (88 topics), so the shop, app and Sheet agree. | `03-kits/exam-kits/build.py` (reuse `tracker-app/build.py` `from_yaml`) | New test: Sheet topic count == `kit.json` topic count == shop "N topics". | 2 h |
| 9 | **Show % done, not only % started.** Make "Done = Revised + Confident" the big ring and keep "started" as a sub-line. | `core.js` `subjects()`, `app.js` `progress()`, `labels.json` | `core.test.js`: a topic at "Learning" adds to started, not done. Playwright: the ring reads the done %. | 1 h |
| 10 | **Daily reminder without a server.** Add a "Add daily study reminder" button in More that downloads an `.ics` with a daily VALARM plus the exam dates. The engine already writes `.ics`. | `app.js` `more()`, `tracker-app/build.py` (emit `calendar.ics` per kit; reuse `engine/kit_engine.py`) | Download, parse with `icalendar`: 1 RRULE:DAILY event + VALARM + exam events. Import works on an Android Calendar. | 2 h |
| 11 | **Collapse the GATE exam days** into one row: "Exam window 6–21 Feb 2027; your paper date is on the admit card". Add `event_te`. Pair this with #3 so the countdown uses the buyer's day. | Engine GATE YAML (`03-kits/engine/exams/`), `tracker-app/build.py`, `shop/shop.json` | Playwright More: ≤ 2 exam rows. Shop shows "6 Feb 2027" style dates. | 45 min |
| 12 | **GATE Sheet repairs.** Widen the exam-date column, or put the label on its own row, so `###` and cut labels go. Make plan dates formulas from a start cell (`=start+ROW()-9`) so late buyers start today. | `03-kits/gate-2027/build_kit.py` | Render with LibreOffice: no `###` in the PDF text. openpyxl: `Final Stretch!A9` is a formula. | 1 h |
| 13 | **Timer card layout.** When running, stack the clock above the topic and button, and let the topic wrap full-width. | `03-kits/tracker-app/web/app.css` (`.timer.on`) | Playwright 390 px, Telugu: `.timer .tb` width ≥ 250 px and no mid-word break. | 30 min |
| 14 | **Shop trust kit.** Add 3 real app screenshots and a "Try the free demo" link (a demo exam in the tracker). Ship the fonts, as the app does. Show dates as "6 Feb 2027". Hide "Dates checked" older than 14 days, or refresh it. Move the institute price to its own page. | `03-kits/shop/build_shop.py`, `shop.json` | `test_shop.py`: ≥ 3 `<img>` with alt text, `@font-face` present, no ISO dates. `test_seo.py` and the tap sweep pass. | 2–3 h |
| 15 | **Toast and streak polish.** Hide the toast on tab change. On day 1 show "Start your streak today", not "0-day streak". Show one x-label when all mocks share a date. | `app.js` (`go()`, `streakChip()`, `chart()`), `labels.json` | Playwright: tick a task, switch tab, and `#toast` is hidden. On a fresh state the chip has no "0". | 45 min |

## Quick wins (each under 1 hour)
1. #6 Remove "interview 75" (10 min).
2. #5 Telugu-first `lang` for TS/AP kits (30 min).
3. #1 Fill the placeholders. The only blocker is Akhil choosing the contact (30 min).
4. #13 Timer card stacking (30 min).
5. #15 Toast hides on tab change, plus day-1 streak copy (45 min).
6. #11 Collapse the six GATE "Exam day" rows (45 min).
7. Shop: show dates as "6 Feb 2027", and add "how to claim the 7-day refund" with the contact (20 min, in `build_shop.py`).

## What competitors give that we must match
Planner features come from teardown §5 (120 five-star and 111 one/two-star reviews). Prices come from teardown §2. Neither was re-fetched in this audit.

| They give | Who | We have? | Must-do |
|---|---|---|---|
| Your own exam date and countdown | Exam Countdown & Study Planner (5 of 120 praise) | Official date only | #3 |
| Reminders and notifications | Planner apps (13 of 120) | No | #10 (.ics), later web push |
| Syllabus % complete | Planner apps (37 of 120); Adda buyer asked for it | "% started" | #9 |
| Timer | Planner apps (26 of 120) | Yes (fixed 25 min) | Optional 50-min choice |
| Streaks and progress charts | Planner apps (23 + 21) | Yes | Keep |
| Content (mocks, PYQs, videos) | Testbook ₹799/yr (1.5 lakh mocks); Sakshi ₹534 (2,500 Telugu videos) | No, by design | #7: link the best free material per topic |
| A fixed study schedule | Civic Centre (biweekly tests) | Static 2 a day | #4: adjustable load |
| Purchase survives reinstall | Big gap at TrackIt (12 of 111) | Backup file, no account | Keep, and say so on the shop |

## 3 things to remove
1. **Promises that aren't real yet.** "in your phone calendar", "Telegram alerts", the free mini-kit and "best YouTube videos" all appear on the shop, manual or README, but none is delivered today. Remove them or label them "coming". Every unkept promise turns into a refund claim.
2. **The empty Resources sheet and the empty video-link column** in the Sheets kit, until #7 fills them. An empty paid feature is worse than a missing one.
3. **The institute ₹99 price card** on the student index page and each kit page. A student comparing prices sees ₹99 next to ₹199 and feels overcharged. Move it to a separate institute page.

## Evidence screenshots (`03-kits/research/audit-shots/`)
01 Telugu buyer's welcome in English · 02 TGPSC Today: no date, 2 topics · 03 GATE Today starts from zero · 04 GATE More: six identical exam days · 05 mock chart, toast covering the list · 06 shop: no pay, no Telegram · 07 manual "[support contact]" · 08 Sheets: empty Resources, GATE `###`, interview line · 09 Progress "started" ring · 10 timer card squeezing Telugu.
