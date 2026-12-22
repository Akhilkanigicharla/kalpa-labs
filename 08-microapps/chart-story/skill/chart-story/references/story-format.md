# Story file format

A story is one JSON file:

```json
{
  "title": "The world's biggest economies, 2000-2024",
  "aspect": "9:16",
  "style": "paper",
  "credit": "Source: World Bank, GDP (current US$), updated 16 Dec 2026",
  "unit": {"prefix": "$", "suffix": " bn", "style": "western"},
  "scenes": [ ... ]
}
```

- `aspect`: `9:16` (reel/short, default), `16:9` (YouTube), `1:1`, `4:5`.
- `style`: `paper` (cream paper, ink colours) or `night` (dark).
- `fps`: 24 (default), 25 or 30.
- `credit`: the source line, drawn small at the bottom of every frame.
- `unit`: how numbers are written, for every scene (a scene can override it):
  - `prefix` / `suffix`: short text such as `"₹"`, `" cr"`, `" km"`, `"%"`.
  - `scale`: divide values first, e.g. `1e7` to show crores, `1e9` billions.
  - `decimals`: 0-3.
  - `style`: `indian` (12,34,567, default), `western` (1,234,567), `plain` (1234567),
    `short` (1.2K, 3.4M, 5.6B), `short-indian` (1.2K, 3.4 L, 5.6 Cr).

## Scenes

Every scene has `type` and `duration` (1-60 seconds), and may have `title`, `small`
(a line under the title), `subtitle` (narration shown word by word, up to 220 characters),
`unit`, `colors` and `note` (for you; not drawn).

### `race` (bar chart race)
```json
{"type": "race", "duration": 16, "title": "Biggest economies by GDP",
 "periods": ["2000", "2001", "..."], "series": {"India": [468.4, 485.4, "..."], "China": ["..."]},
 "top": 10, "highlight": ["India"], "colors": {"India": "accent"}}
```
- `periods`: labels in order (years, months, quarters).
- `series`: one list per item, one value per period; `null` for a missing value (filled from
  the values around it). Values must be 0 or more.
- or `"csv": "data.csv"` instead of `periods` + `series` (first column = period, header = names).
- `top`: how many bars show (3-15, default 8).
- `highlight`: names to colour; the rest turn grey. Leave out to colour all.
- About 0.5-0.8 seconds per period reads well (25 years ≈ 14-18 s).
- `"cumulative": true`: add each period to the ones before (monthly sales → sales so far). Also works in `line`.
- `"fixed_scale": true`: keep the axis at the biggest value of the whole race, so growth shows
  as bars getting longer (by default the axis follows the leading bar).
- `"summary": "World total:"`: a small running total of every series, under the chart.
- `"marker": "mean"` or `"median"`: a dashed line at the average or median of the bars on
  screen, with its value. Or `{"kind": "median", "label": "Middle of the top 10"}` for your own words.

### `line`
Same `periods` / `series` / `csv` / `highlight` as a race. Lines draw from left to right and
carry their latest value at the tip. `"zero": false` starts the axis near the smallest value
instead of 0 (only when that is honest for the data).

### `compare`
```json
{"type": "compare", "duration": 5, "title": "India's GDP",
 "items": [{"label": "2000", "value": 468.4}, {"label": "2024", "value": 3759.8}]}
```
2-5 columns rise one after another while their numbers count up.

### `card`
```json
{"type": "card", "duration": 3, "text": "By 2024, India was fifth.", "small": "World Bank figures"}
```
A paper card for an opening question, a key fact or an ending.

## Colours
`accent` (vermilion), `accent2` (indigo), `accent3` (gold), `muted` (grey), or `#rrggbb`.
Without colours, each name keeps the same colour in every scene.
