# PinVeil rebuild research · 23-24 Dec 2026

Third research pass. The 19 Dec note (`pinveil-2026-12-19.md`) covers the camera threat, the hiding methods, existing
products, open-source bases and names; the 22 Dec note covers worldwide prices and domains. This pass adds the papers and
standards Akhil asked for, re-checks who buys, and turns each finding into a build decision or a test.
Every source below was opened at least to its abstract or the relevant section on 23-24 Dec 2026 (Firecrawl search and scrape).
"Preprint" marks arXiv versions; the peer-reviewed venue is named where one exists.

## 1. Papers (peer-reviewed unless marked)

| # | Source | What it found | What we change |
|---|---|---|---|
| P1 | Eiband, Khamis, von Zezschwitz, Hussmann, Alt. *Understanding Shoulder Surfing in the Wild: Stories from Users and Observers.* CHI 2017. https://www.medien.ifi.lmu.de/pubdb/publications/pub/eiband2017chi/eiband2017chi.pdf | Survey, 174 participants: shoulder surfing is mostly **opportunistic and non-malicious**, often by strangers in public, mostly on phones; login data was among what was seen; serious consequences were rare but both sides felt uneasy. | The landing page leads with **casual onlookers and cameras at shared screens** (counters, kiosks, door tablets), not "hackers". The pad must not slow honest users: default mode stays Shuffle; Earphones and Phone Veil are opt-in per session. |
| P2 | Markert, Bailey, Golla, Dürmuth, Aviv. *This PIN Can Be Easily Guessed: Analyzing the Security of Smartphone Unlock PINs.* IEEE S&P 2020, doi 10.1109/SP40000.2020.00100 (also arXiv 2003.04868). | n = 1,220. Against a throttled attacker (10/30/100 guesses) 6-digit PINs add little or nothing over 4-digit. Small blocklists (iOS: 274 four-digit PINs) give **little or no benefit**; about **10% of the PIN space** is the best balance of security and frustration. | Kept and tested: the server blocklist refuses about 8% of 4-digit PINs (repeats, sequences, dates, years; API 2.1, `pin.mjs`, test `pinveil-v2-api`). No forced 6 digits. Lockout after 10 wrong tries stays (well inside the throttled-attacker model). |
| P3 | Bianchi, Oakley, Kostakos, Kwon. *The Phone Lock: Audio and Haptic Shoulder-Surfing Resistant PIN Entry Methods for Mobile Devices.* TEI 2011, doi 10.1145/1935701.1935740. Follow-ups: *Spinlock* (INTERACT 2011, Springer 10.1007/978-3-642-22950-3_9) and *Counting clicks and beeps* (Interacting with Computers 2012). | PIN entry driven by non-visual cues (audio, vibration) on a touch screen resists observation; the authors report lower task times and error rates than earlier non-visual systems. Counting-based variants are slower. | Basis for **Earphones mode**: one spoken number per tap (not a count of beeps), so time per digit stays low. Haptic tick on each accepted tap (`navigator.vibrate(12)`, ignored where unsupported). The vibration is feedback only, never the secret: VibraPass (De Luca 2009) leaked through audible vibration. |
| P4 | De Luca, von Zezschwitz, Nguyen, Maurer, Rubegni, Scipioni, Langheinrich. *Back-of-device authentication on smartphones.* CHI 2013. Also De Luca et al., *VibraPass*, CHI 2009 (see 19 Dec note). | Moving the input out of the observer's line of sight (the back of the device) resists shoulder surfing, at a speed cost. | Same principle as **Phone Veil**: the labels live on the user's own phone, the shared screen shows blank keys. We show the cost honestly (the sandbox timeline shows each step, the docs say Phone Veil takes longer). |
| P5 | Aviv, Davin, Wolf, Kuber. *Towards Baselines for Shoulder Surfing on Mobile Authentication.* ACSAC 2017 (arXiv 1709.04959, preprint copy). | Video-based baselines: PINs were easier to shoulder-surf than patterns in their setup; attack success grows with repeated views. | Each tap gets a new server-drawn layout, so repeated views of one entry don't add up. Test: `pinveil-v2-api` "shuffle: a fresh layout every step". |
| P6 | Cardaioli et al. *Hand Me Your PIN!* (arXiv 2110.08113, preprint; ESORICS 2022) | A model guessed 41% of 4-digit ATM PINs in 3 tries from video even with the hand covered, **because the layout is fixed and known**. | Already the core of PinVeil (per-tap layout). Cited on the landing page's "What a camera sees" panel. |
| P7 | Papadopoulos et al. *IllusionPIN* (arXiv 1708.06508, preprint; IEEE TIFS 2018) | Hybrid-image keypad: 0 of 84 simulated shoulder-surfing attacks succeeded at distance. | Listed in the comparison table as research, not a product. Not copied (needs per-device viewing distance calibration). |
| P8 | Mehrnezhad, Toreini, Shahandashti, Hao. *TouchSignatures* (arXiv 1602.04115; IJIS 2018) | Web JavaScript can infer touch actions and PINs from motion sensors without permission. | The Phone Veil phone page reads **no** motion or orientation sensors, and the CSP blocks third-party scripts on every page (static review ST15/ST16). Documented in `docs/security.html` under "what it does not protect against" (a hostile app on the user's own phone). |
| P9 | Shumailov, Simon, Yan, Anderson. *Hearing your touch* (arXiv 1903.11137, preprint) | Tap sounds picked up by the device's microphones reveal on-screen keyboard input. | The pad never asks for microphone access; the security page names acoustic attacks on the kiosk itself as out of scope. |
| P10 | Farzand, Macdonald, Marky, Khamis. *"What you think is private is no longer"* (arXiv 2411.18265, preprint; CHI 2025) | UK survey: shoulder surfing on phones has real after-effects for victims (embarrassment, changed behaviour). | Copy on the landing page speaks to the person typing ("nobody behind you can learn it") as well as to the business. |

## 2. Standards

| Standard | Rule that bites PinVeil | What we change |
|---|---|---|
| **WCAG 2.2 SC 3.3.8 Accessible Authentication (Minimum), AA** (https://www.w3.org/WAI/WCAG22/Understanding/accessible-authentication-minimum.html) | A cognitive function test (remembering, transcribing, **calculating**, solving a puzzle) may not be the only way to authenticate, unless an alternative or a mechanism to help exists. Recalling a PIN is such a test; Earphones mode adds a **calculation** (digit + spoken number). | The SDK shows a **"Use another way"** button whenever the business passes `onAlternative` (or the `alternative` attribute on `<pin-veil-pad>`; SDK 0.2, `packages/js/src/pad.js`); Earphones is never the only mode a business can force; docs/accessibility.html says to offer staff help or a passkey. Playwright flow checks the button is reachable by keyboard. |
| WCAG 2.2 SC 2.5.8 Target Size (Minimum) and 2.3.3 / prefers-reduced-motion | Targets at least 24 px (we use 44 px, Kalpa rule); motion can be turned off. | Tap sweep in the Playwright flows fails on any visible control under 44 px; `prefers-reduced-motion` turns off the ripple, the key pulse and the row highlight (CSS + test). |
| **NIST SP 800-63B-4** (final, https://pages.nist.gov/800-63-4/sp800-63b.html, section 3.2.2) | Verifiers must limit consecutive failed attempts to **100 or fewer**; lower limits are allowed. | PinVeil locks at 10 wrong tries with waits after 5 (30 s, 5 min, 1 h) — well inside. The lock and wait are shown live on the pad and in the dashboard's Events. |
| **OWASP ASVS 5.0.0** (https://asvs.owasp.org/; V6 Authentication on GitHub) | V6.5.4/6.5.5: one-time codes ≥ 20 bits, defined lifetime (≤ 10 min out of band); 6.5.1 usable once; CSPRNG. V6.2.4 check against common secrets. | Phone Veil pairing code: 256-bit key in the QR fragment, one use, 60 s; match code compared by the user. Session tokens live 3 min. All randomness from `crypto.getRandomValues`/`randomBytes` (static review checks for `Math.random`). Common-PIN blocklist (P2). Dashboard sign-in is passkey-only (no password to leak). |
| PCI PTS / MPoC | A web page can't be certified for card PINs. | The FAQ and docs keep saying: not for bank-card PINs. |

## 3. Competitors and who actually buys (re-checked 23-24 Dec 2026)

| Product | Kind | Public price | Who buys | Top complaint / gap |
|---|---|---|---|---|
| Hirsch (HID) ScramblePad | Door keypad, digits scramble on START | $294.74 new on eBay; $1,170 at proxcards.com for a ScramblePad reader (Dec 2026 listings) | Government, data centres, labs (high-security doors) | Expensive hardware; narrow viewing angle hard for sight-impaired people (Hackaday teardown 2022) |
| Lockly PIN Genie | Smart lock | from $199.99 (Engadget 2018) | Homes, rentals | Hardware only |
| Zimperium Secure PIN, Adyen MPoC, INCA nProtect | Mobile SDKs for card PIN on phones | Sales only | Payment providers, banks | Native apps only, card-PIN focused |
| MIRACL Trust | PIN-pad login service | Free 10k logins/month, Business €100/month (miracl.com/pricing, 19 Dec note) | Web apps | Not shoulder-surfing focused |
| FACEIO | Face login widget | $0 / $20 / $39 / $99 / $200 a month (19 Dec note) | Web apps | Camera required |

**Willingness to pay, honestly:** people pay for scrambled entry **inside hardware** (ScramblePad readers sell for hundreds to
over a thousand dollars) and **inside payment SDKs** (sales-only enterprise deals). We found **no public revenue or sales
count for a stand-alone web shuffled-keypad service**, and free open-source versions exist (19 Dec note, section 6). Demand
for PinVeil as a web API is therefore **unproven**: the build goes ahead as asked, but the first sales test should be
direct offers to businesses with shared screens (gyms, co-working door tablets, shop staff logins), with the free plan as the
hook. Price: no data says the approved $19 / $49 (₹999 / ₹2,999) is wrong; MIRACL's €100 Business tier and FACEIO's $20-$99
band bracket it. **No price change proposed.**

## 4. Open-source bases (unchanged from 19 and 22 Dec)
No well-used open-source shuffled web keypad exists (top GitHub result in that search had 6 stars). The pad stays our own
code; QR drawing uses the MIT `qrcode` generator already vendored (`vendor/qrcode.js`); SDK wrappers follow
hodgef/simple-keyboard's (MIT) theming hooks. Real-time transport: **ETag polling** rather than SSE or WebSockets, because
Netlify Functions end each request and can't hold a stream open on the free tier; a quiet poll costs a body-less 304.

## 5. What we change (each one a build decision or a test)
1. Dashboard Events and Webhook deliveries update live (ETag polls every 5 s while visible, 304 when quiet, pause button,
   polite announcement of new rows). Test: `test/live.test.js`.
2. Usage card refreshes live every 30 s while Overview is open. Test: `test/live.test.js`.
3. "Send test event" and "Send again" on deliveries, with the server's 20-a-minute limit shown as "try again in N seconds".
4. Landing sandbox shows a **live session timeline** (created, pairing waiting / phone scanned / codes match, each tap
   accepted, checking, verdict) and a live Phone Veil pairing badge. Test: `test/live.test.js` + Playwright flow.
5. Status page polls /health every 30 s and shows the incident history from `status/incidents.json` as plain text.
6. Paid plans go through the existing Kalpa app checkout (Razorpay in India, PayPal abroad) and are applied on the server by
   redeeming the signed unlock (`POST /dash/billing/redeem`); one payment can upgrade only one account. Tests:
   `pinveil-v2-billing.test.mjs`, `test/live.test.js`.
7. WCAG 3.3.8: "Use another way" stays available in every mode; Earphones is opt-in (P3, section 2).
8. Common-PIN blocklist at about 8% of the 4-digit space (P2).
9. Lockout at 10 wrong tries (NIST ≤ 100).
10. No motion-sensor or microphone use anywhere (P8, P9); CSP blocks third-party scripts.
11. Copy speaks to casual onlookers at shared screens (P1, P10).
12. Playwright flows at 390 px light + dark for landing, sandbox, docs, dashboard (mocked API), status, with a 44 px tap
    sweep and reduced-motion check, wired into `.github/workflows/quality.yml`.
