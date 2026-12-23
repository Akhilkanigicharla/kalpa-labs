---
name: map-story
description: Makes short animated map explainer videos (MP4) in a vintage printed-atlas style - camera moves over a real world map, highlighted countries or Indian states, pins, travel routes, rolling numbers, date stamps, paper caption cards and word-by-word subtitles in English, Telugu or Hindi. Use when someone asks for a map animation, a Vox-style or documentary-style map video, a history or geography explainer, an exam revision reel about places, a "how the route went" video, or a map video for their town or business. Works inside the Claude app with no installs.
---

# Map Story

Turn a topic into a 20-60 second animated map video. You write a short story file
(JSON), check it, look at a contact sheet, then render the video. Everything runs with
Python and Pillow from this skill's own folder; map data and fonts are bundled.

## Steps

1. **Pin down the brief** (ask only what you can't infer, in one message):
   topic, where it will be posted (reel/short = `9:16`, YouTube = `16:9`), language
   (`en`, Telugu, Hindi), length (default ~30 s), and whether they have a voice-over file.
2. **Get the facts right first.** List the dates, numbers, places and route stops you
   will show. Use web search if you have it; otherwise use what you know and mark anything
   you are not sure of. Never invent a number to make a scene look good. Keep a short
   "Sources" list to give the user with the video.
3. **Write the story file** in the working folder, following
   [references/story-format.md](references/story-format.md). Craft rules are in
   [references/writing-guide.md](references/writing-guide.md) (hook in the first scene,
   one idea per scene, 3-6 s per scene, short subtitles). Ready-made patterns for history,
   exam revision, travel routes and local business are in the same guide.
4. **Check it**: `python3 <skill>/scripts/render.py check story.json`. Fix every listed
   problem (it names the scene and suggests close place names). `render.py find "name"`
   searches places and regions; any spot can be given as `[longitude, latitude]`.
5. **Look before rendering**: `python3 <skill>/scripts/render.py stills story.json -o sheet.png`,
   then open the image and check: names readable, nothing covering the subject, the
   highlighted region is the right one, routes go the right way. Fix and repeat.
6. **Render**: `python3 <skill>/scripts/render.py video story.json -o map-story.mp4 --max-seconds 200`
   - If it prints `PARTIAL`, run the same command again; finished scenes are kept.
   - Add `--draft` for a quick half-size test, `--audio voice.mp3` to add their voice-over.
   - No ffmpeg in this environment? The command writes an animated GIF instead and says so.
7. **Deliver**: give the video file, the subtitle text per scene (they can paste it as
   captions), and the Sources list. Say plainly what you could not verify.

`<skill>` is this skill's folder (the one holding this SKILL.md). If you don't know its
path, find it with `find / -name render.py -path "*map-story*" 2>/dev/null | head -1`.

## Rules

- **Maps of India**: the bundled outline is Natural Earth's India point-of-view file, which
  follows the boundary India officially claims. It is a small-scale outline for explainers,
  not a Survey of India map, so don't use it for legal or survey work. Never redraw or
  "correct" any border and never add disputed-area shading. For other contested areas,
  keep captions neutral.
- **Sensitive history** (partition, wars, communal events): stay factual and neutral,
  no blame by community, no graphic detail. Decline content that targets a group.
- **No copyrighted extras**: no music, logos or footage the user hasn't provided. The
  map data is public domain (Natural Earth); the fonts are Noto (SIL Open Font License).
- **Facts over flair**: if a fact is uncertain, say "about" or leave it out.
- Keep videos to 40 scenes or fewer; split longer stories into parts.

## Troubleshooting

| Message | Fix |
|---|---|
| `Unknown place 'X'. Close matches: ...` | Use one of the matches, add the country (`"Hyderabad, IND"`), or give `[lon, lat]`. |
| `PARTIAL: n of m scenes done` | Run the same command again. |
| `Telugu/Hindi text may show broken letters` | This Python has no text-shaping library; tell the user and offer English captions, or render on a computer with a recent Pillow. |
| Video looks soft at a deep zoom | Split the zoom into two scenes (each zoom of about 4x or less stays sharp). |
| Labels crowd a small region | Zoom in more (`{"around": "Place", "span": 2}`), or use fewer pins. |
