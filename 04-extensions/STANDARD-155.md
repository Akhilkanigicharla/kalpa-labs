# Tab Lifeboat against the 155 UI rules (25 Dec 2026)

Score sheet: "UI score and idle agents 25 Dec 2026.xlsx" (18 misses for Tab Lifeboat). Checked on the built extension
(`src/.output/chrome-mv3`) at 390 px and 1280 px, light and dark, with `00-hq/design/kui/slopcheck.py` and the
extension's own browser tests in real Chrome.

| Rule | Was | Now |
|---|---|---|
| 45 Lines too long | options notes ~95 letters a line | paragraphs 70ch, small notes 58ch (about 75 letters) |
| 48 One word alone | three paragraphs | `text-wrap: pretty` on paragraphs and list items |
| 50 Text under a layer | the `/` key hint sat under the search box | the hint is a label for the box, drawn on top |
| 57 Same words in a card | "Add and open" six times | buttons say "Add" and "Open here"; the screen-reader name still says which pack |
| 61 Sizes off the scale | 19, 15, 11, 17, 28 px | 20, 16, 12, 18, 30 px |
| 63 Too many corners | 5 sizes | 4 (8, 12, 18 px and round) |
| 81, 147 Phone fields | 13-14 px fields, a 21 px tap target | every field 16 px, every tap target 44 px |
| 102 Number pop-in | none | saved-session and tab counts count up (popup and settings) |
| 104 Confetti | none | once, on the payment-complete page when Pro is really on |
| 110 Error shake | none | the payment-ID box shakes when it is empty or refused; the written message stays |
| 112 Skeleton and reveal | "Loading…" text | three grey rows, then the list fades in |
| 120 Checkbox tick | plain boxes | the 8 settings ticks draw their check (motion kit `.kl-m-box`) |

Rules that do not fit this product, with the reason:
- 123 Liquid tabs: the extension has no product switcher. Its one switch (All tabs / This window / Selected) already
  moves its highlight with a short transition.
- 130 Drag to reorder: saved sessions are ordered by time and pins; there is no manual order to drag.
- 133 Slide to confirm: it confirms a paid order before a payment window. Buying opens the Kalpa site checkout, and Pro
  is not on sale yet; it comes with that checkout.
- 137 Battery charge: for progress (kit tracker, CEO Room). Tab Lifeboat shows no progress towards a total.
- 140 Swipe to delete: a phone-list gesture. The extension runs in a desktop browser's popup; delete has an Undo toast.
- The page checker's "script error" on every page is the missing Chrome API outside the extension; the same pages pass
  in real Chrome in `tests/e2e/save-restore.e2e.mjs` and `screens.e2e.mjs`.
