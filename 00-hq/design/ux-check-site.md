# UX check: Kalpa site (kalpalabs.dpdns.org) · 9 Nov 2026

Against `00-hq/design/UX-PATTERNS.md`. Tests: `test_tap_sweep.py`, `test_chat_button.py`, `test_form_ux.py`, `test_seo.py` (all PASS, 390 px light + dark).

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Chat shows your message at once, then a typing bubble; a failed reply shows the offline answer instead of nothing. |
| 2 | Skeleton loaders | ✅ Chat typing bubble while waiting; page is static HTML (no data loads that need a skeleton). |
| 3 | Command palette | ➖ Phone-first marketing page with 6 sections; nothing to jump between. |
| 4 | Persistent navigation | ✅ Top nav on desktop, fixed bottom bar on phones (lifted above the Netlify badge). |
| 5 | Loading and empty states | ✅ Chat opens with a greeting + 3 starter questions (never an empty box); the products section shows the BotBhai panel from the HTML before app.js runs (17 Dec 2026 audit; `tests/test_home_static.py`). |
| 6 | Autosave | ✅ Pilot form draft (name, phone, interest) saved in this browser as you type, restored after reload, deleted after sending. |
| 7 | Debouncing | ✅ Draft save waits 250 ms after typing stops; chat sends only on Send. |
| 8 | Throttling | ✅ Chat and form buttons disable while sending; form button says "Sending…". |
| 9 | Smart form validation | ✅ Inline messages under each field on blur, in English or Telugu; Indian mobile check (accepts +91, 91…, 0…, spaces); focus jumps to the first problem. |
| 10 | Bulk actions | ➖ No lists. |
| 11 | Reusable data table | ➖ No tables. |
| 12 | Advanced filtering | ➖ No data to filter. |
| 13 | Keyboard shortcuts | ➖ Marketing page; Enter sends chat and form already. |
| 14 | Tier indicators | ➖ Nothing is on sale yet (no paid tier). Revisit when plans go on sale. |
| 15 | Onboarding capture | ✅ Pilot form asks only interest, name, WhatsApp number + plain-words DPDP consent. |
| 16 | Referral / affiliate | ➖ No live paid product yet. Revisit at launch. |
| 17 | Custom 404 | ✅ Branded noindex 404 with a Telugu line and buttons home / chat (live since 9 Nov). |
| 18 | Mobile layout | ✅ Tap sweep: nothing covered or off-screen, taps ≥ 44 px, light + dark. |
| 19 | Destructive action protection | ➖ Nothing on the page deletes or cancels. |
| 20 | Graceful error recovery | ✅ Chat: 30 s timeout → offline answer, status dot turns amber. Form: offline detected before sending, failure says "your details are safe" with a Try again button, nothing lost. |

## Article pages (23 Dec 2026): `/kits/tg-tet-2027/`, `/kits/tg-tet-2027/te/`, `/guides/restore-closed-chrome-tabs/`
Static reading pages on `v2/article.css` (white only, Kalpavruksha tree that sways, tap feedback). Tests: `test_seo.py` PASS,
`polishcheck.mjs` and `vibecheck.mjs` clean, `tap_sync.py --check` 0 problems; 390 px tap sweep runs in CI (quality.yml).

| # | Pattern | Status |
|---|---|---|
| 1, 6–9, 15, 16, 19 | Optimistic UI, autosave, debounce, throttle, form validation, onboarding, referral, destructive protection | ➖ No forms, saves or actions: reading pages. |
| 2, 5 | Skeleton / loading and empty states | ✅ Everything is in the HTML; nothing loads after the page. |
| 3, 10, 12, 13 | Command palette, bulk actions, filtering, shortcuts | ➖ One article; an "On this page" jump list instead. |
| 4 | Persistent navigation | ✅ Top bar with home and one link, breadcrumb, jump list, footer links. |
| 11 | Data table | ✅ Dates, marks and shortcuts tables scroll inside their own box with a caption; the page never scrolls sideways. |
| 14 | Tier indicators | ➖ Nothing for sale on these pages. |
| 17 | Custom 404 | ✅ Site-wide 404 page. |
| 18 | Mobile layout | ✅ One column at 390 px, taps ≥ 44 px, rows end left of the Netlify badge; CI tap sweep. |
| 20 | Graceful error recovery | ✅ No scripts needed to read; fonts swap in; the tree stops for reduced motion. |
