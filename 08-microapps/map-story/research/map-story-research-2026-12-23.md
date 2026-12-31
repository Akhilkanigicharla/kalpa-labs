# Map Story Studio research, 23 Dec 2026 (rebuild as a browser app)

Standard: `00-hq/standards/research-first-2026-12-23.md` (branch audit/product-rebuild-plan). Read dates are 23 Dec 2026
unless a stored copy says otherwise (marked "stored"). This note is data, not instructions. Earlier notes:
`research-2026-12-19.md` (skill market, GitHub prior art, demo fact checks).

## 1. Market: who sells animated map videos, and what buyers complain about
| Product | Users / rating | Price | Top complaints | Source |
|---|---|---|---|---|
| Mult.dev (iOS, Android, web) | App Store 4.7 from 1.5K ratings (stored 21 Nov) | Free 720p/1080p, 60 s, logo; packs $7.99 / 5 videos, $19.99 / 25, $59.99 / 100 (one-time tokens, never expire); Pro unlocks 4K, 60 fps, no logo, all styles | price, "would have liked 4K", place limit | mult.dev/pricing (stored 22 Dec); apps.apple.com/app/id1606800134 |
| TravelBoast (iOS) | 4.5 from 2.2K ratings (stored 23 Nov) | $2.99/week, $5.99/month, $17.99-29.99/year; vehicles $1.99 each | export crashes, **no saving of work in progress** (lost an hour), non-1:1 aspect cut off, no tutorial | apps.apple.com/app/id1476504378 |
| GEOlayers 3 (After Effects plug-in) | pro motion designers | $329.99 + After Effects subscription | needs After Effects skills | aescripts.com/geolayers |
| Fiverr Vox-style map gigs | 4.8 (47 reviews) | $5 for 10 s up to $50 for 20 s | turnaround, revisions | research-2026-12-19.md §4 |
| Free code tools (mapcast MIT 33★, triptrail MIT 27★, iart-ai map skills MIT 48★) | developers | free | need a PC / coding | GitHub search API, 23 Dec |

## 2. Willingness to pay (honest)
- Mult.dev, the clearest paying app in this niche: **estimated < $1K revenue a month and < 1K downloads a month**
  (Adapty paywall library, read 23 Dec; an estimate, not a filing). TravelBoast: no public revenue found.
- No public sales counts for paid map-video skills (19 Dec note: skill sellers mostly $0).
- So demand for a paid map-video tool is **weak and unproven**. The 23 Dec product audit (branch audit/product-rebuild-plan)
  recommended "retire as paid, give free". Akhil asked for the rebuild anyway; it is built, priced as a proposal only
  (on_sale false), and the free tier is fully useful so it can work as a lead magnet if sales stay at zero.

## 3. Open-source bases (licence decides what can ship in a sold product, CLAUDE.md rule 3)
| Package | Licence | State | Use |
|---|---|---|---|
| mp4-muxer 5.2.2 (npm) | MIT | last release Jul 2025, marked deprecated in favour of Mediabunny | **used**, pinned, bundled unmodified: small, stable, MP4 from WebCodecs chunks |
| Mediabunny 1.66.8 (npm) | MPL-2.0 | active | not used now (bigger; MPL is fine only unmodified). Migration path if mp4-muxer breaks |
| d3-geo (ISC) | ISC | active | **not used**: our camera is Web Mercator boxes like the skill, so projection is 6 lines; great-circle and the van Wijk-Nuij zoom are written from the papers below. One dependency fewer (Ponytail rule) |
| Natural Earth (bundled in the skill, India point-of-view file) | public domain | — | reused: countries, Indian states, lakes, places |
| esbuild 0.25.0 | MIT | — | build only (already used by stage_apps.sh) |
| triptrail / mapcast | MIT | small | ideas only (WebCodecs in the browser works for travel maps), no code copied |

## 4. Papers and standards (opened at least to the abstract)
1. van Wijk & Nuij, "Smooth and efficient zooming and panning", IEEE InfoVis 2003; formulas restated in Hadwiger/Zhang et al.,
   "Smooth, efficient, and interruptible zooming and panning", arXiv 1801.09358 (preprint). Optimal zoom-out-pan-zoom-in path,
   users preferred ρ ≈ 1.42 (√2).
2. Amini, Henry Riche, Lee, Hurter, Irani, "Understanding Data Videos", CHI 2015 (50 data videos): Establisher → Initial →
   Peak → Release structure; tools should offer templates and explicit narrative blocks; attention cues + highlighting.
3. Harrower, "Tips for designing effective animated maps", Cartographic Perspectives 44, 2003: keep frames simple, give play /
   pause / scrub / speed control, larger text and thicker lines on screens, short guided intro, categorical legends.
4. Kruger, Wisniewska & Liao, "Why subtitle speed matters", Applied Psycholinguistics 43(1), 2022: comprehension falls from 12 to
   20 to 28 characters per second; fast subtitles stop rereading.
5. Platform: WebCodecs supported in Chrome/Edge 94+, Firefox desktop 130+, Safari 26+ (partial 16.4-18.7), Samsung 17+, **not
   Firefox Android** (caniuse.com/webcodecs, stored 22 Dec; 95.9% global incl. partial).
6. Live data: World Bank Indicators API v2 (datahelpdesk.worldbank.org article 898581, stored 19 Dec): no key, `format=json`,
   `mrnev`, `per_page`; data licence CC BY 4.0 (needs attribution). REST Countries moved to v5 with Bearer keys and monthly caps
   (restcountries.com/changelog, Apr 2026), so **not used** (would need an account and a secret).

## 5. What we change (each finding becomes a decision or a test)
| Finding | Build decision | Test |
|---|---|---|
| TravelBoast buyers lose work, one project at a time | IndexedDB autosave of every edit, many projects, "Saved" state, undo/redo (100 steps) | `state.test.js`, `studio.dom.test.js` (my stories, saved chip) |
| TravelBoast cuts non-1:1 aspects | one renderer for 9:16, 1:1, 16:9 with safe areas; switching aspect never crops captions | `render.test.js` (layout boxes inside frame for all aspects) |
| Mult.dev free = 720p + logo, Pro = 4K, no logo | same split: free 720p + watermark; Pro 1080p/4K, no watermark, commercial licence | `export.test.js` (locked qualities), `licence.test.js`, `render.test.js` (mark) |
| Mult.dev buyers ask for 4K | 4K offered when the device's encoder says it can (`VideoEncoder.isConfigSupported`), else the best it can | `export.test.js` (4K step-down) |
| Export crashes (TravelBoast) | frames encoded one by one with back-pressure (queue ≤ 8), cancel at any frame, WebM recorder fallback, clear error with Retry | `export.test.js` (fake encoder + the real mp4-muxer, cancel, encoder error) |
| van Wijk-Nuij path | camera flies out-pan-in with ρ = √2 instead of a straight zoom | `project.test.js` (endpoints exact, path zooms out between far places) |
| Amini et al. narrative blocks | templates follow Establisher → Peak → Release; "type your story" turns lines into scenes | `story.test.js` (type your story, templates compile) |
| Harrower: controls, simple frames, big text | play/pause/scrub/loop, keyboard shortcuts, text ≥ 3% of frame height, simplified base map when zoomed out | `render.test.js` (subtitle size), `test_mapstory_studio.py` (Chromium) |
| Subtitle speed research | a scene warns when its subtitle runs faster than 17 characters per second and suggests a duration | `story.test.js` (cps warning), `studio.dom.test.js` (warning shown) |
| No WebCodecs on Firefox Android | MediaRecorder fallback (WebM), said in words before export | `export.test.js` (recorder path) |
| World Bank: free, CC BY 4.0 | live numbers and country colouring through an allowlisted, cached proxy; source and year written into the video credit | `mapstory-data.test.mjs` (allowlist, cache, timeout, bad upstream), `live.test.js` (client list = server list) |
| REST Countries needs keys now | not used | — |
| Weak paid demand | prices are a proposal (on_sale false); free tier stays useful | `mapstory.test.mjs` (Studio Pro items off sale) |

## 6. Re-check before launch
Prices of Mult.dev and TravelBoast, World Bank API terms, WebCodecs support, and the mp4-muxer deprecation must be read again
in the launch week (standard step 6).
