# UX check: Kalpa Photo Studio (02-jobcard/apps/photo-studio) · 21 Nov 2026 (A328)

Against `00-hq/design/UX-PATTERNS.md`. ✅ done · ➖ not relevant (why) · ❌ missing (roadmap id).
Rebuild 23 Dec 2026 (rows 2, 5, 9, 14, 20 updated): `npm test` 67 pass; the 390 px tap sweep and the face-finder check run in CI (apps-taps.yml) because this build machine has no browser; results are in the PR. Proof run 21 Nov: `npm test` (15 pass), tap sweep `00-hq/site/tests/test_tap_sweep.py` at 390 px light + dark on the app and on `404.html` → PASS, `python3 00-hq/tools/eng_check.py photo-studio` 0 FAIL. Private prototype, not live (rule 9).

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ➖ No server: crop, background and checks run on the phone at once. |
| 2 | Skeleton loaders | ✅ (23 Dec 2026) The photo shows at once; while the on-device face finder loads (about 15 MB the first time) a pulsing "Finding your face on this phone…" status sits above it and the box can already be moved by hand. |
| 3 | Command palette | ➖ One-page, five-step flow on a phone. |
| 4 | Persistent navigation | ➖ Single page with numbered steps top to bottom; no sections to jump between. |
| 5 | Loading and empty states | ✅ Before a photo is chosen the editor stays hidden and a 5-step lighting guide with Take a photo / Choose from gallery is shown; spec info updates in an `aria-live` area; "No face found. Fit the box by hand" when the finder sees no face. |
| 6 | Autosave | ➖ Photos are never stored (privacy promise in README); the saved JPG is the output. |
| 7 | Debouncing | ➖ No typed input that triggers work. |
| 8 | Throttling | ✅ Drag, resize and background slider redraw once per frame (`requestAnimationFrame` in `scheduleRefresh`). |
| 9 | Smart form validation | ✅ `fileProblem` / `imageProblem` in `core.mjs` (unit-tested 22 Dec 2026): no file, a non-photo file, an empty file, over 40 MB or over 100 megapixels each get a plain message; photos that won't decode get "Try a JPG or PNG"; output size rule (KB) auto-tuned. 23 Dec 2026: each photo rule is its own line (one face, facing, level, eyes open, neutral, even light, glare, shadows, plain background, sharpness, glasses, editing) with a plain fix; checks advise and never block ("Save anyway"). |
| 10 | Bulk actions | ➖ One photo at a time; print sheet repeats it. |
| 11 | Reusable data table | ➖ No data tables. |
| 12 | Advanced filtering | ➖ One dropdown of document specs (country/use). |
| 13 | Keyboard shortcuts | ➖ Phone-first; Smaller/Bigger buttons work by keyboard. |
| 14 | Tier-based UI indicators | ✅ "Free preview… mark" vs "Remove the mark: ₹99 for 30 days", paid / ended / could-not-check states (`app.js` showPay), "Payment complete" banner (audit 17 Dec 2026). |
| 15 | Onboarding data capture | ➖ No account, nothing to capture. |
| 16 | Referral pages | ➖ Not live. |
| 17 | Custom 404 | ✅ `404.html` added 21 Nov (A328). |
| 18 | Mobile-optimised layout | ✅ Tap sweep PASS at 390 px, light + dark (21 Nov). |
| 19 | Destructive action protection | ➖ Nothing to delete; choosing a new photo only replaces the one in memory. |
| 20 | Graceful error recovery | ✅ Face finder failure (old browser, no WebGL, low memory) falls back to the hand-fitted box with a plain line (23 Dec 2026). File errors shown in place; offline shell (`sw.js`) now falls back to `index.html` when the network fails (fixed 21 Nov, A328). Every save ends with "Saved <file>. Find it in your Downloads or Files." or a plain failure line when the phone cannot make the JPG (22 Dec 2026). |
