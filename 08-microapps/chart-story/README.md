# Chart Story (b8)

A Claude Agent Skill that turns numbers into short animated chart videos (MP4) for reels and YouTube: bar chart races,
self-drawing line charts, rising comparison columns and paper cards, with word-by-word subtitles in English, Telugu or
Hindi and Indian (12,34,567 · lakh · crore) or Western number formats. Sibling of Map Story (`../map-story`).

| Path | What |
|---|---|
| `skill/chart-story/` | the skill the buyer uploads (SKILL.md, scripts, fonts, examples, references, LICENSE.md) |
| `tools/package.py` | builds `chart-story-v<version>.zip` (repeatable bytes) |
| `tests/test_chart_story.py` | 20 tests: limits, number formats, story checks, CSV, ranks, race extras, drawing at 3 sizes, resume, GIF, zip |
| `research/research-2026-12-22.md` | prior art, prices people pay, example data sources, proposed offer |

Run: `python3 skill/chart-story/scripts/render.py video skill/chart-story/examples/gdp-race.json -o out.mp4`
(about 40 s for 27 s of 1080x1920 video on a laptop-class CPU). Only Pillow is needed; ffmpeg for MP4 (GIF without it).

Status (22 Dec 2026): built and tested, not listed. Price and launch wait on Akhil.
