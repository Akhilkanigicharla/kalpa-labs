# Map Story: animated map videos with Claude (b8 micro-app)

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
| `tools/package.py` | makes the upload zip `dist/map-story-v1.0.0.zip` (~870 KB) |
| `tests/test_map_story.py` | 19 tests; also run in the Kalpa quality workflow |
| `SELLING-PLAN.md` | how to sell it, prices with sources, what needs Akhil |

Run: `python3 08-microapps/map-story/tests/test_map_story.py` ·
`python3 08-microapps/map-story/skill/map-story/scripts/render.py video <story.json> -o out.mp4`

Status 19 Dec 2026: built and tested, **not listed or sold**. Needs Akhil's yes on price and
channel, the legal team's read of `skill/map-story/LICENSE.md`, then the sales page.
Kalpa standard: no web UI yet, so the UX/SEO/tap rows apply to the sales page when it is built.
