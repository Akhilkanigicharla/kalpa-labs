# Kalpa QR (b8 micro-app 1) · v1, not live

Free QR codes for **links, UPI payments, Wi-Fi, text and phone numbers** that never expire. The data sits inside the code itself, made in the phone's browser: no account, no trial, no server, nothing typed leaves the phone (CSP `connect-src 'none'`). English, Telugu, Hindi. Light + dark.

Why: dynamic-QR sites whose codes die after a free trial are the #1 complaint in this market (see `../README.md`, `../research/`).

| File | What |
|---|---|
| `index.html`, `styles.css`, `src/app.js` | The page (Kalpa design system, `tokens.css`) |
| `src/payload.js` | Form → QR text (URL, UPI deep link, Wi-Fi, text, tel) with validation |
| `src/render.js` | Text → QR matrix (UTF-8) → SVG; PNG drawn on a canvas in `app.js` |
| `vendor/qrcode.js` | qrcode-generator 2.0.4, MIT, unmodified (`vendor/README.md`) |
| `test/` | `npm test`: unit + round-trip decode (jsQR) + 390 px Chromium test, light + dark |
| `design/` | `eng-check.md`, `ux-check.md` |

Run tests: `cd 08-microapps/qr && npm install && npm test`.

**Not built yet (v1.1):** editable *dynamic* codes (a short link you can re-point later). That needs a small server + database; it waits for a free host Akhil approves (CEO queue). Nothing here is deployed until Akhil says "go" (CLAUDE.md rule 9). Canonical URLs assume `https://kalpa-qr.netlify.app/` as a placeholder.
