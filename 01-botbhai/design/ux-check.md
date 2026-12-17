# UX check: BotBhai web (chat, dashboard, inbox, billing) · 9 Nov 2026

Against `00-hq/design/UX-PATTERNS.md`. Draft by the free-model agent (K049, 20 rows); every row checked against the code by Claude, wrong rows corrected.
Tests: `bash 01-botbhai/botbhai/tools/test-all.sh` (includes `test_web_ux.py` for the fixes below and `test_taps.py`, the 390 px tap sweep in light + dark on all 5 screens). All PASS.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Fixed 9 Nov. Inbox reply shows your bubble at once ("Sending…"); if it fails it says "Not sent", keeps the bubble and puts your words back in the box. Chat page shows your message at once. |
| 2 | Skeleton loaders | ✅ Dashboard shimmer rows; fixed 9 Nov: inbox chat list and billing invoice list also show shimmer rows (`aria-busy`) until data arrives. All stop for reduced motion. |
| 3 | Command palette | ➖ Phone-first tools with 3–4 tabs; nothing to search across. |
| 4 | Persistent navigation | ✅ Dashboard tab bar fixed at the bottom on phones; inbox keeps the chat list one tap away (← back). |
| 5 | Loading and empty states | ✅ "No bookings today yet…", "Nobody is waiting for you. 🙌 The bot has it.", "No messages yet." |
| 6 | Autosave | ✅ Inbox reply draft and private note survive the 15-second refresh; the chat page keeps the conversation. The onboarding form (9 fields + services) keeps a draft on the phone (sessionStorage), restored on reload, cleared after sending, consent never kept; "Step 1/2/3 of 3" labels (test_onboard_ui.py, 17 Dec 2026). |
| 7 | Debouncing | ✅ Fixed 9 Nov. Lead search waits 250 ms after the last letter (test: 5 letters → at most 2 re-draws). |
| 8 | Throttling | ✅ One action at a time (`S.busy`) in inbox and billing; refresh only while the tab is visible. |
| 9 | Smart form validation | ✅ Fixed 9 Nov. Sign-in key on all 3 screens is checked when you leave the field, shows a plain error, and clears as soon as it is right (`aria-invalid`). |
| 10 | Bulk actions | ➖ A salon handles one chat or invoice at a time; no lists long enough to need it. |
| 11 | Reusable data table | ➖ Cards and timelines on a phone instead of tables; Excel download for the full table. |
| 12 | Advanced filtering | ✅ Status chips (Hot / All…, Needs you / Bot / Done, invoice status) + lead search. |
| 13 | Keyboard shortcuts | ✅ Ctrl/⌘ + Enter sends an inbox reply (agent had this as "not relevant"; corrected). |
| 14 | Tier-based UI indicators | ✅ A211, 13 Nov: the demo page's #offer section shows the 3 approved tiers (Starter once, Lite, Standard marked as the upgrade), rendered by `build.py` from `docs/sales/prices.json`, plus the "software you must learn vs BotBhai" comparison (no rival named) and "no per-staff fee". `tools/test_offer.py` checks it; tap sweep PASS at 390 px light + dark. In-app tier badges for the owner come when billing has more than one live plan. |
| 15 | Onboarding data capture | ➖ The owner gets a setup link with the key; no sign-up form on these screens. |
| 16 | Referral pages | ➖ Not part of the owner tools. |
| 17 | Custom 404 | ➖ App screens are single files; the public site's 404 is covered by the SEO site (A193). |
| 18 | Mobile-optimised layout | ✅ 390 px tap sweep passes on all 5 screens, light + dark. Fixed 9 Nov: chat quick replies, language and mode buttons, billing chips and the inbox phone link raised to 44 px. |
| 19 | Destructive action protection | ✅ Fixed 9 Nov. Inbox "Mark done" (hands the customer back to the bot) needs a second tap within 4 s. Billing "Void" already needed two taps. Excel download is not destructive (agent row corrected). |
| 20 | Graceful error recovery | ✅ Offline keeps the last data with a toast; failed actions say "Nothing was sent / changed"; a bad key returns to sign-in with a clear message. |

No ❌ left, so no new roadmap items. Also fixed while testing: `tools/test-all.sh` ignored failures inside its `a && b && c` chain of screen tests; each test now runs on its own line.

Glow-up pages (A199): same template and patterns as the client SEO site above; worst-case data tested in `tools/test_glowup.py` (no sideways scroll at 360 px, WhatsApp button never covered, images sized to avoid layout shift, cover photo loads first).

## A132 admin console (`web/admin.html`, 9 Dec 2026)
Same 20 patterns as billing, checked in `tools/test_admin_ui.py` at 390 px light + dark: shimmer rows until data (`aria-busy`), empty state ("No salons yet"), worst-case name (long Telugu + emoji) wraps, two-tap pause instead of a pop-up, one action at a time (`S.busy`), offline and error toasts, every tap ≥ 44 px (the "See a demo" link was 19 px: fixed), EN / తెలుగు toggle, read-only support view with "logged" banner and masked numbers, focus moves to the opened view. Not relevant: search/filter (a handful of salons for now; add when > 30, no roadmap id yet).

## A135 policy pack (`web/legal/`, 9 Dec 2026)
Static text pages, no forms or scripts. Checked in `tools/test_legal_pack.py` at 390 px light + dark: tap sweep (every button/list link ≥ 44 px, nothing covered), no sideways scroll (tables scroll inside their own box), Kalpa tokens + dark theme, Telugu summary at the top of every page, plain-English headings, one clear way back ("All policies" / "Back to the app"). Patterns about loading, empty, error, undo, forms and double-submit: not relevant (no data, no actions). Drafts are `noindex` until the lawyer read (C23), so the 20 SEO checks run when that flag is lifted at go-live.

## A136 team activity feed (dashboard "Your team's work" card, 9 Dec 2026)
Checked in `botbhai/tools/test_activity_feed.py` at 390 px light + dark (real built dashboard, OK + No taps, no sideways scroll, buttons ≥ 44 px on screen, no page errors).
| # | Pattern | Status |
|---|---|---|
| 1 | Clear next action | done: pending cards first-class, "OK, post it" / "No" on the card; "N need your OK" pill in the header |
| 2 | Feedback on every tap | done: buttons disable at once, toast says what happens next, pill changes to "OK'd · posting soon" / "You said no" |
| 3 | Undo / safe defaults | done: nothing posts without OK; No is final by design (re-ask makes the agent send a new card); decision audited |
| 4 | Empty state | done: "Nothing yet. When your agents do something, it shows here." (EN + Telugu) |
| 5 | Loading / offline | done: offline toast, tap again later; feed loads after the dashboard data |
| 6 | Errors in plain words | done: 409 "Already decided" reloads; other errors "Couldn't save. Try again." |
| 7 | Language | done: every word EN + Telugu through OwnerApp.t; agent names translated |
| 8 | Tap targets ≥ 44 px | done (tested) |
| 9 | Long / hostile text | done: server strips control + bidi chars, caps title 140 / body 1000; page uses text nodes only; body clamps at 5 lines |
| 10 | Pagination | done: 30 per page, "Show more" with a cursor |
| 11–20 | Dark mode, contrast, focus, no layout shift, consistent tokens, one primary per card, plain status words, relative time, no jargon, privacy | done: Kalpa tokens only (pill/btn classes), checked light + dark; no phone numbers or client ids in the feed |

## Add-on offer pages (`00-hq/site/botbhai/add-ons/`, 11 Dec 2026)

Static info pages, no JavaScript; the one form is the home page's (already checked). Generated by `botbhai/tools/addon_pages.py`, tested by `tools/test_addon_pages.py`, `00-hq/site/tests/test_seo.py` and the CI tap sweep on all 5 pages at 390 px light + dark.

| # | Pattern | Status |
|---|---|---|
| 1, 2, 7, 8, 10, 11, 12, 13, 14 | Optimistic UI, skeletons, debounce, throttle, bulk, tables-as-app, filters, shortcuts, tier labels | ➖ Static pages with no data loading or app actions. |
| 3 | Command palette | ➖ Five short pages. |
| 4 | Persistent navigation | ✅ Every offer page links back to all add-ons; the hub links home; buttons are 48 px. |
| 5 | Loading and empty states | ➖ Nothing loads. An unapproved price shows "Ask us for the price" instead of a blank. |
| 6, 9, 15 | Autosave, form validation, onboarding | ✅ Buttons open the home form (`/?addon=<slug>#signup`), which autosaves, validates on blur and asks only name + WhatsApp; the add-on is noted for Akhil (`test_form_ux.py`). |
| 16 | Referral pages | ➖ Not a referral offer. |
| 17 | Custom 404 | ✅ Site-wide `404.html`. |
| 18 | Mobile layout | ✅ One column at 390 px, light + dark from the Kalpa tokens; CI tap sweep. |
| 19 | Destructive action protection | ➖ Nothing to delete or send from these pages. |
| 20 | Graceful error recovery | ✅ Pages work with no JavaScript and offline once loaded; the form keeps details on failure. |
