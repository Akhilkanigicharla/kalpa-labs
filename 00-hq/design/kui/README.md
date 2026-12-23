# Kalpa UI: one type and spacing system (23 Dec 2026)

**Why.** Akhil, 23 Dec 2026: "you made shitty job with ui and fonts to existing tablife and other world and newly created
pinveil too did you use 200+ standard". The live pages used four looks and six font families: the v2 skin, Geist at the time (HQ, kits,
BotBhai), the new home page's own CSS, Tab Lifeboat (Rozha One headings, Anek Latin body loaded only as its 600 file, so every
paragraph rendered semi-bold, on parchment) and PinVeil (Rozha One + Anek + JetBrains Mono). Pages had up to 21 different text
sizes. The 291-item standard (PR 182) checks code rules; its visual rows (alignment, one accent, hierarchy) are "manual
screenshot review" rows that no tool scored, so nothing stopped the drift.

**What.** `kalpa-ui.css` (this folder) + its fonts, copied by `sync.mjs` to `00-hq/site/kui/`, `08-microapps/pinveil/kui/`
and the Tab Lifeboat build (`vendor/kui/`). Loaded last in `<head>`, it sets the family, the size scale, weights, line heights,
heading rules, buttons, footer links and focus ring for every world; each world keeps its own accent colour.

| Token | Phone (≤400 px) | Desktop (1240 px) | Use |
|---|---|---|---|
| `--t-xs` | 13 | 13 | fine print only |
| `--t-sm` | 14 | 15 | meta lines, captions, tables |
| `--t-base` | 16 | 17 | body text |
| `--t-lg` | 18 | 20 | lead paragraphs, h3 |
| `--t-xl` | 20 | 24 | small section titles |
| `--t-2xl` | 24 | 32 | h2 |
| `--t-3xl` | 30 | 44 | h1 on inner pages |
| `--t-4xl` | 36 | 60 | hero h1 |

Line height 1.6 body, 1.2 h2, 1.08 h1. Weights 400 text, 500 labels, 600 small headings and buttons, 650 titles and prices.
Spacing on a 4 px grid (`--s-1` 4 px … `--s-24` 96 px), page gutter 20 to 32 px, section gap 56 to 96 px.

**Research (read 22-23 Dec 2026).**
- Typeface (changed 23 Dec 2026, same day): IBM Plex Sans for headings and text, IBM Plex Mono for codes (IBM, OFL 1.1,
  https://github.com/IBM/plex, files from @fontsource-variable/ibm-plex-sans 5.3.1 and @fontsource/ibm-plex-mono). Geist was
  first, but Impeccable (below) lists it among the overused "AI look" faces, with Inter, Roboto, Fraunces and Space Grotesk.
  Onest was tried next and dropped because it has no rupee sign (U+20B9), which every kit price needs; Plex has the rupee
  sign, Latin Extended and Cyrillic. Noto Sans Telugu / Devanagari (OFL, @fontsource-variable 5.3) stay the partners for
  Indian scripts, loaded only when a page has those letters (unicode-range).
- Body size: 16 px is the most common SaaS website body size (43% of sites, same survey); 17 px on desktop.
- Spacing: WCAG 2.2 SC 1.4.12 (https://www.w3.org/WAI/WCAG22/Understanding/text-spacing) asks pages to survive line height 1.5,
  so text is set at 1.6.
- Line length: 50-75 characters, about 65 best (Oregon State summary of UXPin research + WCAG 1.4.8 at 80 max,
  https://blogs.oregonstate.edu/calverta/line-width-in-digital-typography-for-accessibility-and-comprehension/), so paragraphs
  cap at 56ch, which in Plex (its "0" is wider than the average letter) holds about 70-75 characters.
- Fluid scale: clamp() between a phone and a desktop width, the Utopia method (https://utopia.fyi/type/).

**Screenshots.** Take page screenshots with `--font-render-hinting=none` in headless Chromium: Linux hinting snaps the
glyphs to whole pixels and makes words look badly spaced ("no tes"), which phones (iOS, Android) do not do.

**Checks.** `python3 00-hq/design/kui/test_kui.py` (in the Kalpa quality workflow): copies in sync, every public page loads
`kalpa-ui.css` last, no rule names a retired face, no hand-set font size of 14 px or more in the served stylesheets.

**Slop check (Akhil's reel, 23 Dec 2026).** Impeccable (https://github.com/pbakaus/impeccable, Apache-2.0, Paul Bakaus;
about 128k stars and updated 23 Dec 2026 when read) lists 63 rules that flag the "AI-made" look and basic quality defects
(`crates/live/assets/antipatterns.json`). `slopcheck.js` is our own port of those rules, written from their published
descriptions and matched to Impeccable's own conditions where they are in its source (spacing: one value over 60% and at
most 3 values; straggler and unbalanced heading skip text set to wrap pretty or balance; cramped padding only for boxes with
more than 4 characters of text). No Impeccable code is copied or run. `slopcheck.py` renders every public page at 390 px
light, 390 px dark and 1280 px, adds four checks of its own (cream background, faces outside this type system, sizes off
this scale, hover that moves the layout) and scores each page: 100, minus 8 per "AI look" rule, minus 3 per quality rule.

    python3 00-hq/design/kui/slopcheck.py                     # every public page; exit 1 on any "AI look" rule
    python3 00-hq/design/kui/slopcheck.py --pages /pinveil/   # one site or page
    node 04-extensions/src/tests/e2e/slop.e2e.mjs             # the Tab Lifeboat popup and settings, after a build

Both run in the Kalpa quality workflow (job `slopcheck`, and `tab-lifeboat` for the extension). A diagram that really is a
drawing of the product can waive one rule with `data-impeccable-ignore="rule-id"`, as Impeccable allows; say why beside it.
