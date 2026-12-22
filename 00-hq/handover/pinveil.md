# PinVeil handover (22 Dec 2026)

Shuffling PIN keypad that cameras and AI can't read. Code: `08-microapps/pinveil/` (merged to main in PR 138 and PR 155, squash d5d30ed).
Research: `08-microapps/research/pinveil-2026-12-19.md` (threat, prior art, names, GitHub comparison) and
`08-microapps/research/pinveil-2026-12-22-worldwide-prices.md` (domain check, rival prices, plans).

## What is built
- `<pin-veil>` web component (`src/keypad.js`, `src/core.js`): CSPRNG shuffle after every tap, Earphone Shift (spoken one-time offset), Phone Veil (blank keys on the big screen, labels only on the customer's phone).
- Phone Veil pairing across devices: QR code with room + AES-256-GCM key in the #fragment (`src/relay.js`, `phone.html`, `src/phone.js`); relay is a Netlify function `00-hq/site/netlify/functions/pv-relay.mjs` + `_pinveil/relay.mjs` using Netlify Blobs, 10-minute expiry, rate limited. Server never sees the key, PIN or taps.
- Demo page with pricing: Free $0 / Starter $19 a month ($190 yearly) / Pro $49 a month ($490 yearly); India ₹999 / ₹2,999 by Razorpay; PayPal abroad. "Join early access" is a mailto to the business email; no checkout is wired.
- Tests: `npm test` in the pinveil folder (29), `00-hq/site/tests/pinveil-relay.test.mjs` (5), `.github/workflows/pinveil.yml` (jsdom + Playwright 390 px light/dark, second phone scans the QR). eng_check 28/0/0, launch20 clean, SEO PASS (`test_seo.py 08-microapps/pinveil https://pinveil.netlify.app/ --private=phone.html`), polishcheck 8/8.

## Decided by Akhil
- Name PinVeil, prices above, merge of PR 155 ("Merge all 6", 22 Dec). Sell worldwide, not India only.

## Remaining steps
1. Deploy `/pinveil/` with the next batched site deploy from the kalpa-labs cloud env session (`00-hq/launch/stage_apps.sh` stages it; see `00-hq/HANDOVER-19DEC.md` PinVeil section). Then test live from outside on a phone (both phones pairing), add to smoke-targets.json and the Kingdom Launch checklist.
2. Akhil's step: buy pinveil.com ($12.08 first year at Namecheap, still free 22 Dec). After that, switch canonical/og/sitemap URLs from the placeholder https://pinveil.netlify.app/ to the real domain.
3. Checkout: Razorpay (India) + PayPal (abroad) once PayPal Business keys are in Netlify; until then keep early access by email.
4. Build for Pro: server-drawn keys + server PIN check (idea from taylor224/secure-keypad, Apache-2.0). The page says this is coming; don't claim it is live.
5. Worldwide pass: local-language pages (Japanese, Chinese, Spanish, Arabic where it pays off) and legal pages for EU/UK/US buyers.
6. Never link the code repository from public pages (Akhil, 22 Dec).
