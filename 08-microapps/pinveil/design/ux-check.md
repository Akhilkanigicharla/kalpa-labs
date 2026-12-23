# UX check: PinVeil (08-microapps/pinveil) · 22 Dec 2026 (v2 site)

Against `00-hq/design/UX-PATTERNS.md`. ✅ done · ➖ not relevant (why) · ❌ missing (next step).
Pages: landing with live sandbox (`index.html`), dashboard (`dashboard/`), docs (`docs/`, 7 pages), status (`status/`), Phone Veil phone page (`phone.html`), privacy, 404.
Proof: `npm test` (18 jsdom tests against the in-memory fake API in `test/fake-api.js`), `npm run test:browser` (390 px Chromium, light + dark, screenshots uploaded by `.github/workflows/pinveil.yml`), `eng_check.py` pinveil 0 FAIL, `test_seo.py` PASS, `launch20.py` 0 FAIL, `polishcheck.mjs` clean, `tap_sync.py` 0 problems.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Dashboard: an added or removed website shows at once and is put back with a message if the save fails (`saveOrigins`). Pad: dots and the same pulse on the tap's frame. |
| 2 | Skeleton loaders | ✅ Dashboard boot, usage chart and events rows; status checks; phone page while pairing. Reduced motion: no shimmer. |
| 3 | Command palette | ✅ Dashboard: Ctrl/Cmd+K (and the search button) to jump to a view, make a project, open docs, sign out. |
| 4 | Persistent navigation | ✅ Site: same top bar and footer on every public page, docs side nav (folds on phones). Dashboard: side nav on desktop, bottom tab bar under 880 px. |
| 5 | Loading and empty states | ✅ "Create your first project" with the one field it needs; "No live events yet…"; "No websites yet…"; usage "No PIN entries yet"; sandbox "Set a test PIN to wake the keypad". |
| 6 | Autosave | ✅ Project name saves as you type (debounced, "Saving…" then "Saved"); a failed save keeps the typing and says so. |
| 7 | Debouncing | ✅ Sandbox PIN check and website check wait 300 ms; project rename 700 ms. |
| 8 | Throttling | ✅ Every action button disables while its request runs (`setBusy`); API GETs back off (400 ms, 800 ms + jitter); POSTs are never retried on their own. |
| 9 | Smart form validation | ✅ On blur and submit, next to the field: test PIN (digits, 4-8, 1234/1111/1212-style refused like the server), business and project names (1-60), websites (https only, no path, localhost explained), webhook (public https). |
| 10 | Bulk actions | ➖ Keys and webhooks are per mode, two at most; nothing to select in bulk. |
| 11 | Reusable data table | ✅ One `.scroll` table style; the events table turns into stacked rows under 700 px. |
| 12 | Advanced filtering | ✅ Events: Live/Test switch and type chips (right, wrong, locked, pairing refused, unlocked). |
| 13 | Keyboard shortcuts | ✅ Dashboard: 1-4 views, Ctrl/Cmd+K, ? lists them; the pad: one tab stop, arrow keys move. Never the only way. |
| 14 | Tier-based UI indicators | ✅ Live webhooks marked "Starter plan" and locked on Free with the reason; New project disabled at the plan's project count with a title saying why; pricing table per plan. |
| 15 | Onboarding data capture | ✅ Sign-up asks only a business name (and a passkey); first project asks only a name; a "Getting set up" checklist shows what's next. |
| 16 | Referral pages | ➖ Not live yet. |
| 17 | Custom 404 | ✅ `404.html` with the five pages people want and a way to report the link. |
| 18 | Mobile-optimised layout | ✅ 390 px light + dark: no sideways scroll (tables and code scroll in their own box), 16 px inputs, 44 px targets, safe-area padding for the tab bar (browser test). |
| 19 | Destructive action protection | ✅ Roll key, revoke keys, remove website, roll or remove webhook: a dialog names the project and what stops working; revoking live keys needs the project name typed. Secrets dialog can't close until "I've stored it" is ticked. Never `confirm()`. |
| 20 | Graceful error recovery | ✅ Sandbox 503: "The sandbox is resting…", 429 and expiry explained; dashboard load errors keep data and offer Retry; 401 returns to sign-in with the reason; offline banner; status page says "Unknown" when it can't reach the check; phone page explains used, expired and cancelled codes. |

## Design polish (DESIGN-POLISH.md, by hand)
- One hue: every tint, line and "night" surface is `--l7` (dusk) mixed toward black or the panel; state colours only for state.
- Mono numerals with slashed zeros on keys, codes, IDs, match codes and tables; prices stay in the display face.
- The keypad is the one physical object: layered caps with an edge and a drop, screws, an LED and a recessed window; every key gives the same press so feedback says nothing about which key.
- Not checked in a real browser from the build machine (no Chromium there): the CI run's screenshots (artifact `pinveil-screenshots`) are the first visual review.
