# PinVeil (b8 micro-app) · v0.1, 19 Dec 2026

A PIN pad that cameras and AI can't read. Idea: Akhil, 19 Dec 2026 ("numbers always change positions… real layer of security"; then "Shuffle them too" and "use privacy screen technique or some other mechanism").

**Status:** built and tested, NOT live (CLAUDE.md rule 9). No payments, no domain, no trademark filing yet: those wait on Akhil.

## What it does
Every mode reshuffles the numbers after every tap (secure random). Two layers hide the layout itself:
1. **Shuffle**: stops a camera/AI that sees only the hand, finger smudges and tap-recording scripts.
2. **Earphones (Earphone Shift)**: a secret 0-9 is spoken into earphones before each tap; the user taps the last digit of digit + secret. The key a camera sees pressed is a one-time-pad-masked digit, so even a camera seeing screen + hand gets nothing.
3. **Phone Veil**: the big screen shows blank keys; the user's own phone shows the labels. v0.1 pairs windows in one browser (BroadcastChannel); cross-device QR pairing needs a small relay server (Pro, next).
Honest limit: anyone who also sees the user's phone or hears their earphones still gets the PIN.

## Files
- `src/core.js` maths (shuffle, decode, shift, watcher table, lockout, PBKDF2) · `src/keypad.js` the `<pin-veil>` web component + phone view · `src/app.js` demo page · `src/phone.js` phone view page
- `index.html` client page (demo, comparison, plans, FAQ) · `phone.html` private phone view (noindex) · `privacy.html` · `404.html`
- Research, sources and the business case: `../research/pinveil-2026-12-19.md`

## Commands
- `cd 08-microapps/pinveil && npm ci --ignore-scripts && npm test` (22 tests: core + jsdom)
- Browser, 390 px light + dark in Chromium: `npm run test:browser` (needs Playwright; runs in `.github/workflows/pinveil.yml`)
- Checks: `python3 00-hq/tools/eng_check.py pinveil --md` · `python3 00-hq/site/tests/test_seo.py 08-microapps/pinveil https://pinveil.netlify.app/ --private=phone.html` · `node 00-hq/design/polishcheck.mjs`

## Use it in a product
```html
<script src="core.js"></script><script src="keypad.js"></script>
<pin-veil length="4" mode="shuffle|shift|veil" channel="RANDOM16HEX"></pin-veil>
<!-- events: pinveil-done {pin}, pinveil-change {count,length}, pinveil-shift {shift} (speak it) -->
```
