# Kalpa Photo Studio (PWA)

Passport and visa photos made on the phone. Idea B in `02-jobcard/research/a152-app-ideas.md`. Status: **on sale** through the Kalpa site checkout (`photo-in` ₹99 by Razorpay, `photo-intl` $4.99 by PayPal, in `00-hq/site/netlify/functions/_apps/catalog.json`): 30 days of clean photos and print sheets on one phone. Free use saves files with a light preview mark.

Photos never leave the device: there is no upload code, and the page's Content-Security-Policy blocks every outside request (no CDN, no fonts from Google, no analytics). The face finder runs on the phone from files this site serves.

**Rebuild 23 Dec 2026** (research and sources: [`02-jobcard/research/photo-studio-research-2026-12-23.md`](../../research/photo-studio-research-2026-12-23.md)):
9 rules (14 from 25 Dec 2026: OCI card, US DV lottery, Ireland, China visa, Singapore added), all read on official pages (Canada visa and Japan visa added, Canada online-renewal pixels fixed, UAE moved to "not offered" with Germany and Saudi Arabia); an on-device face finder (MediaPipe, Apache-2.0) places the box, levels the eyes and checks each rule with a plain fix; a lighting guide before the photo; edit tools only where the official rule does not forbid edits (most passports forbid them); never an auto-reject ("Save anyway").

## Run it
```bash
cd 02-jobcard/apps/photo-studio
npm test                     # node --test test/*.test.mjs (no installs needed)
python3 -m http.server 8080  # then open http://localhost:8080 at 390 px wide
```
The service worker (offline use) only registers on https or localhost. It caches the app shell cache-first: bump `CACHE` in `sw.js` whenever a file changes.

## Files
| File | What it is |
|---|---|
| `specs.json` | Photo rules for 14 documents (India passport, India e-Visa, India OCI card, US passport/visa, US DV lottery, UK, Ireland, Schengen, Canada passport, Canada visa, Australia, Japan visa, China visa (print), Singapore), all checked on official pages, with `glasses`, `smile_ok`, `edits` (none = crop only) and `rules_checked_on` (23 and 25 Dec 2026); `not_offered` lists Germany, UAE, Saudi Arabia, New Zealand, Philippines and Malaysia with the reason |
| `quality.mjs` | Pure per-rule checks from face landmarks, blendshapes and pixel stats (`photoChecks`), each with a fix; head box from landmarks (`headBox`) |
| `adjust.mjs` | The only pixel changes allowed: level rotation, whole-photo gain and white balance, mask to alpha; stats, crown from mask, sharpness |
| `vision.mjs`, `studio.mjs` | Browser only: load MediaPipe from `vendor/mediapipe/` (15.2 MB, first photo only), measure once per photo, rotate photo and mask together, compose the final pixels |
| `guide.mjs`, `camera.mjs` | Live camera guide (25 Dec 2026): oval, one tip at a time from the face landmarks, auto-capture after 4 good frames; camera=(self) on this app only; frames never leave the phone |
| `vendor/mediapipe/` | MediaPipe Tasks Vision 0.10.35 + face and selfie models, unmodified, Apache-2.0, SHA-256 per file in `NOTICE.md` |
| `test/finder_bench.py` | Loads the finder in real Chromium under the page CSP and prints load/run times (CI job `finder` in apps-taps.yml) |
| `core.mjs` | Pure functions: `computeCrop`, `faceToHead`, `outputSize` (300/600 dpi or upload size), `sheetLayout` (4x6 inch / A4), `validate` (pass/warn/fail reasons), `replaceBackground` (beta), `fileProblem` / `imageProblem` (plain messages for a wrong, empty or too-big file) |
| `unlock.mjs` | Paid unlock: reads the server-signed unlock the checkout saved, asks `POST /apps/api/unlock` before counting it as paid, restore by payment ID, preview-mark layout |
| `errors.js` | Sends at most 3 small error reports a visit (no photo, no query string) |
| `index.html`, `app.js`, `styles.css` | One mobile-first page: pick rule, choose photo, drag the head box, check, save JPG and print sheet |
| `tokens.css`, `fonts/`, `icons/icon.svg` | Copies of the Kalpa design system (a test keeps `tokens.css` identical to `00-hq/design/tokens.css`) |

## How the crop works
1. The photo shows at once with a default box; the on-device face finder then places the box from the chin (landmark 152) to the top of the hair (first row of the person mask above the forehead, or an estimate without a mask) and, where edits are allowed, levels the eyes. The user can always drag the box; if no face is found, or the browser cannot run the finder, the box is fitted by hand.
2. Scale = head box pixels / target head height (middle of the rule's range).
3. The crop is centred on the head. If the rule has an eye line (US), the eyes go to the middle of that range; otherwise 40% of the spare height goes above the head.
4. Parts of the frame past the photo edge are filled with the rule's background colour, with a warning (fail if more than 15%).

## Photo rules: what is checked and what is not
- Checked rules show "Checked <date> against the official page" with a link. Only checked rules are listed (23 Dec 2026). Re-check every 6 months.
- **UAE, Saudi Arabia, Germany (not offered, 23 Dec 2026):** UAE and Saudi government pages give only "white background", no size; Germany takes only certified digital photos from a studio or the office. They show under the rule picker with the reason and cannot be chosen.
- **Schengen (checked 22 Dec 2026):** 35 x 45 mm and face 32-36 mm agree on France-Visas, German and Spanish mission pages. Background differs (France: light grey or light blue, white not accepted; Spain: white or very light grey), so the fill is light grey. France measures the face to the top of the skull without the hair.
- **India e-Visa:** the e-Visa page gives JPEG, 10 KB to 1 MB, square, no pixel limits. The app saves 350 x 350 px, the minimum of the same site's regular-visa rule (350 to 1000 px).
- **India passport:** mission notices say "the face takes up 80-85% of the photograph" without saying height or area; the app reads it as head height (top of hair to chin) over photo height.

## Still for a person to do
0. On a real phone, read "Face found in N s" for a few photos (first photo includes the 15 MB download), and check the hair edge with Plain background on a Schengen or Japan rule.
1. Test on real phones (Android Chrome, iPhone Safari) with real selfies: EXIF rotation, big 12 MP photos, print a 4x6 sheet at "actual size" and measure with a ruler.
2. Any Telugu or Hindi text on the page needs a native speaker's check before it goes live (none is in the app today).

## Models
Chosen 23 Dec 2026: MediaPipe Face Landmarker (478 points + 52 blendshapes) and Selfie Segmenter, Apache-2.0, vendored. MODNet (6.6 MB quantised + 11.9 MB onnxruntime-web) is the next step for hair edges; BiRefNet (115-224 MB) is too big for phones; briaai/RMBG-1.4 is not MIT/Apache. Sizes and reasons in the research note.
