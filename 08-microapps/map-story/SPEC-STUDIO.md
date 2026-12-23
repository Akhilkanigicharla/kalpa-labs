# Map Story Studio: product spec (rebuild, 23 Dec 2026)

Research: `research/map-story-research-2026-12-23.md`. Code: `web/` (source, tests, build) → built into
`00-hq/site/map-story/` (served at `/map-story/`). Live data proxy: `00-hq/site/netlify/functions/ms-data.mjs`.
Nothing here is live; prices are a proposal for Akhil (catalog items `on_sale: false`).

## What a buyer gets (one paragraph)
A map-video maker that runs in the browser on a phone or laptop, with no install and no account. Pick a ready story or type
one line per scene ("India: In 1930 the British taxed salt."), then edit each scene: where the camera flies, which countries
or Indian states light up, pins, routes with a plane/train/car/boat, a caption card, a rolling number, a year stamp and a
word-by-word subtitle in English, Telugu or Hindi. The preview plays live as you type. Numbers and country colours can come
live from the World Bank, with the source written into the video. Export an MP4 made on your own device in 9:16, 1:1 or
16:9. Free: 720p with a small "Made with Kalpa Map Story" mark. Pro: 1080p and 4K, no mark, both looks, commercial use,
plus the Map Story Claude skill as a bonus download.

## Screens and states
| Screen | Contents | States |
|---|---|---|
| Studio (`/map-story/`) | top bar (brand, My stories, Export), preview canvas with play/pause, scrubber, time, loop; scene timeline; scene editor; story settings (title, aspect, look, language, number style, credit) | skeleton while map data and fonts load; error with Retry if data fails; "Saved" / "Saving…" / "Not saved" chip |
| Start sheet (first visit, or "New story") | 3 templates (Salt March, Telangana in Telugu, Suez 16:9), "Type your story" box, "Blank" | empty state explains the one next step |
| My stories | list (title, updated, scenes, aspect); open, duplicate, delete (undo toast) | empty, loading, storage blocked (private mode) |
| Scene editor | camera (focus + fly from previous), duration, highlights, pins, route, card, number (typed or live), stamp, subtitle, country colouring (live) | inline validation on blur with suggestions ("Did you mean Telangana?"), subtitle speed warning, live data loading/error/fallback |
| Export dialog | quality (720p free; 1080p / 4K Pro with lock), format line (MP4, or WebM on browsers without WebCodecs), progress bar + %, time left, Cancel | encoder unsupported → fallback; cancelled; failed (Retry, lower quality); done (Download, Share, size) |
| Pro sheet | what Pro adds, proposed prices, buy buttons (to `/apps/pay/<item>/`), "Paid already? Restore" | off-sale line from the catalog until Akhil's go |
| Below the studio | demos, the other offers (skill, made-for-you video, Chart Story), FAQ, legal links | static, indexable |

## Real-time parts
1. Live preview: every edit re-renders the current frame within one animation frame; playback with requestAnimationFrame.
2. Autosave: IndexedDB (local only, nothing uploaded), debounced 400 ms, survives reloads; undo/redo 100 steps.
3. Live data: `GET /map-story/api/data?ind=<allowlisted>&iso=<ISO3|all>` → World Bank WDI latest non-empty value(s);
   server cache 6 h + CDN cache 24 h; 8 s timeout; 60 requests/minute per visitor; the fetched snapshot is stored in the
   story so exports are repeatable offline; credit line "Data: World Bank WDI (CC BY 4.0), <year>".
4. Export progress: frame-by-frame with %, time left and Cancel.
5. Licence: Pro unlock signed by the server (existing `/apps/api/unlock`, HMAC with APP_UNLOCK_SECRET), checked on load
   and cached for 7 days for offline use.

## Tiers (proposal, needs Akhil's yes; competitor data in the research note §1)
| Tier | Price | What |
|---|---|---|
| Free | 0 | all editing, all scenes, live data, 720p MP4 with mark, atlas look |
| Pro pass, 30 days | ₹249 / $5 | 1080p + 4K, no mark, night look, commercial use |
| Pro lifetime | ₹999 / $19 | same, no end date, + Map Story Claude skill download |
Why: Mult.dev sells 5 videos for $7.99 and 25 for $19.99 one-time; TravelBoast $5.99/month. A one-time $19 sits at Mult.dev's
middle pack with no per-video limit; ₹999 keeps the existing ₹299 skill and ₹499 made-for-you video as the cheaper entry.

## Delivery, licence check, refunds
Unlock arrives in the same browser after paying (Razorpay India, PayPal abroad, existing app checkout); restore with the
payment ID on any device (`/apps/pay/<item>/` "Paid already?"). Refunds end the unlock (existing pay-core refund check).
Honest limit: the renderer runs on the buyer's device, so the watermark is a client-side gate backed by a server-signed
unlock; a technical user could remove it. Accepted: the value sold is the editor, 4K encoding, the licence and the skill.

## Errors and limits
Story caps: 40 scenes, 0.8-20 s each, 180 s total, 12 pins, 6 routes, 20 highlights per scene, 220-character subtitle,
80-character card, 120-character credit, 60-character title; imported JSON ≤ 256 KB. Unknown places are refused with
suggestions; nothing hostile reaches `innerHTML` (all text through `textContent`).

## Admin needs
Sales and refunds already show in the shared app checkout (Netlify log lines + `_apps/sales.mjs` store). Live data proxy logs
one JSON line per upstream fetch (indicator, status, ms), never visitor data.
