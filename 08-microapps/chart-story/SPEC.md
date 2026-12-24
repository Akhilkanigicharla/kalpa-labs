# Chart Story web app: product spec (23 Dec 2026)

Research behind each decision: `research/chart-story-research-2026-12-23.md` ("What we change" 1-10).

## What a paying buyer gets
A browser app at `https://kalpalabs.dpdns.org/chart-story/` that turns a table of numbers into a short animated chart
video (MP4) for reels, Shorts and YouTube: bar chart races, self-drawing line charts, rising columns and text cards,
with word-by-word subtitles in English, Telugu or Hindi and Indian (12,34,567 · lakh · crore) or Western number formats.
No account, no upload of their data to us: the video is drawn and encoded on their own device.

| | Free | Pro (one payment, this browser) |
|---|---|---|
| Chart types | race, line, rising columns, number cards | same |
| Length | first 10 s of the video | full length (up to 3 min) |
| Size | 720p | 1080p and 4K (2160p) |
| Watermark | "Made with Chart Story" corner mark | none |
| Licence | personal use | commercial use (client work, ads, monetised channels) |
| Bonus | | the Chart Story skill for Claude (zip) |

Pro is unlocked by the existing Kalpa app checkout (`/apps/pay/chartstory-pro-in/` Razorpay, `/apps/pay/chartstory-pro-intl/`
PayPal): the server signs `kalpa-unlock:chartstory-pro`, the app asks `POST /apps/api/unlock` whether it is real and
unrefunded before any Pro export, and "Restore with payment ID" uses `POST /apps/api/restore`. The skill zip comes from
`POST /chart-story/api/skill` with the signed unlock (reads the same `chart:zip` blob Map Story's download uses).

**Proposed prices (Akhil decides; catalog items stay `on_sale: false`):** Pro lifetime ₹999 in India, $19 abroad.
Reasoning: VIDIO $8/month, Datawrapper $21/month (static only), Alien Art ~$1.6K MRR as the only revenue signal; a
one-time price below two months of the cheapest subscription, no account to manage. The old skill-only items
(`chartstory-in` ₹299, `chartstory-intl` $9) are unchanged.

## Real-time integrations
1. **Live preview** redraws on every edit (debounced 150 ms for typing, instant for pickers) on the same canvas code the
   exporter uses, so what they see is what they get.
2. **Live data sources** through `GET /chart-story/api/data` (Netlify function `cs-data.mjs`, logic in `_chartdata/`):
   - World Bank indicators (`src=wb&ind=SP.POP.TOTL&c=IND;CHN&from=1990&to=2023`), CC BY 4.0.
   - Our World in Data grapher CSV (`src=owid&slug=life-expectancy&c=IND~CHN`), CC BY 4.0.
   - A published Google Sheet (`src=sheet&id=2PACX-...&gid=0`), refreshable with one tap ("Refresh from sheet").
   The server builds every upstream URL itself from validated parts (no URL is passed through), allows only those three
   hosts (+ Google's `*.googleusercontent.com` redirect for sheets), caps responses at 2 MB, times out at 8 s, caches
   (in memory and Netlify CDN: 1 h for World Bank / OWID, 60 s for sheets) and limits each visitor to 30 calls a minute.
   The browser's CSP stays `connect-src 'self'`. The source line ("Source: World Bank, CC BY 4.0") is burned into the video.
3. **Autosave** to IndexedDB after every change ("Saved" shown), restored on the next visit; undo/redo (Ctrl/⌘+Z,
   Ctrl/⌘+Shift+Z, buttons) for 100 steps.
4. **Export progress** with frames done, time left and Cancel; the page keeps working.
5. **Server-verified unlock** before a Pro export and on load.

## Screens and states (one page, four tabs; bottom bar on phone, side tabs from 760 px)
- **Preview** (sticky top): canvas in the chosen aspect, play/pause, scrubber, time. States: empty (example prompt),
  playing, paused, error ("This frame could not be drawn: <why>").
- **Data**: paste box, file picker (CSV, TSV, XLSX; 2 MB cap), "Live data" sheet (World Bank, OWID, Google Sheet with
  examples), the grid editor (names x periods, paginated 8 periods at a time on phone), issues list with one-tap fixes:
  missing values (fill between / carry forward / zero), negative values in a race (use absolute / drop row), duplicate
  names (merge by sum / keep first), numbers written as text (`1,23,456`, `12%`, `$3.4M` are read), periods out of order
  (sort), over the caps (60 names, 200 periods). Skeleton while a file or live source loads.
- **Design**: chart type, title, subtitle, source line, number format (Indian / Western / plain / short / short Indian,
  prefix, suffix, decimals), bars shown (3-15), colours (Kalpa palette or one brand colour), aspect (9:16, 1:1, 16:9),
  light or dark video, language of the subtitles.
- **Scenes**: ordered list (title card, chart, closing card), each with duration and caption; add, duplicate, reorder
  (buttons, not drag only), delete with undo. Total length shown.
- **Export**: size (720p free; 1080p, 4K Pro), MP4 (WebCodecs H.264) or WebM fallback, progress, cancel, download,
  share (Web Share with files where the phone supports it), Pro box (what Pro gives, price by region, Pay, Restore).
- Errors everywhere say what happened, that their work is safe (autosaved), and offer Retry.

## Limits and validation
60 names x 200 periods, 2 MB file, 3 min video, 15 bars, 120-character title, 300-character caption. Text is never
inserted as HTML. Hostile input (formula cells `=cmd`, very long names, emoji, RTL marks) is shown as text, trimmed and
capped; exported CSV escapes formula starts.

## Admin needs
None in the app (no accounts, no server data). Sales and refunds are in the existing app checkout logs and Razorpay /
PayPal dashboards; a refund ends the unlock at the next check.

## Delivery and licence check
Pro is delivered instantly by the pay page's signed unlock; the licence text (personal vs commercial) is on the page
and in the skill zip's LICENSE.md. Support: hustlerlobo29@gmail.com. No street address, no code repository link.

## Build notes (24 Dec 2026)
- Number cards: the top names (up to 6) at one period, each card pops in, its number counts up and the change since the
  first period shows with an arrow (colour is never the only cue).
- Step tabs stick under the header on phones (a fixed bottom bar would sit under Netlify's free-plan badge, which the
  site's tap sweep models).
- A live-data preset replaces only an empty, example or preset title; a title the buyer typed is kept.
- "Delete my saved project" (FAQ) clears the project and Sheet link from this browser; a Pro unlock is kept.
- Held off the live site and off sale until Akhil's go (README, "Going live").
