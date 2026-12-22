# Kalpa Thali: Indian food calorie tracker (b2, A449)

**Private prototype, not live** (rule 9). The pick from A152 round 2 and the market study
(https://claude.ai/artifact/EZhDZdn6NMxvVpRd1MLvtJ, option D: one app, two prices). Akhil said "Do it" on 8 Dec 2026.

## What it does
- **140 Indian dishes** in English, Telugu, Hindi and Tamil (Tamil added 12 Dec 2026, Akhil's pick) with katori / roti / piece / plate / glass portions (`src/foods.js`).
- **Say or type a meal** the way people talk: "rendu idli, oka katori sambar", "2 roti aur ek katori dal", "రెండు ఇడ్లీ ఒక కప్పు టీ". Offline, ₹0 per log (`src/parse.js`). Voice uses the phone's own speech typing.
- **Oil level** per dish: less oil / home style / restaurant.
- **Daily target**: Mifflin-St Jeor, Asian BMI bands, protein per kg, safety floors (no loss target for under-18s or pregnancy) (`src/nutrition.js`).
- **GLP-1 mode** (semaglutide / tirzepatide users): higher protein target and a dose + side-effect diary.
- **Honest paywall**: prices shown before any trial. India ₹149/month or ₹799/year; abroad $5.99/month or $34.99/year; 7-day trial; free tier keeps search, voice logging, target and 7 days of history (`src/pricing.js`).
- **Privacy**: diary only on the phone; backup file, restore and delete-all in Settings.

## Optional AI helper: `POST /api/parse`
`netlify/functions/parse.mjs`. Body `{ text? | image? (data:image/jpeg;base64,…), lang }` → `{ items: [{name, grams, kcal, protein, carbs, fat}] }`.
Used only when the offline parser can't read a dish, or for a plate photo (Pro). Failover across 3 free OpenRouter models,
rate limit, size caps, origin check, timeouts, no storage. Env set by Akhil in Netlify: `OPENROUTER_API_KEY`, `ALLOWED_ORIGINS`, optional `AI_MODELS`.

## n8n (import files, all inactive)
`n8n/build_workflows.py` writes them. Import in n8n cloud: Workflows → Import from file.
- `thali-whatsapp-meal-logger.json`: WhatsApp a meal → calories reply + one-tap link into the app (`#say=`). Needs Akhil's Meta WhatsApp number. Go needed.
- `thali-food-data-qa.json`: checks every dish 3 ways (our table, 2 free models, USDA FoodData Central) and commits a report (A560).
- `thali-health-check.json`: every 6 h, page + AI check, Telegram alert on failure (A334, after go).

## Run and test
```
cd 02-jobcard/apps/thali && npm test && python3 -m http.server 8080     # open at 390 px
python3 02-jobcard/apps/thali/test/tap_sweep.py --shots /tmp/shots     # CHROME=/usr/bin/google-chrome if Playwright's browser is missing
python3 00-hq/tools/eng_check.py thali --md
```

## Store app (`mobile/`, A562)
Expo SDK 54 (React Native 0.81) for Android and iPhone. It imports the web app's `src/` directly, so foods, the meal
reader, targets, prices and the four languages are the same code in both apps. Diary on the phone (AsyncStorage).
No microphone or camera permission: people speak through their keyboard's mic; the AI and photo helpers come with A561.
```
cd 02-jobcard/apps/thali/mobile && npm ci --ignore-scripts && npm test          # Jest, 8 tests
npx expo export --platform web --output-dir dist && python3 test/tap_sweep.py  # 390 px, light + dark
npx expo start                                                                  # open in Expo Go on a phone
```
`package.json` overrides pin patched tar, image-size and postcss inside the Expo CLI and Metro (the repo's dependency
audit fails on any high advisory). Jest, the web build and the tap sweep pass with them. The moderate advisories left are
build tools that run on the build machine, not in the app. Drop the overrides when moving to the next Expo SDK.
plist is pinned to 5.2.2 (GHSA-rwwr-mcmf-whxp, 22 Dec 2026). It is used only by the iOS prebuild step (xcode → simple-plist).
plist 5 is an ES module, so that step needs Node 20.19+ or 22.12+ (`require` of ES modules); a parse/stringify round trip was checked on Node 22.

## Before "go"
1. **A560 food values**: run the QA workflow; a person checks flagged rows against IFCT 2017 / INDB (INDB has no licence file: ask the authors before copying values).
2. **Native speaker check** of Telugu, Hindi and Tamil names and screens (like C94).
3. **Payments (A561)**: Razorpay (India) / Stripe or Play Billing (abroad) on Akhil's accounts; until then "Start free trial" is local only.
4. **A334 after go**: axe pass, uptime + health check, pen-test scan.
Values are estimates (`src: 'est'`); the app says so on every day view.
