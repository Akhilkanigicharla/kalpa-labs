# Kalpa study app (b3)

One offline phone app (PWA) for every exam kit: a daily plan from the exam date, hours a day and the official marks;
a self-test after every topic; FSRS revision scheduling; Telugu + English. Research and decisions:
`03-kits/research/study-app-research-2026-12-23.md`. Not live: nothing is deployed until Akhil says go.

## Why a new folder and not a bigger tracker
The tracker (`03-kits/tracker-app`) is one app per exam, keeps data in localStorage, and its `app.js` (1,109 lines) and
`core.js` (561) may only shrink under the 300-line rule. The study app needs one app for all exams, IndexedDB, a review
log and an exam picker. So it is new code, but it **reuses the tracker's whole data pipeline** (`build.py` imports
`exams()` and `kit_json()` unchanged): the same official syllabus, the same topic ids (a tracker backup imports), the
same official dates, the same self-hosted Noto Sans Telugu, `tokens.css` and the Kalpa tap feedback.

## Commands
- Unit tests (no install): `node --test 03-kits/study-app/tests/*.test.js`
- Build: `python3 03-kits/study-app/build.py [--out DIR] [--only EXAM]` (default `dist/`, git-ignored)
- Phone tests (Playwright Chromium): `python3 -m pytest -q 03-kits/study-app/tests` · CI: `.github/workflows/study-app.yml`

## Map
| File | Job |
|---|---|
| `web/js/planner.js` | daily plan, interleaved order, load cap, re-plan after missed days |
| `web/js/scheduler.js` | ts-fsrs 5.4.2 wrapper (`web/vendor/`, MIT, unmodified), review-log rows |
| `web/js/streak.js` | weekly goal and the free repair |
| `web/js/recall.js`, `placement.js` | test formats, checked questions, placement |
| `web/js/store.js`, `db.js`, `backup.js` | IndexedDB state + review log, backup file in/out (tracker backups too) |
| `web/js/sync.js`, `pro.js` | sync adapter and Pro gate: both OFF |
| `web/js/ui/*.js`, `web/i18n/*.json` | screens; English and Telugu strings (same keys, tested) |

## Sync: what Akhil creates (only when he wants it; nothing here is wired)
1. A free Supabase project (Auth + Postgres). Note: the free plan pauses after a quiet week and has no backups; the
   company's `db-backup.yml` pattern would cover backups.
2. Auth: email sign-in with a one-time link (no passwords in our app); add the app's https address as a redirect URL.
3. One table, `study_events (id text primary key, user_id uuid not null default auth.uid(), kind text, exam text,
   at timestamptz, body jsonb)`, with row level security on and one policy for each of select/insert:
   `user_id = auth.uid()`.
4. Give the project URL and the anon (public) key to the build as settings (not secrets in chat); then `SYNC.enabled`
   goes on in `web/js/sync.js` and the URL is added to `connect-src` in `web/_headers` and `web/index.html`.
Until then: Settings > Save a backup file moves a student to a new phone.

## Pro
`web/js/pro.js` is a placeholder: payments off, nothing locked, no price shown. When Akhil sets a price and says go,
the licence check from the payment webhook (Razorpay India + PayPal abroad, `00-hq/design/PAYMENTS.md`) replaces `isPro()`.
