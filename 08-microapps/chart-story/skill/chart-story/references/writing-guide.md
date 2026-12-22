# Writing guide

## Shape of a good chart video (20-45 s)
1. **Hook card (2-3 s)**: a question the chart answers. "Which economies grew the most since 2000?"
2. **The chart (10-20 s)**: one race or line. Subtitle says what to watch: "Watch India climb."
3. **The number (4-6 s)**: a `compare` of start vs end, or the two closest rivals.
4. **Ending card (2-4 s)**: the one fact to remember, and the source.

## Honest charts
- Bars start at zero (always, the renderer does this). Lines start at zero unless the data
  only makes sense on a narrow range; then say so in `small`.
- Same unit for everything in a scene. Don't mix crore and lakh, or nominal and real money.
- Money over many years: say "current US dollars" or "not adjusted for inflation" when true.
- Say "about" for rounded numbers. Write the exact figure in the caption if it matters.
- If sources disagree (ranks often do), say whose figures these are: "In World Bank figures...".

## Words on screen
- Subtitles: 8-16 words per scene, plain words, numbers as people say them
  ("about 3.76 trillion dollars").
- Telugu and Hindi: write naturally (కోట్లు, करोड़), and use `"unit": {"scale": 1e7, "suffix": " కోట్లు"}`
  so the numbers match the words.
- Names on bars: short forms are fine (UK, US), but use the same name in every scene.

## Ready patterns
- **Ranking over time**: race of the top 8-10, highlight one name.
- **Two rivals**: line of the two, then `compare` of the latest year.
- **Before and after**: `compare` with 2 items, then a card with the change in words.
- **Exam revision**: a race or compare of a stat that is in the syllabus, with the year on the card.
- **Local business**: monthly sales or customers as a line (only with the owner's own numbers).
