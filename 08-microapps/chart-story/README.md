# Chart Story (b8)

Two products from one engine:

1. **Chart Story web app** (`web/`, rebuilt 23-24 Dec 2026): a browser app at `/chart-story/` on the company site that turns a
   table of numbers into a short animated chart video (MP4, or WebM where the browser has no MP4 encoder): bar chart races,
   self-drawing lines, rising columns and number cards, with word-by-word subtitles in English, Telugu or Hindi and
   Indian or Western number formats. Free: 720p, first 10 s, small watermark. Pro (one payment, this browser): full length,
   1080p/4K, no watermark, commercial licence, the Claude skill as a bonus. Spec: `SPEC.md`. Research: `research/`.
2. **Chart Story skill for Claude** (`skill/chart-story/`, Python + Pillow), sold on its own and given to Pro buyers.

| Path | What |
|---|---|
| `web/index.html`, `web/cs.css`, `web/404.html` | the app page (white Kalpa v2 look, kui type) |
| `web/js/` | `app.js` state, undo/redo, autosave, preview loop, tabs · `ui-data.js` data in + grid · `ui-panels.js` design, scenes, export · `data.js` `xlsx.js` `validate.js` `fmt.js` reading and checks · `interp.js` `charts.js` `draw.js` `look.js` drawing · `export.js` WebCodecs/MediaRecorder · `live.js` proxy client · `unlock.js` Pro unlock · `store.js` history + IndexedDB |
| `web/vendor/` | Papa Parse 5.5.3, fflate 0.8.2 (unzip only), mp4-muxer 5.2.2, all MIT, licences in `LICENSES.txt` |
| `../../00-hq/site/chart-story/` | the served copy: `node tools/sync_web.mjs` after any change (`--check` in CI) |
| `../../00-hq/site/netlify/functions/cs-data.mjs`, `_chartdata/` | live data proxy: World Bank, Our World in Data, published Google Sheets (allow-listed, cached, rate-limited) |
| `../../00-hq/site/netlify/functions/cs-skill.mjs` | the skill zip for a server-verified Pro unlock |
| `test/*.test.js` | node tests: formats, parsing, XLSX, checks and fixes, race/line maths, drawing every frame, unlock, export plan, DOM flows (happy-dom) |
| `test/test_app_browser.py` | Playwright flows in Chromium at 390 px, light + dark (CI) |
| `tests/test_chart_story.py` | the skill's 20 tests |
| `tools/` | `sync_web.mjs`, `make_og.py` (share image), `package.py` (skill zip) |

Run: `npm ci && npm test` (node 22), `python3 test/test_app_browser.py` (needs Playwright Chromium), and from the repo root
`python3 00-hq/tools/eng_check.py chart-story chart-story-site` and `node 00-hq/design/polishcheck.mjs`.

## Going live (Akhil's go only)
- The app is **held off the live site**: `00-hq/launch/stage_apps.sh` removes `/chart-story/` and its sitemap line unless
  `CHARTSTORY_LIVE=1`. The API functions are bundled either way.
- Pro is **off sale**: `chartstory-pro-in` (₹999) and `chartstory-pro-intl` ($19) in `_apps/catalog.json` have
  `on_sale: false` (prices are a proposal). To sell: set `on_sale: true` and remove `hidden` from `#pay-row` in `web/index.html`, then sync.
- The skill zip for Pro buyers is the same `chart:zip` blob Map Story's download serves.
