# PinVeil (b8 micro-app) · v0.1, 19 Dec 2026

A PIN pad that cameras and AI can't read. Idea: Akhil, 19 Dec 2026 ("numbers always change positions… real layer of security"; then "Shuffle them too" and "use privacy screen technique or some other mechanism").

**Status:** built and tested, NOT live (CLAUDE.md rule 9). No payments, no domain, no trademark filing yet: those wait on Akhil.

## What it does
Every mode reshuffles the numbers after every tap (secure random). Two layers hide the layout itself:
1. **Shuffle**: stops a camera/AI that sees only the hand, finger smudges and tap-recording scripts.
2. **Earphones (Earphone Shift)**: a secret 0-9 is spoken into earphones before each tap; the user taps the last digit of digit + secret. The key a camera sees pressed is a one-time-pad-masked digit, so even a camera seeing screen + hand gets nothing.
3. **Phone Veil**: the big screen shows blank keys; the user's own phone shows the labels. Since 22 Dec the big screen shows a QR code: the phone scans it and gets each layout through `/pinveil/api/relay` (Netlify function + Blobs, `00-hq/site/netlify/functions/pv-relay.mjs`), encrypted in the browser with AES-256-GCM. The key and room id live only in the QR link's #fragment, so the server holds ciphertext it can't read; messages are bound to room + sequence number; rooms expire in 10 minutes. Same-browser pairing (BroadcastChannel) still works as a fallback.
Honest limit: anyone who also sees the user's phone or hears their earphones still gets the PIN.

## Files
- `src/relay.js` Phone Veil across devices (encrypt, send, poll) · `src/render.js` + `vendor/qrcode.js` QR code (copied from Kalpa QR, MIT)
- `src/core.js` maths (shuffle, decode, shift, watcher table, lockout, PBKDF2) · `src/keypad.js` the `<pin-veil>` web component + phone view · `src/app.js` demo page · `src/phone.js` phone view page
- `index.html` client page (demo, comparison, plans, FAQ) · `phone.html` private phone view (noindex) · `privacy.html` · `404.html`
- Research, sources, the business case and the GitHub comparison (22 Dec): `../research/pinveil-2026-12-19.md`
- Theme: set `--pv-key-bg`, `--pv-key-fg`, `--pv-key-border`, `--pv-fn-fg`, `--pv-radius` on `<pin-veil>` to use your own colours

## Commands
- `cd 08-microapps/pinveil && npm ci --ignore-scripts && npm test` (27 tests: core, jsdom, relay encryption against the real relay function)
- Browser, 390 px light + dark in Chromium: `npm run test:browser` (needs Playwright; runs in `.github/workflows/pinveil.yml`)
- Checks: `python3 00-hq/tools/eng_check.py pinveil --md` · `python3 00-hq/site/tests/test_seo.py 08-microapps/pinveil https://pinveil.netlify.app/ --private=phone.html` · `node 00-hq/design/polishcheck.mjs`

## Use it in a product
```html
<script src="core.js"></script><script src="keypad.js"></script>
<pin-veil length="4" mode="shuffle|shift|veil" channel="RANDOM16HEX"></pin-veil>
<!-- events: pinveil-done {pin}, pinveil-change {count,length}, pinveil-shift {shift} (speak it) -->
```
