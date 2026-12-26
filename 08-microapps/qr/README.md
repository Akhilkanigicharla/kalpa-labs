# Kalpa QR (b8 micro-app 1) · v1 + Kalpa QR Pro, not live

Free QR codes for **links, UPI payments, Wi-Fi, text and phone numbers** that never expire. The data sits inside the code itself, made in the phone's browser: no account, no trial, no server, nothing typed leaves the phone (CSP `connect-src 'none'`). English, Telugu, Hindi. Light + dark.

Why: dynamic-QR sites whose codes die after a free trial are the #1 complaint in this market (see `../README.md`, `../research/`).

| File | What |
|---|---|
| `index.html`, `styles.css`, `src/app.js` | The page (Kalpa design system, `tokens.css`) |
| `src/payload.js` | Form → QR text (URL, UPI deep link, Wi-Fi, text, tel) with validation |
| `src/render.js` | Text → QR matrix (UTF-8) → SVG; PNG drawn on a canvas in `app.js` |
| `src/style.js`, `src/design-ui.js` | Designer (24 Dec 2026): dot shape (square, rounded, dots), rounded corners, colours with a 4.5:1 contrast floor, a logo in the middle (protection goes to Highest; a one-module clear ring), words under the code. Every change is read back with jsQR at three sizes and the page says whether it scans. PNG and SVG come from one geometry |
| `vendor/qrcode.js` | qrcode-generator 2.0.4, MIT, unmodified (`vendor/README.md`) |
| `test/` | `npm test`: unit + round-trip decode (jsQR) + 390 px Chromium test, light + dark. `test/design.browser.js`: 18 designs (3 dot shapes x 2 corners x no logo / photo logo / SVG logo) read back on screen and as PNG at 320, 500 and 760 px |
| `design/` | `eng-check.md`, `ux-check.md` |

Run tests: `cd 08-microapps/qr && npm ci --ignore-scripts && npm test` (pages), `cd worker && npm test` (Worker),
`npx playwright install chromium && npm run test:browser` (390 px phone tests). CI: `.github/workflows/qr-pro.yml` on every PR.

## Kalpa QR Pro (dynamic codes), built 23 Dec 2026, not live

A printed code points to a short link that the owner can re-point later. **Codes keep redirecting even after Pro ends**;
the plan only decides how many codes can be made and edited. Owners sign in with an account key (no email, no password).

| File | What |
|---|---|
| `worker/` | Cloudflare Worker + D1: redirects at `/<slug>`, owner API under `/api`, abuse reports, Pro claim, admin tools. `npm test` = 58 tests on a D1 stand-in over Node's built-in SQLite (`worker/test/d1.js`) |
| `dynamic.html`, `dyn.css`, `src/dyn/*` | Owner dashboard: key (shown once), codes in pages of 20, make/edit/delete, QR PNG/SVG, scans by day/country/device, history, CSV export, bulk CSV (Pro), delete account. EN/TE/HI, light + dark |
| `tools/rescan.mjs` | Nightly fraud re-scan (`qr-rescan.yml`) against Phishing.Database (MIT); flags for a human look |
| `test/dyn.test.js`, `test/dyn.browser.js` | Page unit tests; 390 px Chromium test where the page talks to the real Worker |
| `00-hq/brain/runbooks/kalpa-qr.md` | Health, deploy, rollback, switching off a code, backups and restore |

| Free | Pro (prices are proposals, not approved) |
|---|---|
| 3 dynamic codes, re-point any time, 30 days of scans | Unlimited codes, own short names, bulk CSV up to 500 rows, 2 years of scans |
| Check page shown for 7 days after every re-point (anti-hijack) | Same |
| Codes never stop redirecting | When Pro ends: every code still redirects; editing pauses above 3 codes; deleting still works |

Safety built in (research: `/mnt/project-files/guides/papers-2026-12-23.md`): scheme allow-list (http/https/upi/tel/mailto),
no credentials in links, no private-network or loop targets, blocked hosts, a 7-day "you're going to <site>" page after every
re-point, nightly re-scan, a report form on every check page, switch-off without a deploy, deleted short names never re-used,
no IP or user agent stored, numbers under 10 shown as `<10` in exports.

**Waits on Akhil:** Pro prices (catalog `qr-pro-*`, `on_sale: false`), the short domain, creating the D1 database and the
`CLOUDFLARE_*` / `QR_ADMIN_TOKEN` secrets, then "Kalpa QR deploy" with `go`; serving `dynamic.html` from kalpalabs.dpdns.org
(`/qr/`) so it can read the checkout's unlock; confirming with the Phishing.Database maintainers that their list may be used in
a paid product. Nothing here is deployed until Akhil says "go" (CLAUDE.md rule 9). Canonical URLs assume
`https://kalpa-qr.netlify.app/` as a placeholder.
