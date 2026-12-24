# PinVeil (b8 micro-app) · v2 web

A server-checked PIN pad for screens people can watch (kiosks, shop counters, gym and door tablets, staff logins, web wallets),
sold worldwide by Kalpa Labs. Contract: `spec/API.md`. Server: `00-hq/site/netlify/functions/_pinveil/` (`/pinveil/api/v1`).
Browser SDK: `packages/js` (builds `sdk/pinveil.min.js`).

## Pages (static, no build step)
- `index.html` landing: live sandbox (POST /demo/enrol, then a session in Shuffle, Earphones or Phone Veil), "what a camera sees", modes, who it's for, 3-step integration with code tabs, pricing, comparison, FAQ.
- `docs/` quickstart, concepts, API reference, security model (with what it does NOT protect against), accessibility, AI assistants, changelog.
- `dashboard/` passkey sign-in, projects, keys (secret shown once), allowed websites, webhooks, usage chart, events (noindex).
- `status/` reads GET /health every 30 s with a 30-check history and the incident history (`status/incidents.json`); says "unknown" when it can't reach it.
- `admin/` owner admin for Kalpa admins (token `PINVEIL_ADMIN_TOKEN`): customers, read-only view, plan by hand, sign-in help, pause, errors, feature switches, backup, admin log (noindex, robots-disallowed).
- `phone.html` the Phone Veil phone page (pair_url opens it), `privacy.html`, `404.html`.

## Code
- `src/api.js` every API call (one place); `src/site.js` chrome, theme, tabs, copy buttons, offline notice, dialogs.
- `src/pad.js` the site's own pad, used when the SDK isn't loaded (`PVApi.mount` prefers `window.PinVeil.mount`).
- `src/landing.js`, `src/dash.js`, `src/status.js`, `src/phone-page.js` one per page; `src/render.js` + `vendor/qrcode.js` QR (MIT).
- No `innerHTML`, no `Math.random`, no third-party scripts or fonts. Fonts: Rozha One, Anek Latin, JetBrains Mono (OFL, in `fonts/`).

## Hosting
The pages call `/pinveil/api/v1` on their own origin (CSP `connect-src 'self'`) and passkeys are bound to the host, so the site
must be served from the same host as the API (the company site, under `/pinveil/`). `pair_url` points to `<api host>/pinveil/phone`.
Not deployed: waits for Akhil's "go".

## Tests
- `npm test`: jsdom tests of every page against `test/fake-api.js`, an in-memory stand-in for the API (incl. `live.test.js`:
  live events/deliveries, billing, sandbox timeline, delete account; `admin.test.js`: the admin page).
- `npm run test:flows`: Playwright live flows at 390 px light + dark (sandbox timeline, dashboard on a mocked API, admin, docs,
  status); CI only (`quality.yml` job `pinveil`, and `pinveil.yml`).
- Product spec: `spec/PRODUCT.md`. Every standard, row by row: `design/standards-audit-2026-12-23.md`.
- `npm run test:browser`: Chromium at 390 px, light + dark (needs `playwright`); screenshots in `test-results/`, uploaded by
  `.github/workflows/pinveil.yml` as the `pinveil-screenshots` artifact.
- Local dev: `node dev/server.mjs` (after `cd 00-hq/site && npm ci --ignore-scripts`) runs the real API handler with an
  in-memory store and a fake secret at http://localhost:4000/pinveil/, and the sample kiosk `examples/shop` at
  http://localhost:4100/ (customer `cust_42`, PIN `4821`). Nothing is deployed or sent out.
- `npm run test:e2e`: end-to-end proof on that dev server, desktop 1280x800 and phone 390x844 with video: Shuffle, Earphones,
  Phone Veil (a second context scans the QR), 6 wrong PINs, replayed tap, tampered page, no digits in the kiosk DOM, and the
  dashboard with a virtual passkey. Uploaded as the `pinveil-e2e` artifact (14 days).
- Kalpa checks: `python3 00-hq/tools/eng_check.py`, `python3 00-hq/tools/launch20.py`, `node 00-hq/design/polishcheck.mjs`,
  `python3 00-hq/site/tests/test_seo.py 08-microapps/pinveil https://pinveil.netlify.app/ --private=phone.html,dashboard/index.html,admin/index.html,examples/shop/public/index.html`,
  `python3 00-hq/tools/tap_sync.py`.
