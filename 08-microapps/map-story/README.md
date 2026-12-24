# Map Story: animated map videos (b8 micro-app)

**Since 24 Dec 2026 the main product is Map Story Studio**, a browser app at `/map-story/` (spec: `SPEC-STUDIO.md`,
research: `research/map-story-research-2026-12-23.md`, source: `web/`, built into `00-hq/site/map-story/`). The Claude
skill below stays as the bonus for lifetime Pro buyers and as its own ₹299 product.

| Studio path | What |
|---|---|
| `web/src/` | studio source (geo, story model, renderer, state, export, licence, live data, UI) |
| `web/test/` | node tests incl. jsdom page flows (`npm test`); Chromium test: `00-hq/site/tests/test_mapstory_studio.py` |
| `web/tools/build.mjs` | `npm run build` writes `studio.js`, the web map and fonts; `--check` fails on stale output (CI) |
| `00-hq/site/netlify/functions/ms-data.mjs` | live World Bank proxy (`_mapstory/live-data.mjs`, tests `00-hq/site/tests/mapstory-data.test.mjs`) |

---

Idea from Akhil's Facebook reel, 19 Dec 2026 (Nivedan Rathi showing Bruce's free "Map Story Kit"):
"make … Claude skills and try to sell them as extension or another ways".

**What it is:** one Agent Skill (`skill/map-story/`, SKILL.md standard) that makes 20-60 s
animated map explainer videos in a vintage-atlas style: camera moves over a real map,
highlighted countries or Indian states, pins, routes, rolling numbers, date stamps, paper
caption cards and word-by-word subtitles in English, Telugu or Hindi. Our own code and look
(not a copy of Bruce's kit, which we never downloaded).

**Why ours sells where free ones exist** (research/research-2026-12-19.md): every popular free
version (3,712★, 3,037★, 482★ on GitHub) needs a computer with Claude Code, Node or paid APIs.
Ours runs inside the Claude app itself (only Python + Pillow, data and fonts bundled, MP4 if
ffmpeg is there, GIF if not), and is the only one with Telugu/Hindi captions and India's
officially claimed outline.

| Path | What |
|---|---|
| `skill/map-story/SKILL.md` | the skill Claude reads |
| `skill/map-story/scripts/` | renderer (`render.py check|stills|video|find`) |
| `skill/map-story/assets/` | map data (Natural Earth, public domain) + Noto fonts (OFL) |
| `skill/map-story/examples/` | 3 fact-checked demo stories (Salt March, Telangana in Telugu, Suez 16:9) |
| `tools/build_mapdata.py` | rebuilds `world.json` from Natural Earth |
| `tools/package.py` | makes the upload zip `dist/map-story-v1.1.0.zip` (~870 KB) |
| `tests/test_map_story.py` | 22 tests; also run in the Kalpa quality workflow |
| `SELLING-PLAN.md` | how to sell it, prices with sources, what needs Akhil |

Run: `python3 08-microapps/map-story/tests/test_map_story.py` ·
`python3 08-microapps/map-story/skill/map-story/scripts/render.py video <story.json> -o out.mp4`

Status 19 Dec 2026: built and tested, **not listed or sold**. Needs Akhil's yes on price and
channel, the legal team's read of `skill/map-story/LICENSE.md`, then the sales page.
Kalpa standard: no web UI yet, so the UX/SEO/tap rows apply to the sales page when it is built.

## Done-for-you videos (no Claude)

| Part | Runs on | What it does |
|---|---|---|
| `00-hq/site/map-story/` | Netlify | sales page, brief form, private order page, skill download |
| `00-hq/site/netlify/functions/ms-*.mjs` | Netlify Functions + Blobs | save brief, claim after payment, status, video, one change, skill zip |
| `service/worker.py` | GitHub Actions (`map-story-orders.yml`, every 15 min) | free Groq model writes the story (Cloudflare backup), code checks it, a second model checks every line against the brief, the runner draws the MP4, Blobs keeps it 30 days |
| `service/blobs.mjs` | GitHub Actions | Netlify Blobs bridge (the site's pinned `@netlify/blobs`) |

Switch (22 Dec 2026, Akhil: "do it"): the queue is on unless the repository variable `MAP_STORY_ORDERS` is `off` (kill
switch). It needs the GitHub secret `NETLIFY_AUTH_TOKEN`; until that exists each scheduled run stops at its first step
in seconds. `NETLIFY_SITE_ID` defaults to the kalpa-labs site. A manual run with "Self test" draws a made-up sample with the real free models and keeps it as an artifact.
Tests: `python3 tests/test_service.py` (fake models + local Blobs server), `node --test 00-hq/site/tests/mapstory.test.mjs`.
Legal read: `research/legal-read-2026-12-19.md`.
