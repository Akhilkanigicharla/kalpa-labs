# Story file format

A story is one JSON file. Only `scenes` is required.

```json
{
  "title": "The Salt March, 1930",
  "aspect": "9:16",
  "style": "atlas",
  "fps": 24,
  "credit": "Sources: NCERT Class 8",
  "scenes": [ { "duration": 4, "view": "India", "subtitle": "..." } ]
}
```

| Key | Values | Default |
|---|---|---|
| `aspect` | `9:16` (reels, shorts), `16:9` (YouTube), `1:1`, `4:5` | `9:16` |
| `style` | `atlas` (cream paper) or `night` (dark slate) | `atlas` |
| `fps` | 10-60 | 24 |
| `credit` | small italic text in the bottom-left corner of every frame | none |

## Scene keys

Every key except `duration` and `view` is optional. Times (`at`, `dur`) are seconds from the start of the scene.

### `duration`
0.8-20 seconds. 3-6 s reads well.

### `view` (camera)
- A region: `"India"`, `"Telangana"`, `"Egypt"`, `"USA"` (country names, ISO3 codes, Indian states).
- `"world"`.
- A box: `[west, south, east, north]` in degrees.
- Around a place: `{"around": "Hyderabad", "span": 3}` (span = degrees each side; smaller = closer).
- Several regions at once: `{"fit": ["United Kingdom", "India"]}`.
- A move: `{"from": <view>, "to": <view>}`. The camera eases between them. Keep each zoom to
  about 4x or less (for example India -> Gujarat, not world -> a village); chain scenes for deeper zooms.
- A single view gets a slow 6% push-in so the frame never feels frozen.

### `highlight`
Region names, or objects: `{"region": "Gujarat", "at": 1.0, "color": "accent"}`.
Fills the region with colour and hatching, fading in at `at`.

### `pins`
`{"place": "Mumbai", "label": "Bombay, 1869", "at": 0.5, "color": "accent"}`.
`place` can be a city, `"City, ISO3"` (e.g. `"Hyderabad, IND"`), a region, a named lake, sea, strait, bay, canal,
mountain or island (`"Gatun Lake"`, `"Strait of Gibraltar"`, `"Mount Kilimanjaro"`), or `[lon, lat]` for an exact spot you were given.
`label` defaults to the place name; use `""` for no label.

### `routes`
`{"from": "London", "via": [[-10, 37], [32.3, 31.26]], "to": "Mumbai", "at": 0.5, "dur": 3, "label": "through Suez", "color": "accent2"}`.
Draws a dashed line along the great-circle path between stops, with a moving head.
Add `via` points to bend a sea route around land. A ring pulses at the last stop when the line arrives.
- `"mode": "plane" | "train" | "car" | "bus" | "boat"`: the head becomes that vehicle, turned to face where it is going.
- `"distance": "km"` (or `"mi"`): a small counter above the head counts the distance as the line draws. It measures
  the straight great-circle line between stops (right for flights). For a road, rail or sea trip, only add it when the
  brief gives the real distance, as `{"unit": "km", "total": 1450}`: the counter then counts up to that number.

### `card`
`"Some text"` or `{"text": "...", "at": 0.3, "pos": "top" | "center" | "bottom", "color": "accent"}`.
A torn-paper caption card that slides in. Up to about 12 words.

### `number`
`{"value": "₹7,200", "label": "per tonne", "at": 0.5, "pos": "center" | "top" | "bottom"}`.
Digits roll into place like an odometer; other characters (₹ $ , % km) stay still.

### `stamp`
`"1930"` or `{"text": "1930", "small": "March 12", "at": 0.6, "pos": "top-right" | "top-left" | "bottom-right" | "bottom-left"}`.
An ink stamp that thumps onto the page. Best for years and short tags.

### `subtitle`
The narration line for the scene, shown word by word, with the current word in gold.
Up to 220 characters; 8-16 words per scene is ideal. Telugu and Hindi work.

### `note`
Free text for yourself (sources, reminders). Not drawn.

## Colours
`accent` (vermilion), `accent2` (indigo blue), `accent3` (ochre gold), `ink`, or any `#rrggbb`.

## Minimal example

```json
{"aspect": "9:16", "scenes": [
  {"duration": 4, "view": {"from": "India", "to": "Telangana"}, "highlight": ["Telangana"],
   "subtitle": "Telangana became India's newest state in 2014."}
]}
```

Full examples: `examples/dandi-march.json` (route + pins + number), `examples/telangana-te.json`
(Telugu), `examples/suez-shortcut.json` (16:9, night style, two routes).
