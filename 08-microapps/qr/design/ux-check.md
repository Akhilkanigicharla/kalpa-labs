# UX check: Kalpa QR (08-microapps/qr) · 8 Dec 2026 (A448)

Against `00-hq/design/UX-PATTERNS.md`. ✅ done · ➖ not relevant (why) · ❌ missing (roadmap id).
Proof run 8 Dec: `npm test` (8 pass, incl. a 390 px Chromium run in light + dark that decodes every type from the screen and from the downloaded PNG with jsQR), tap sweep `00-hq/site/tests/test_tap_sweep.py` on `/` and `/privacy.html` → PASS, `eng_check.py qr` 0 FAIL, `test_seo.py` PASS.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ➖ No server: the code is drawn on the phone in the same frame. |
| 2 | Skeleton loaders | ➖ Nothing loads from a network (CSP `connect-src 'none'`). |
| 3 | Command palette | ➖ One form with five types; a search box adds nothing. |
| 4 | Persistent navigation | ✅ Five type buttons always at the top of the form (`aria-pressed`), language + theme in the header. |
| 5 | Loading and empty states | ✅ Result card stays hidden until a valid code exists; result area is `aria-live`. |
| 6 | Autosave | ➖ Only language + theme are remembered (localStorage, try/catch). Form data is not kept on purpose: it can hold a Wi-Fi password. |
| 7 | Debouncing | ➖ Work happens on button press, not while typing. |
| 8 | Throttling | ➖ No scroll/drag handlers. |
| 9 | Smart form validation | ✅ `payload.js`: http(s)-only links, UPI ID pattern, ₹0.01–1,00,000 with 2 decimals, WPA 8+ chars, Indian 10-digit → +91; plain-language error in the user's language. |
| 10 | Bulk actions | ❌ Many codes from a CSV (menus, asset tags): later version, not in v1 (A448 follow-up). |
| 11 | Reusable data table | ➖ No list of records in v1. |
| 12 | Advanced filtering | ➖ No list to filter. |
| 13 | Keyboard shortcuts | ➖ Phone-first; Enter submits the form, native controls keep keyboard access. |
| 14 | Tier-based UI indicators | ➖ Free only; no paid tier until Akhil decides (CEO queue). |
| 15 | Onboarding data capture | ➖ No account; the form is the first screen. |
| 16 | Referral pages | ➖ Not live yet. |
| 17 | Custom 404 | ✅ `404.html`: plain words ("codes you made still work") + 44 px button back. |
| 18 | Mobile-optimised layout | ✅ 390 px light + dark, no sideways scroll, every control ≥ 44 px (browser test + tap sweep). |
| 19 | Destructive action protection | ➖ Nothing to delete. |
| 20 | Graceful error recovery | ✅ Too-long text caught (`code length overflow`) and explained; storage errors ignored; bad input never hides the form. |


## Kalpa QR Pro dashboard (`dynamic.html`) · 23 Dec 2026
Proof: `test/dyn.browser.js` (390 px Chromium, light + dark, page talking to the real Worker), `test/dyn.test.js`, `worker` `npm test`.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ➖ Writes wait for the server's answer on purpose: a code that looks saved but isn't would be printed. Buttons show busy instead. |
| 2 | Skeleton loaders | ✅ Code list, scans and history show grey shapes while loading (reduced motion: no shimmer). |
| 3 | Command palette | ➖ Few actions per code; all visible as buttons. |
| 4 | Persistent navigation | ✅ Plan line with export and sign out at the top; language + theme in the header. |
| 5 | Loading and empty states | ✅ "No codes yet", "No scans in this time", "Nothing yet" for history; `aria-busy` while loading. |
| 6 | Autosave | ➖ Forms are short and saved on Save; the account key is kept only if "Keep me signed in" is ticked. |
| 7 | Debouncing | ➖ No search-as-you-type. |
| 8 | Throttling | ✅ Server-side: per-account and per-address rate limits with plain "please wait" words. |
| 9 | Smart form validation | ✅ Link required before sending; the server's checks (scheme, private hosts, UPI shape) come back as plain words in place. |
| 10 | Bulk actions | ✅ Bulk CSV upload (Pro, 500 rows, bad rows listed by row number); CSV export of every code. |
| 11 | Reusable data table | ✅ One code card component for every row (label, short link, target, badges, actions). |
| 12 | Advanced filtering | ❌ Search/filter of codes: later, once owners have many codes (A448 follow-up). |
| 13 | Keyboard shortcuts | ➖ Phone-first; native controls, a real `<dialog>` (Esc cancels), skip link. |
| 14 | Tier-based UI indicators | ✅ Plan line ("Free plan: 2 of 3 codes" / "Pro until <date>"); Pro-only fields disabled with a reason; Get Pro hidden while payments are off. |
| 15 | Onboarding data capture | ✅ One tap makes an account key; nothing else asked (no email, no name). |
| 16 | Referral pages | ➖ Not live yet. |
| 17 | Custom 404 | ✅ Worker: unknown short link page in EN/TE/HI; site 404.html. |
| 18 | Mobile-optimised layout | ✅ 390 px light + dark, no sideways scroll, every control ≥ 44 px (browser test). |
| 19 | Destructive action protection | ✅ Delete code: confirm dialog that says printed copies stop working; delete account: type DELETE + dialog; the key file warns it can't be reset. |
| 20 | Graceful error recovery | ✅ Reads retry twice by themselves; list error box with Try again; offline bar; server 500 page says the codes still work. |
