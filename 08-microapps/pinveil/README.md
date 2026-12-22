# PinVeil (b8 micro-app) · v2 web

A server-checked PIN pad for screens people can watch (kiosks, shop counters, gym and door tablets, staff logins, web wallets),
sold worldwide by Kalpa Labs. Contract: `spec/API.md`. Server: `00-hq/site/netlify/functions/_pinveil/` (`/pinveil/api/v1`).
Browser SDK: `packages/js` (builds `sdk/pinveil.min.js`).

## Pages (static, no build step)
- `index.html` landing: live sandbox (POST /demo/enrol, then a session in Shuffle, Earphones or Phone Veil), "what a camera sees", modes, who it's for, 3-step integration with code tabs, pricing, comparison, FAQ.
- `docs/` quickstart, concepts, API reference, security model (with what it does NOT protect against), accessibility, AI assistants, changelog.
- `dashboard/` passkey sign-in, projects, keys (secret shown once), allowed websites, webhooks, usage chart, events (noindex).
- `status/` reads GET /health; says "unknown" when it can't reach it.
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
- `npm test`: jsdom tests of every page against `test/fake-api.js`, an in-memory stand-in for the API.
- `npm run test:browser`: Chromium at 390 px, light + dark (needs `playwright`); screenshots in `test-results/`, uploaded by
  `.github/workflows/pinveil.yml` as the `pinveil-screenshots` artifact.
- Kalpa checks: `python3 00-hq/tools/eng_check.py`, `python3 00-hq/tools/launch20.py`, `node 00-hq/design/polishcheck.mjs`,
  `python3 00-hq/site/tests/test_seo.py 08-microapps/pinveil https://pinveil.netlify.app/ --private=phone.html,dashboard/index.html`,
  `python3 00-hq/tools/tap_sync.py`.
