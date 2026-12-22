# Kalpa Photo Studio (PWA)

Passport and visa photos made on the phone. Idea B in `02-jobcard/research/a152-app-ideas.md`. Status: **on sale** through the Kalpa site checkout (`photo-in` ₹99 by Razorpay, `photo-intl` $4.99 by PayPal, in `00-hq/site/netlify/functions/_apps/catalog.json`): 30 days of clean photos and print sheets on one phone. Free use saves files with a light preview mark.

Photos never leave the device: there is no upload code, and the page's Content-Security-Policy blocks every outside request (no CDN, no fonts from Google, no analytics).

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
| `specs.json` | Photo rules for 8 documents (India passport, India e-Visa, US, UK, Schengen, Canada, Australia, UAE). Each has `verify_url`, `verified`, `verified_on` and `sources` (the pages read). 7 are checked against official pages (6 on 11 Dec 2026, Schengen on 22 Dec 2026); UAE is `verified: false` |
| `core.mjs` | Pure functions: `computeCrop`, `faceToHead`, `outputSize` (300/600 dpi or upload size), `sheetLayout` (4x6 inch / A4), `validate` (pass/warn/fail reasons), `replaceBackground` (beta), `fileProblem` / `imageProblem` (plain messages for a wrong, empty or too-big file) |
| `unlock.mjs` | Paid unlock: reads the server-signed unlock the checkout saved, asks `POST /apps/api/unlock` before counting it as paid, restore by payment ID, preview-mark layout |
| `errors.js` | Sends at most 3 small error reports a visit (no photo, no query string) |
| `index.html`, `app.js`, `styles.css` | One mobile-first page: pick rule, choose photo, drag the head box, check, save JPG and print sheet |
| `tokens.css`, `fonts/`, `icons/icon.svg` | Copies of the Kalpa design system (a test keeps `tokens.css` identical to `00-hq/design/tokens.css`) |

## How the crop works
1. The user drags a box from the top of the hair to the chin (manual is the default). "Find my face" appears only when the browser has the built-in `FaceDetector`; its face box is grown upwards to the crown by `faceToHead` (an estimate, so the user still checks it).
2. Scale = head box pixels / target head height (middle of the rule's range).
3. The crop is centred on the head. If the rule has an eye line (US), the eyes go to the middle of that range; otherwise 40% of the spare height goes above the head.
4. Parts of the frame past the photo edge are filled with the rule's background colour, with a warning (fail if more than 15%).

## Photo rules: what is checked and what is not
- Checked rules show "Checked <date> against the official page" with a link; an unchecked rule shows "Not yet checked" and the checks add a warning. Re-check every 6 months.
- **UAE (not checked):** ICP and GDRFA Dubai pages only say "white background". No government page gives a visa photo size; 43 x 55 mm comes from visa sites, Gulf News (citing ICP) says 40 x 35 mm. Stays unchecked until an official page states it.
- **Schengen (checked 22 Dec 2026):** 35 x 45 mm and face 32-36 mm agree on France-Visas, German and Spanish mission pages. Background differs (France: light grey or light blue, white not accepted; Spain: white or very light grey), so the fill is light grey. France measures the face to the top of the skull without the hair.
- **India e-Visa:** the e-Visa page gives JPEG, 10 KB to 1 MB, square, no pixel limits. The app saves 350 x 350 px, the minimum of the same site's regular-visa rule (350 to 1000 px).
- **India passport:** mission notices say "the face takes up 80-85% of the photograph" without saying height or area; the app reads it as head height (top of hair to chin) over photo height.

## Still for a person to do
1. Test on real phones (Android Chrome, iPhone Safari) with real selfies: EXIF rotation, big 12 MP photos, print a 4x6 sheet at "actual size" and measure with a ruler.
2. Any Telugu or Hindi text on the page needs a native speaker's check before it goes live (none is in the app today).

## Later: real models (to evaluate, not chosen)
Run in the browser with ONNX Runtime Web or Transformers.js so photos still stay on the device. Check each model card's licence (MIT/Apache only) and size before use.
Licence tags below were read from the Hugging Face Hub on 7 Nov 2026; "to confirm" means not checked yet.
- Face and landmarks (crown/chin/eyes instead of a guess): **MediaPipe Face Landmarker** (Apache-2.0, to confirm), **opencv/face_detection_yunet** (no licence tag on the Hub repo; confirm on OpenCV Zoo GitHub).
- Background removal (to replace the beta threshold tool): **Xenova/modnet** (apache-2.0, ONNX, made for Transformers.js, small), **ZhengPeng7/BiRefNet** (mit, but 220M params: heavy for phones), **MediaPipe Selfie Segmenter** (Apache-2.0, to confirm). Skip **briaai/RMBG-1.4**: licence "other" (Bria's own licence, not MIT/Apache).
- Checks a model could add: eyes open, neutral expression, no glare, even lighting, head tilt.
