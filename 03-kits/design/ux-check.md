# UX check: Kalpa exam kit shop (`03-kits/shop/dist`) · 14 Nov 2026 (A212)

Against `00-hq/design/UX-PATTERNS.md`. Static pages, no JavaScript, no forms. Tests: `python3 -m pytest 03-kits/shop/test_shop.py -q` (content, prices, SEO, 390 px tap sweep light + dark on all 6 pages): PASS.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | Not relevant: no actions that save anything on these pages. |
| 2 | Skeleton loaders | Not relevant: static HTML, nothing loads after the page. |
| 3 | Command palette | Not relevant: phone-first sales pages. |
| 4 | Persistent navigation | Done: every kit page starts with "All Kalpa exam kits" back to home. |
| 5 | Loading and empty states | Done: an empty payment or Telegram link shows "opens soon" text, never a dead button (test). |
| 6 | Autosave | Not relevant: no forms. |
| 7 | Debouncing | Not relevant: no search or typing. |
| 8 | Throttling | Not relevant: buttons are plain links to Razorpay Payment Pages, which handle double taps. |
| 9 | Smart form validation | Not relevant: no forms (payment fields live on Razorpay). |
| 10 | Bulk actions | Not relevant. |
| 11 | Reusable data table | Done: one dates table style, same as the phone tracker. |
| 12 | Advanced filtering | Not relevant: 5 kits on one screen. |
| 13 | Keyboard shortcuts | Not relevant: phone-first. |
| 14 | Tier-based UI indicators | Done: free mini-kit, ₹199 kit, ₹499 bundle, ₹99 × 30 institute, each says what it includes. |
| 15 | Onboarding data capture | Done: the free mini-kit needs only a Telegram follow, no sign-up form. |
| 16 | Referral and affiliate pages | Not relevant yet: mock-test links are not affiliate links (page says Kalpa is not linked to them). Add #ad if that ever changes (ASCI). |
| 17 | Custom 404 page | Done: `404.html`, noindex, link home, 44 px tap. |
| 18 | Mobile-optimised layout | Done: 390 px light + dark, no sideways scroll, nothing covered, taps ≥ 44 px (test). |
| 19 | Destructive action protection | Not relevant: nothing to delete. |
| 20 | Graceful error recovery | Done: works offline once loaded, no scripts to fail; refund line covers a kit that does not open. |

# UX check: phone tracker v2 (`03-kits/tracker-app`) · 4 Dec 2026 (A368)

Against `00-hq/design/UX-PATTERNS.md`. One offline PWA per exam (28: the 27 kits + GATE 2027 CS). Tests: `node --test 03-kits/tracker-app/tests/core.test.js` (18) and `python3 -m pytest 03-kits/tracker-app/tests -q` (16: flows + 390 px tap sweep light + dark on every screen, dialog, 404 and exam list): PASS. Screens: `03-kits/tracker-app/screens/`.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | Done: a tapped task ticks at once, saves to the phone, toast with Undo (10 s); if storage fails the banner says so and the app keeps working (test). |
| 2 | Skeleton loaders | Done: grey cards in `index.html` until the plan loads; reduced motion stops the shimmer (test). |
| 3 | Command palette | Not relevant: phone-first, 4 screens. |
| 4 | Persistent navigation | Done: same bottom bar on every screen (Today, Progress, Mock tests, More), 64 px tall, safe-area padding. |
| 5 | Loading and empty states | Done: "No mock tests yet" with the one next action; "All done for today"; "Exam date not announced yet" (tests). |
| 6 | Autosave | Done: every tap and setting saves on the phone at once; the running timer survives closing the app (test). |
| 7 | Debouncing | Not relevant: no search or live server calls. |
| 8 | Throttling | Done: mock Save cannot add twice (busy flag); dialogs close on the first tap. |
| 9 | Smart form validation | Done: mock form checks on blur and on Save, plain messages next to the field in EN/TE/HI, decimal keypad, negative marking allowed (tests). |
| 10 | Bulk actions | Not relevant: one topic at a time is the whole idea; Clear all is in More. |
| 11 | Reusable data table | Not relevant: lists are cards on a phone. |
| 12 | Advanced filtering | Not relevant: Today already shows only what is due (max 5 revisions a day + new topics). |
| 13 | Keyboard shortcuts | Not relevant: phone-first (all controls are real buttons, so Tab/Enter work). |
| 14 | Tier-based UI indicators | Not relevant: the tracker comes with the kit; nothing is locked. |
| 15 | Onboarding data capture | Done: 3-step welcome (what it does, language, stays on this phone); no fields, every setting has a default (test). |
| 16 | Referral and affiliate pages | Not relevant: no links except the exam's official site. |
| 17 | Custom 404 page | Done: `404.html` in EN/TE/HI, noindex, "Open my tracker" button (test). |
| 18 | Mobile-optimised layout | Done: 390 px light + dark, nothing covered, taps ≥ 44 px, no sideways scroll with emoji/long names, 17 px inputs, safe areas, `scroll-padding` keeps the last button above the bottom bar (test). |
| 19 | Destructive action protection | Done: delete mock and Clear all use our own dialog naming the item ("Clear all progress for GATE 2027 CS?"), delete has Undo; never `confirm()` (test). |
| 20 | Graceful error recovery | Done: plan fails to load → "Your progress is safe" + Try again; bad/foreign/huge backup → plain message, nothing changed; offline works after first open; blocked storage → banner (tests). |

# UX check: tracker v3 additions (`03-kits/tracker-app`) · 4 Dec 2026

Same 20 rows as v2 above still hold; only the rows the new screens touch are listed. Screens added: topic guide ("How"), mistake notebook, "Know your exam", memory note in the topic guide, daily tip card. Tests: core 32, phone 34 (new flows + tap sweep of the new screens in Telugu, light + dark at 390 px): PASS.

| # | Pattern | New screens |
|---|---|---|
| 2 | Empty states | Done: notebook with no mistakes says what to add and why; kits without a memory note or guide show no empty box (test). |
| 6 | Smart form validation | Done: mistake form needs a question and an answer, caps length, plain message in the student's language (test). |
| 9 | Autosave | Done: mistakes and retries save on tap; survive reload, backup and restore (test). |
| 18 | Mobile-optimised layout | Done: guide dialog opens at the top, nothing covered, taps ≥ 44 px, long Telugu notes wrap (tap sweep). |
| 19 | Destructive action protection | Done: deleting a mistake uses our own dialog, never `confirm()` (test). |
| 20 | Graceful error recovery | Done: a kit with no `mem`, `guide` or `res` still opens; a bad mistake list in a backup is refused whole (core test). |

Missing: native-speaker read of the Telugu/Hindi wording of the new labels and the 106 memory notes (C107).

# UX check: study methods + mistake reason (`03-kits/tracker-app`) · 5 Dec 2026

Screens added: "Today's method" card, "10 study methods from Japan and China" screen, "Why did it go wrong?" on the mistake form, most-common-reason box in the notebook. Tests: core 33, phone 36 (tap sweep of the methods screen and the form in Telugu, light + dark, 390 px): PASS.

| # | Pattern | New screens |
|---|---|---|
| 2 | Empty states | Done: the reason box shows only after 3 mistakes carry a reason; before that nothing empty is drawn (core test). |
| 6 | Smart form validation | Done: the reason is optional ("Not sure" by default); anything outside the 4 reasons is stored as none (core test). |
| 9 | Autosave | Done: the reason is saved with the mistake and survives reload and backup/restore (tests). |
| 18 | Mobile-optimised layout | Done: 10 method cards, long Telugu lines wrap, no sideways scroll, taps ≥ 44 px (tap sweep). |
| 20 | Graceful error recovery | Done: a kit without paper-mode flags gets the neutral wording; a backup with a bad reason value is cleaned, not refused (core test). |

Missing: native-speaker read of the Telugu/Hindi method wording (C107).

# UX check: plan v2, My papers, reading design, production pass (`03-kits/tracker-app`) · 5 Dec 2026 (A404 + this release)

Tests: `node --test 03-kits/tracker-app/tests/core.test.js` (46) and `python3 -m pytest 03-kits/tracker-app/tests -q` (52, 390 px, light + dark).

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | Done: a ticked day ("Day 2 of 3") shows at once with Undo; a keyboard tick keeps the focus on the same task after the redraw (test). |
| 2 | Skeleton loaders | Done: unchanged, skeleton first (test). |
| 3 | Inline editing | Not relevant: nothing to edit in place; papers and date change in a sheet. |
| 4 | Autosave | Done: papers, date, load and every tick save at once; "Papers saved" toast. |
| 5 | Loading states | Done: unchanged. |
| 6 | Empty states | Done: no plan lines when nothing is left; "Your exam date is not out yet" asks for a date. |
| 7 | Smart form validation | Done: "Keep at least one paper ticked." stays in the sheet; unknown paper numbers refused in the logic (test). |
| 8 | Destructive action protection | Done: unticking a paper deletes nothing and says so; "I have finished this topic" has Undo through the task tick. |
| 9 | Command palette / search | Not relevant: 4 tabs and one list per screen. |
| 10 | Keyboard support | Done: tab order follows the page, Enter ticks, Escape closes a sheet and focus returns to the button that opened it (test). |
| 11 | Reusable data table | Not relevant: no table added. |
| 12 | Notifications / toasts | Done: one toast at a time, hidden on tab change. |
| 13 | Onboarding | Done: kits with either/or papers ask "Which papers are you taking?" on Today until answered. |
| 14 | Tier-based UI | Not relevant: nothing is locked. |
| 15 | Search and filter | Not relevant. |
| 16 | Mobile-optimised layout | Done: every kit x 3 languages x every screen swept at 390 px on 5 Dec 2026 (864 checks, 0 problems); since 17 Dec 2026 the tracker's phone tests (`tests/test_app.py`, incl. the 390 px tap sweep light + dark) and its 57 logic tests run in CI (Kalpa quality, job `kit-tracker`); before that they did not, whatever this row said. The exam's full name shows in the header (two lines if needed). |
| 17 | Custom 404 | Done: unchanged. |
| 18 | Settings | Done: "My papers" under More. |
| 19 | Accessible contrast and structure | Done: axe-core (WCAG 2 A/AA + best practice) on 8 screens in Telugu light/dark, English, Hindi dark: 0 violations after the header became the page's h1. |
| 20 | Graceful error recovery | Done: a broken or hostile backup cannot strand a topic (it shows as one day left); a year of chaotic use is simulated in the tests. |

Missing: a native reader for the Telugu and Hindi wording (C107). "How to remember it" notes exist for Group 2 and Group 3 only.

# UX check: live updates (`03-kits/tracker-app`) · 5 Dec 2026

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | Done: new official dates are used at once; no reload. |
| 4 | Autosave | Done: the accepted update and "Got it" are kept on the phone. |
| 5 | Loading states | Done: the check runs in the background; "Check for updates now" answers with a toast (new, none, offline, could not check). |
| 6 | Empty states | Done: nothing is shown when there is nothing new; the More screen says when the last check was. |
| 8 | Destructive action protection | Done: an update never touches ticks; the student's own date is kept until they choose the official one. |
| 12 | Notifications | Done: one card on Today with the date, what it is, and the official link; dismissed with "Got it". |
| 16 | Mobile layout | Done: card buttons and links 44 px or more, no sideways scroll, light + dark (test). |
| 20 | Graceful error recovery | Done: offline, broken, oversized or hostile live file changes nothing and shows no error (test). |

Other rows: not relevant to this change (no new form, table, search, tier or page).

# UX check: planner upgrades, fresh start + getting started + subject badge (`03-kits/tracker-app`) · 22 Dec 2026

Owner's pick, 22 Dec 2026 ("Build all three"). Honest psychology only: fresh start (Dai, Milkman & Riis 2014), endowed progress with true steps only (Nunes & Drèze 2006), earned badges. No streak guilt, no new notifications.
Tests: `node --test 03-kits/tracker-app/tests/core.test.js` (62, incl. 5 new: start-day maths, start before/after, backup, true steps, badge) PASS; phone test `test_fresh_start_getting_started_and_subject_badge` (390 px light + dark, tap sweep, Telugu) added, runs in CI (no Chromium in the build sandbox).

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | Done: a tick on Today updates the "Getting started" count on the redraw; the badge appears or goes the moment a topic's status changes on Progress. |
| 2 | Empty states | Done: before a chosen start day Today says "Fresh start on Mon, 28 Dec" with "Start today instead", never a blank list or "all done". |
| 4 | Autosave | Done: start day, calendar step and "hide" are saved on the phone and survive reload and backup/restore (core test). |
| 6 | Smart form validation | Done: only today, next Monday or the 1st of next month can be chosen; a day on or after the exam is not offered; a junk, past or far start in a backup becomes today (core test). |
| 8 | Destructive action protection | Done: changing the start day touches no ticks; "Start today instead" is one tap back. |
| 10 | Keyboard support | Done: every new control is a real button with a visible focus ring; "Do it" moves focus to the step's place (first task, or the reminder time). |
| 12 | Notifications | Done: nothing new; the calendar file starts on the chosen day. |
| 13 | Onboarding | Done: welcome step 4 asks "When do you start?" with the real dates; "Getting started" lists 4 real steps, 2 already true. |
| 16 | Mobile-optimised layout | Done: start buttons 52 px, step buttons 44 px, long Telugu lines wrap, no sideways scroll (phone test). |
| 19 | Accessible contrast and structure | Done: badge is world-colour text on the panel (same pair as the existing task tags) with an aria-label naming the subject; the steps carry "done / not done yet" for screen readers; motion follows reduced-motion. |
| 20 | Graceful error recovery | Done: an exam date that moves before a chosen start day makes the plan start today (core test). |

Other rows: not relevant to this change (no new table, search, tier or page). Missing: native-speaker read of the new Telugu/Hindi strings (C107).

## Verified buyer reviews (22 Dec 2026): review form `00-hq/site/review/` and the reviews block on kit pages
| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | Not relevant: a review save must be confirmed by the server before "saved" shows. |
| 2 | Skeleton loaders | Done: the form shows grey skeleton lines while the order loads. |
| 5 | Loading and empty states | Done: zero shown reviews = the block stays hidden (no placeholder); a broken or old link shows a plain message. |
| 6 | Autosave | Not relevant: a short form; on a failed save the words stay in the boxes. |
| 7 | Smart form validation | Done: rating required with a message, 600/40 character caps with a live counter, server checks again. |
| 8 | Destructive-action protection | Done: "Delete my review" asks "Delete your review for good?" with "Keep it" focused. |
| 9 | Graceful error recovery | Done: offline and server errors keep the form and say what to do; double taps save once. |
| 12 | Mobile layout | Done in code (48 px stars and fields, 52 px button); 390 px tap sweep runs in CI (not run in the build session: no browser). |
| other rows | as above for the shop pages | unchanged |


# UX check: study app (`03-kits/study-app`) · 23 Dec 2026 (draft PR, not live)

Against `00-hq/design/UX-PATTERNS.md`. One offline PWA for every exam. Tests: `node --test 03-kits/study-app/tests/*.test.js` (54) and `python3 -m pytest -q 03-kits/study-app/tests` (phone flows + 390 px tap sweep light + dark on every screen, the reset dialog and 404; run in CI, `.github/workflows/study-app.yml`).

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | Done: a grade shows its toast and next date at once; the write to IndexedDB happens in the same tap. |
| 2 | Skeleton loaders | Done: grey cards in `index.html` until the plan loads; reduced motion stops the shimmer. |
| 3 | Command palette | Not relevant: phone-first, 4 tabs. |
| 4 | Persistent navigation | Done: same bottom bar on every screen (Today, Syllabus, Progress, Settings), 64 px, safe-area padding; study and review screens keep "Back to today". |
| 5 | Loading and empty states | Done: "Nothing due today", "No new topics today", "Study and test a few topics first", filter with no rows says so. |
| 6 | Autosave | Done: every tap (grade, settings, repair, today's list) saves to IndexedDB at once; no Save buttons. |
| 7 | Debouncing | Not relevant: no search or server calls. |
| 8 | Throttling | Done: a grade button disables itself on the first tap (no double review); MCQ options take one answer. |
| 9 | Smart form validation | Done: exam date checked on Next/change (after today, within 3 years), inline message with `aria-invalid`; papers step needs one paper. |
| 10 | Bulk actions | Not relevant: one topic at a time is the method. |
| 11 | Reusable data table | Not relevant: lists are cards on a phone. |
| 12 | Advanced filtering | Done: Syllabus filters All / Not started / Started / Due. |
| 13 | Keyboard shortcuts | Not relevant: phone-first; skip link + real buttons, so Tab/Enter work (test). |
| 14 | Tier-based UI indicators | Done as a placeholder: Settings > Pro says "not on sale yet, everything is free"; nothing is locked. |
| 15 | Onboarding data capture | Done: language, exam, papers (when the exam has alternatives), date (official date filled in with its source), hours + study days, placement; no account. |
| 16 | Referral and affiliate pages | Not relevant: no affiliate links; the only outside link is the official notice. |
| 17 | Custom 404 page | Done: `404.html` EN + TE, noindex, "Open my study plan", 44 px (sweep). |
| 18 | Mobile-optimised layout | Done: 390 px light + dark phone settings (the app stays white), nothing covered, taps ≥ 44 px, no sideways scroll (tests). |
| 19 | Destructive action protection | Done: Delete everything needs the typed word DELETE in our dialog; a backup import has Undo (tests). |
| 20 | Graceful error recovery | Done: a screen error shows "Your saved progress is safe" + Try again; blocked storage keeps the app working in memory with a banner (test); offline after first open (test); a bad backup file is refused with a plain reason (test). |
