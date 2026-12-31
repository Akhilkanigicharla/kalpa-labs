# Kalpa Photo Studio: rebuild research (23 Dec 2026)

What the rebuild changes and why. Builds on `/mnt/project-files/guides/product-audit-2026-12-23.md` and
`papers-2026-12-23.md` (Photo Studio rows) and on PR 157 (Schengen and UAE checks, 22 Dec). Every photo rule below was
read on the government or mission page itself on the date shown; anything not read there is marked.

## 1. The market in one paragraph (from the audit, not re-checked here)
PhotoAiD made about $10M in 2023. Smartphone ID has 2.4M downloads at 3.77★; its complaints are photos rejected by
agencies and "paid but couldn't download". id-photo.pro sits at 2.9★ over a hidden €39.90 subscription. The US State
Department pilots a free phone-photo checker from Dec 2026, and Germany accepts only certified digital photos since
1 May 2025. So the gap is trust: rules that are right, no edits that get photos rejected, and an honest price.

## 2. Biggest finding: most passport rules forbid edited photos
Read on 23 Dec 2026, each on the official page:

| Rule | What the page says about editing | App behaviour |
|---|---|---|
| Canada passport (canada.ca, modified 25 Nov 2026) | any alteration is rejected, including changing the background, removing shadows, colour, brightness, filters, AI | crop only |
| Canada visitor visa (canada.ca TRV page) | digital photos "must not be altered in any way" | crop only |
| US passport and visa (travel.state.gov, updated 24 Mar 2026) | do not change the photo with software, apps or filters | crop only |
| UK passport (gov.uk) | "unaltered by computer software"; online photos: do not crop, it is done for you | crop only |
| Australia passport (passports.gov.au) | "no retouching of any kind (including removal of background…)" | crop only |
| India passport (EOI Manila ICAO notice) | "unaltered by computer software" | crop only |
| Schengen (France-Visas ISO sheet), Japan visa (mission forms), India e-Visa | no rule on editing found | light edits offered, with a warning |

So a "replace your background" button, which rivals sell, gets passport photos rejected. The app now turns every edit
tool off where the rule forbids it and leans on capture: a lighting guide before the photo and rule-by-rule checks after.
Background, light, colour and straightening stay available only where no rule forbids them.

## 3. Photo rules table (official pages only)
| Id | Size | Head | Background | Upload file | Glasses | Edits | Source (read) |
|---|---|---|---|---|---|---|---|
| in-passport | 35 x 45 mm | 80-85% of height | white | 630 x 810 px JPEG | off | none | hcigaborone.gov.in notice; eoimanila.gov.in guidelines (11 + 23 Dec) |
| in-visa (e-Visa) | square | general size | light or white | 350-1000 px square, 10 KB-1 MB | off | light | indianvisaonline.gov.in/evisa/tvoa.html + /visa/VSS_IMAGE.pdf (22 Dec) |
| us-passport-visa | 51 x 51 mm | 25-35 mm | white / off-white | 600 x 600 px, ≤ 240 KB | off | none | travel.state.gov passports/how-apply/photos + us-visas …/photos/digital-image-requirements (23 Dec) |
| uk-passport | 35 x 45 mm | 29-34 mm | cream / light grey | ≥ 600 x 750 px, 50 KB-10 MB | off | none | gov.uk/photos-for-passports (23 Dec) |
| schengen-visa | 35 x 45 mm | 32-36 mm | light grey (France: no white) | none stored | clear-ok | light | france-visas.gouv.fr ISO sheet + German, Spanish, Czech mission pages (22-23 Dec) |
| ca-passport (online renewal) | 3:2 portrait | 45-50% of height | white / light | 1200 x 1800 to 3000 x 4500 px, 200 KB-5 MB | clear-ok | none | canada.ca …/canadian-passports/photos.html (23 Dec). **Fixed:** the 11 Dec entry said 600 x 900 px minimum |
| ca-visa (new) | 35 x 45 mm | 31-36 mm | white / light | none on the page | clear-ok | none | canada.ca …/temporary-resident-visa-application-photograph-specifications.html (23 Dec; page dated 26 Apr 2011) |
| au-passport | 35-40 x 45-50 mm | 32-36 mm | white / light grey | none | off | none | passports.gov.au/getting-passport-how-it-works/photo-guidelines (23 Dec) |
| jp-visa (new) | 35 x 45 mm | 34 ± 2 mm | plain, light | none | unstated | light | Japanese missions: ng.emb-japan.go.jp/files/100315650.pdf, vancouver.ca.emb-japan.go.jp/files/100853522.pdf, ie.emb-japan.go.jp/files/100582005.pdf (23 Dec). Consulate in Mumbai says 45 x 45 mm white: kept in the notes |

**Not offered** (shown in the app with the reason, never as a choice):
- Germany passport and ID: only digital photos sent by a certified studio, or taken at the office (wiesbaden.de, read 23 Dec).
- UAE visa: ICP and GDRFA pages say only "white background"; no size on a government page (PR 157 check, 22 Dec). Removed from the list.
- Saudi Arabia visa: embassies.mofa.gov.sa says only "a recent photograph … with white background" (23 Dec); the 200 x 200 px figure appears only on photo-tool sites.

Re-check every 6 months. Each entry in `specs.json` has `verify_url`, `verified_on`, `rules_checked_on` and `sources`.

## 4. Per-rule checks (BioGaze-style)
BioGaze (Elatfi et al., IEEE FG 2025, from the papers note) found that one check per requirement beats a single score.
The app shows one line per rule, worst first, each with a plain fix, and **never blocks**: the button becomes
"Save anyway". Rules and what measures them (`quality.mjs`, unit-tested):

| Rule | Measure | Level |
|---|---|---|
| one face | MediaPipe face count | 0 = warn (fit by hand), 2+ = fail |
| facing the camera | nose offset from eye midpoint ÷ eye distance: > 0.08 warn, > 0.16 fail | heuristic |
| head level | eye-line angle: > 3° warn, > 8° fail (offers Straighten only where edits are allowed) | heuristic |
| eyes open | blendshape eyeBlink (worse eye): > 0.35 warn, > 0.55 fail | heuristic |
| neutral / mouth closed | mouthSmile > 0.5 warn unless the rule allows a smile; jawOpen > 0.25 warn | heuristic |
| even light | left vs right half of the face: ratio > 1.3 warn | skin-tone neutral (ratio) |
| glare / deep shadow | share of face pixels above 245 (> 6%) or below 16 (> 12%) | skin-tone neutral (clipping, not mean) |
| plain, light background | spread (std > 14) and brightness (mean < 165) of background pixels (person mask, or the top strip) | warn |
| sharp | variance of the Laplacian < 12 | warn only |
| glasses | rule text per country (off / clear with no glare / not stated) | note |
| editing | rule text per country | note |

All thresholds are starting points from the measures' definitions, **not yet tuned on real phone photos**; they are
why nothing is a hard reject. Tuning plan in section 7.

## 5. Face finder and background: what was chosen, with sizes
| Option | Files a phone downloads | Licence | Verdict |
|---|---|---|---|
| **MediaPipe Tasks Vision 0.10.35** (Face Landmarker with blendshapes + Selfie Segmenter) | wasm 11,153,617 B + face model 3,758,596 B + mask model 249,537 B + JS 137 KB = **15.2 MB once**, then cached | Apache-2.0 (npm package; model repos litert-community/MediaPipe-FaceLandmarker and …-ImageSegmenter-Selfie-Square, linked from Google's guide) | **chosen**: one runtime gives landmarks, eye/expression scores and the person mask |
| MODNet (Xenova/modnet, quantised ONNX) + onnxruntime-web 1.23.2 | model 6,632,188 B + ORT wasm 11,905,541 B = 18.5 MB, and a face model still needed on top | Apache-2.0 / MIT | not now: bigger in total for matting alone; better hair edges, so the first upgrade if the mask edges disappoint |
| BiRefNet lite ONNX | 224,005,088 B (fp32) / 114,538,221 B (fp16) | MIT | not reasonable on a phone |
| Browser `FaceDetector` (old code) | 0 | n/a | only behind a Chrome flag: the old "Find my face" button almost never showed |

Speed: MediaPipe's web build needs a WebGL context even on the CPU delegate, so it cannot be timed in Node on this build
machine (tried 23 Dec: fails at `gl_context_webgl.cc` "Couldn't create webGL context"). The new `finder` job in
`.github/workflows/apps-taps.yml` loads it in CI Chromium under the page's own CSP and writes load and run times to the
job summary (desktop CPU, software WebGL). First run on this branch (23 Dec 2026, run 51365125642, 1536 x 2048 test
picture with no face, analysed at 1024 px): runtime + both models ready in 277 ms from a local server, no CSP problems;
first analysis 112 ms (face) + 53 ms (mask), then 10-13 ms + 15-18 ms. A phone CPU is several times slower and the first
use also downloads 15.2 MB, so phone timings must be measured on real phones (README "Still for a person to
do"); the app shows "Face found in N s" on every photo so a tester can read it.

The mask is drawn at the finder's 1024 px analysis size and scaled up with a smooth edge (`maskToAlpha`); the background
becomes one flat fill of the rule's colour. Caldeira et al. 2026 (arXiv 2604.20585) show segmentation-based background
removal changes face-recognition and morph-detection results: one more reason to keep it off for passports.

## 6. Anti-morphing: what the app will never do
Venkatesh et al. (morphing survey, arXiv 2011.02045, from the papers note) show applicant-supplied photos enable
morphing attacks. The app changes only: crop, rotation to level the eyes, one gain and one white-balance triple for the
whole photo, and the background behind the mask. No smoothing, slimming, eye or skin edits, no warps. A unit test checks
rotation keeps distances, and a wiring test fails the build if any blur, filter or warp appears in the code. The page
says so in plain words.

## 7. Fairness test plan
Why (from the papers note): Dooley et al. (NeurIPS 2022) and Mittal et al. (2023) report weaker face detection for darker skin, older people
and dim light; Gonçalves et al. (DFIC, cited in the papers note as arXiv 2602.10985; the id did not resolve on the
Hugging Face paper index on 23 Dec, so re-check it) report checkers doing worse on African-origin and 66+ faces.

Built in now:
- No check uses the face's mean brightness; light checks use left/right ratios and clipping, so a dark skin tone is not
  "too dark". Auto light is set from the brightest 1% and the wall, never from the face.
- Synthetic test (`test/quality.test.mjs`): all 10 Monk Skin Tone colours on a white wall. Even light passes every tone;
  side light is flagged for every tone; no tone is called "shadow"; auto light is identical for all 10.

Before launch (not done; needs a person with a laptop, no big downloads here):
1. Take DFIC's balanced split (or another public set with skin tone, age and sex labels and a licence that allows testing).
2. Run the finder and checks in Chromium on each photo with `test/finder_bench.py`-style automation; record found / not
   found and every check's level per group.
3. Pass gate: face-found rate and false-warning rate within 5 points between every skin-tone group and every age group;
   otherwise lower or drop that threshold.
4. Repeat with BSI OFIQ 1.0 (ISO/IEC 29794-5 reference tool) as a second opinion on the same photos.

## 8. Price wording (proposal for Sir; the price is not changed in this PR)
Rivals are disliked for hidden subscriptions. Today the app sells "₹99 for 30 days" (and $4.99), which can read like a
subscription even though it is one payment. Proposal: sell it as a **one-time price per photo set** ("₹99 once: clean
photos and print sheets for every rule in the app, no subscription, nothing renews"), keeping the 30-day unlock window
only as a fair-use limit in the terms. Needs Sir's yes and a copy change in `catalog.json` and the pay page.

## 9. Left for later
- Real-phone test (Android Chrome, iPhone Safari): finder time, mask edges on hair, "Take a photo" opening the rear camera.
- Tune thresholds on real photos (section 7).
- UK online: the rule says do not crop; the app's upload file is cropped. Decide whether to offer "uncropped original" for UK.
- MODNet for hair edges if the selfie mask is not good enough where edits are allowed.
