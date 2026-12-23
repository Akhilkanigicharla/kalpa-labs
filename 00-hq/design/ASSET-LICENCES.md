# Asset licence register (launch-exposure row 19)

Every font, picture, icon, sound and video a customer page ships, where it came from and its licence.
Add a row before adding a new asset. `python3 00-hq/tools/launch20.py` fails if this file is missing.
Started 22 Dec 2026 (Akhil's "20 things so your app isn't exposed at launch" reel, 19 Dec 2026).

## Fonts (all SIL Open Font License 1.1; the OFL text ships next to the files)
| Font | Files | Source | Licence file |
|---|---|---|---|
| Rozha One (headings, Latin only) | `rozha-one-latin-400-normal.woff` | Google Fonts via @fontsource | `OFL-rozha-one.txt` |
| Anek Latin, Anek Telugu, Anek Devanagari (body) | `anek-*-normal.woff(2)`; `anek-telugu-label-700.woff2` is our 2 KB subset of Anek Telugu 700 holding only the letters of తెలుగు (OFL allows subsetting) | Google Fonts via @fontsource | `OFL-anek.txt` |
| Noto Sans Telugu (apps, Map Story) | `noto-sans-telugu-*.woff2` | Google Fonts via @fontsource | `OFL-noto.txt` |
| JetBrains Mono (numbers in apps) | `jetbrains-mono-latin-600-normal.woff2` | JetBrains via @fontsource | `OFL-jetbrains-mono.txt` |

## Pictures and icons
| Asset | Where | Source | Licence |
|---|---|---|---|
| Kalpavruksha tree logo, `favicon.svg`, `favicon.ico`, `apple-touch-icon.png` | site root, apps | Drawn for Kalpa Labs (`00-hq/design/brand/kalpavruksha.svg`) | Owned by Kalpa Labs |
| `og.png`, `og.jpg` share pictures | site root, Map Story | Made from our own logo and text | Owned by Kalpa Labs |
| App icons (`icon.svg`, `icon-192.png`, `icon-512.png`) | Bhasha Kids, Jyotish, Photo Studio, PinVeil, Kalpa QR | Drawn for Kalpa Labs | Owned by Kalpa Labs |
| Inline line icons in pages | every page | Drawn for us, or copied from Phosphor Icons | Ours / MIT (Phosphor) |
| Map Story demo videos and posters (`map-story/media/*.mp4`, `*.jpg`) | `/map-story/` | Rendered by our own Map Story renderer from Natural Earth map data with Noto fonts | Natural Earth: public domain; Noto: OFL; render owned by Kalpa Labs |
| Chart Story demo videos and posters (`map-story/media/chart-*.mp4`, `chart-*.jpg`) | `/map-story/#chart` | Rendered by our own Chart Story renderer from World Bank WDI data with Noto fonts; data credited on screen | World Bank WDI: CC BY 4.0; Noto: OFL; render owned by Kalpa Labs |

## Rules
- No stock photos, no pictures found on the web, no logos of other companies (trademarks) except where a payment
  provider's own rules ask for its mark beside its button.
- Lucide stays banned by `vibecheck.mjs`; icons are ours or Phosphor (MIT), one style per product.
- GPL/AGPL assets are never copied into a sold product (CLAUDE.md rule 3).
