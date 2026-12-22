---
name: chart-story
description: Makes short animated chart videos (MP4) for reels and YouTube from real numbers - bar chart races where bars overtake each other year by year, line charts that draw themselves, side-by-side comparisons with counting numbers, and paper title cards, with word-by-word subtitles in English, Telugu or Hindi and Indian number formats (lakh, crore, 12,34,567) or Western ones. Use when someone asks for a bar chart race, a "data video", an animated chart or graph, a stats reel, a ranking over time, or wants a spreadsheet or CSV turned into a short video. Works inside the Claude app with no installs.
---

# Chart Story

Turn numbers into a 15-60 second animated chart video. You write a short story file
(JSON), check it, look at a contact sheet, then render. Everything runs with Python and
Pillow from this skill's own folder; fonts are bundled.

## Steps

1. **Pin down the brief** (one message, only what you can't infer): the topic, where it
   will be posted (reel/short = `9:16`, YouTube = `16:9`), language for the words, length
   (default ~30 s), and the data: a file they upload (CSV or spreadsheet), numbers they type,
   or a topic you should find numbers for.
2. **Get the numbers right first.** Use the user's file as given. If you find numbers
   yourself, use an official or primary source (government statistics, World Bank, IMF,
   RBI, NPCI, a company's own report), and keep a Sources list with the exact table and
   date. Never round, smooth or invent a value to make the race look better. If two sources
   disagree, say so in the video or the caption.
3. **Write the story file** following [references/story-format.md](references/story-format.md).
   A spreadsheet can be saved as CSV (first column = year or month, one column per item) and
   used with `"csv": "data.csv"`. Craft rules are in [references/writing-guide.md](references/writing-guide.md).
4. **Check it**: `python3 <skill>/scripts/render.py check story.json`. Fix every listed problem.
5. **Look before rendering**: `python3 <skill>/scripts/render.py stills story.json -o sheet.png`,
   open the image and check that every name and number is readable and that nothing covers the bars.
6. **Render**: `python3 <skill>/scripts/render.py video story.json -o chart-story.mp4 --max-seconds 200`
   - If it prints `PARTIAL`, run the same command again; finished scenes are kept.
   - `--draft` makes a quick half-size test; `--audio voice.mp3` adds their voice-over.
   - No ffmpeg here? It writes an animated GIF instead and says so.
7. **Deliver**: the video, the subtitle text per scene (to paste as captions), and the
   Sources list. Say plainly what you could not check.

`<skill>` is this skill's folder (the one holding this SKILL.md). If you don't know its
path: `find / -name render.py -path "*chart-story*" 2>/dev/null | head -1`.

## Rules

- **Numbers are the product.** Every value on screen comes from the user's data or a named
  source. Put the source in `credit`; it is drawn at the bottom of every frame.
- **Money and markets**: show history only. No forecasts, targets, tips or "best stock" claims,
  and no past returns presented as what someone will earn.
- **Elections, religion, caste and communities**: show official figures neutrally, with no
  ranking of people or groups as better or worse.
- **No copyrighted extras**: no logos, music or footage the user hasn't provided.
- Keep videos to 30 scenes and 3 minutes or less; split longer stories into parts.

## Troubleshooting

| Message | Fix |
|---|---|
| `series 'X' has N values for M periods` | Every series needs one value per period; use `null` for a missing year. |
| `... is not a number` | Remove units and words from the cell (`₹`, `$`, `%` and commas are fine). |
| `a bar race needs values of 0 or more` | Use a line chart for numbers that go below zero. |
| `PARTIAL: ... scenes done` | Run the same command again. |
| Telugu or Hindi letters look broken | This Pillow has no text shaping; `check` warns about it. Render on another machine or use English. |
| `ffmpeg stopped while writing` | Usually low disk space; delete the `_parts` folder and use `--draft`. |
