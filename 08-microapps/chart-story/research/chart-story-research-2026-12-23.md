# Chart Story web app: research, 23 Dec 2026

Why: Akhil (23 Dec 2026) said Chart Story (a Claude skill only) was badly built for a paid product: no real-time
integrations, no UI detailing. This note feeds the rebuild into a browser app at `/chart-story/`. Earlier notes:
`research-2026-12-22.md` (skill, prior art, example data). Everything below was opened today unless marked.
Firecrawl web search had no credits today, so web pages were found with the session's web search and read with a fetch;
papers through the Firecrawl paper index (abstracts read).

## 1. Competitors worldwide
| Tool | Price (read 23 Dec 2026) | Free tier | Video export | Top complaint / gap | Source |
|---|---|---|---|---|---|
| Flourish (Canva) | No prices on its own pricing page; Publisher and Enterprise are "get in touch" | Free, public, attribution | Video listed only under Enterprise; Free and Presenter export images, Publisher images + HTML | No MP4 below Enterprise, so people screen-record | flourish.studio/pricing; alienart.io/blog/best-animated-chart-video-software (third party, competitor) |
| Datawrapper | Free $0, Pro $21, Business $39 per user per month | PNG + publishing | None (PNG, PDF, SVG) | Static charts only | datawrapper.de/pricing |
| VIDIO bar chart race maker | Pro 20 $8/mo, Business 400 $40/mo, Studio 2000 $160/mo (annual billing shown) | Watermarked downloads | MP4 16:9, 9:16, 1:1; 8 s to 60 s; up to 40 names, 60 periods, 3-15 bars | Credit metering (0.5 credits per second of chart video) | vidio.ai/pricing, vidio.ai/tools/bar-chart-race-maker; claims "1 Million users", G2 4.8, Trustpilot 4.5 (counts not shown; self-reported) |
| Alien Art Charts | Pro price not on the pages read | 30 min of exports a month, up to 1080p/30 fps, watermark | MP4 in the browser; Pro adds 4K/60 fps, WebM | Its own blog is the comparison source, so its claims about others are biased | alienart.io/llms.txt, blog page above |
| Visme | Business $24.75 per user per month (yearly) | No downloads | MP4 on Business, 10 min cap | Presentation-style animation, no time-series race | alienart.io blog (third party) |
| Canva | Pro | 1080p | MP4 up to 4K on Pro | "No concept of" a time-series race | same |
| Chart Race (iOS) | Free + one-time Pro | Yes | Yes | 1.0 stars from 1 rating, ~50 installs (AppGoblin estimate) | appgoblin.info/apps/6756600404 |

## 2. Willingness to pay
- Alien Art (browser MP4 chart videos, the closest product to ours): about $1.6K MRR, Nov 2026 ("Current MRR: $1,636"),
  $1.7K Oct 2026, from TrustMRR as compiled by Starter Story (starterstory.com/businesses/alienart-io/revenue). Third-party,
  payment-data claims; not verified by us. This is real but small demand: one focused product earns about $20K a year.
- VIDIO sells chart video inside a wider AI video tool from $8/month; Datawrapper charges $21/month for static charts.
- No public sales count was found for a one-time-payment chart video tool. Evidence of demand at our price is therefore
  weak-to-moderate: people pay $8-$40 a month for video tools that include this, and one specialist earns ~$1.6K a month.

## 3. Open-source bases (npm registry + ecosyste.ms, 23 Dec 2026)
| Project | Licence | Stars / activity | Use here |
|---|---|---|---|
| mp4-muxer 5.2.2 (Vanilagy) | MIT | npm modified Jul 2025; deprecated in favour of Mediabunny (MPL-2.0) | Vendored unmodified to wrap WebCodecs H.264 into MP4. MIT keeps the sold product clean; Mediabunny is MPL and larger |
| PapaParse 5.5.3 | MIT | 5.7.2 published 14 Dec 2026 (9 days old); we pin the older 5.5.3 | CSV/TSV parsing (quotes, BOM, delimiter sniffing) |
| fflate 0.8.2 | MIT | stable since 2024 | Unzip .xlsx; we read the sheet XML ourselves. Not SheetJS: the npm `xlsx` 0.18.5 has known prototype-pollution and ReDoS advisories fixed only off-npm |
| dexplo/bar_chart_race | MIT | 1,406 stars, last push Jun 2024 | Ideas only (period summary, fixed scale), already in the skill |
| hatemhosny/racing-bars 0.5.1 | MIT | npm Jun 2026 | Ideas only (cumulative mode, fixed scale) |
| d3 7.9.2 | ISC | active | Not used: our canvas renderer needs only interpolation + ticks (a few lines each) |

## 4. Papers (abstracts read)
- Heer & Robertson 2007, "Animated transitions in statistical data graphics", IEEE TVCG, doi 10.1109/TVCG.2007.70539:
  animated transitions between statistical charts help viewers follow change; they give design principles (stage
  changes, keep marks consistent, simple transitions).
- Robertson, Fernandez, Fisher, Lee & Stasko 2008, "Effectiveness of animation in trend visualization", IEEE TVCG,
  doi 10.1109/TVCG.2008.125: animation works for presentation with an engaging presenter but is the weakest for analysis;
  small multiples and traces beat it there.
- Hu, Jiang, Riedmiller & Bearfield 2024, "Motion-based visual encoding can improve performance on perceptual tasks with
  dynamic time series", IEEE TVCG, doi 10.1109/TVCG.2024.3456405: staging steps and showing trajectory history reduce load.
- Kim & Heer 2021, "Gemini: a grammar and recommender system for animated transitions", TVCG, arXiv 2009.01429: staged
  designs ranked by a cost from perceptual studies; timing and staging matter more than effects.
- Amini, Riche, Lee, Hurter & Irani 2015, "Understanding data videos", CHI (umanitoba.ca publication page): 50
  professional data videos analysed; authoring tools for non-experts need a flexible, non-linear process that lets users
  go back to earlier steps.
- Tang et al. 2020, "Narrative transitions in data videos", arXiv 2009.05233 (preprint): 3,500 clips from 284 data
  videos; transitions connect charts to context.
- Mahbub et al. 2026, "DATAREEL", arXiv 2604.25220 (preprint): automated data-reel generators often produce static
  charts, subtitle-animation desync and unstable layouts.
- Ancker, Benda & Zikmund-Fisher 2024, JAMIA, doi 10.1093/jamia/ocae123: weak evidence that animation beats static
  graphics for comprehension of probabilities. Animation is for attention, not proof.

## What we change (each finding becomes a build decision or a test)
1. Flourish keeps video on Enterprise; Datawrapper has none. **Our core is in-browser MP4 export on every tier**, free
   with a watermark, so the buyer sees the real output before paying. Test: export pipeline unit tests + Playwright export.
2. VIDIO caps 40 names x 60 periods and 3-15 bars; we cap at **60 names x 200 periods, 3-15 visible bars**, with a clear
   message past the cap. Test: validation caps.
3. Vidio/Alien Art offer 9:16, 1:1, 16:9; **all three here**, plus 720p free / 1080p and 4K paid (Alien Art's split).
4. Alien Art imports CSV/Excel/Wikipedia; VIDIO takes public Google Sheets. **We take paste, CSV, XLSX, a published
   Google Sheet (live, re-fetchable) and two live public sources (World Bank, Our World in Data)** through an allowlisted,
   cached proxy, with the source line burned into the video. Tests: proxy allowlist, World Bank and OWID parsers.
5. Heer & Robertson / Gemini: **staged, eased transitions** (rank swaps glide, values tween with ease-in-out, no jumps).
   Test: interpolation maths (monotone between periods, ranks swap continuously).
6. Robertson 2008 + Hu 2024: animation is weak for analysis, so **every video ends on a held final frame with the
   leader and change called out**, the period label is large, and line charts **keep their trail** (history visible).
   Test: last frame holds; line trail drawn.
7. DATAREEL: generators drift into subtitle desync and unstable layouts. **Subtitles are timed to scene time from one
   clock, and the axis max eases** (no jumpy rescale). Tests: subtitle timing, axis easing.
8. Amini 2015: non-linear authoring. **Scenes timeline you can reorder, go back to data at any time, undo/redo and
   autosave** (IndexedDB). Tests: undo/redo stack, autosave round trip.
9. Ancker 2024: no claims that animation "explains" data. Copy promises attention, not comprehension.
10. Demand evidence is moderate (one specialist ~$1.6K MRR). **Pricing proposal stays low and one-time** (no account,
   no subscription to run), see spec. Akhil decides.
