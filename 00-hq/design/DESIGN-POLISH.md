# Design polish: 17 checks before anything is published

Source: Akhil's reel "17 Design Polish Tips to Give Claude (Before you publish)" (Charles Liu), shared 17 Dec 2026 with
"add this as a standard going forward". Part of the Kalpa standard (root `CLAUDE.md` rule 6), next to `DESIGN-SYSTEM.md`,
`UX-PATTERNS.md` (20), `SEO-CHECKS.md` (20) and `ENGINEERING-CHECKS.md` (123).

**Machine rows:** `node 00-hq/design/polishcheck.mjs` (FAIL rows fail the Kalpa quality check; WARN rows are prompts to look).
Tests: `node 00-hq/design/polishcheck.test.mjs`. Waive one line with a comment holding `polish: ok <reason>`.
**Manual rows:** look at the page at 390 px in light and dark (rule 5's tap test) before ticking; write the result in that
world's `design/ux-check.md` under a "Design polish" heading.

| # | Tip | Kalpa rule | Check |
|---|---|---|---|
| 1 | Fewer alignment lines | every block in a section starts on the same left edge (heading, text, button, image); count the edges in a screenshot and remove any that only one element uses | manual |
| 2 | Meta tags + preview image | every public page has a title, description and a 1200 x 630 `og:image`, so a WhatsApp share shows a card, not a bare link | WARN `preview-image` + `test_seo.py` (SEO-CHECKS 4-6) |
| 3 | 24 fps or more | motion uses CSS transitions or `requestAnimationFrame`; nothing animates by `setInterval` slower than 24 frames a second; `prefers-reduced-motion` turns it off; things move with `transform` and `opacity`, never by changing width, height, position, margin or padding (GreenSock's gsap-performance skill, 24 Dec 2026) | WARN `low-fps`, FAIL `layout-motion` |
| 4 | All shades the same hue | a page's tints, borders and shadows are shades of its one world colour (`--lN`), not new hues | manual (+ vibecheck colour rules) |
| 5 | Buttons on one line | a button label never wraps to two lines at 390 px; shorten the words instead of shrinking the text | manual (tap sweep screenshot) |
| 6 | Eased gradients | gradients get extra colour stops or `color-mix` steps so they fade smoothly, with no hard band in the middle | manual |
| 7 | Slashed zeros in code | `code`, `pre`, `kbd` text sets `font-variant-numeric: slashed-zero` so 0 and O never mix in IDs and codes (not on prices) | WARN `slashed-zero` |
| 8 | Fade overlaps as a group | when stacked things fade in or out, fade their shared parent, not each child, so the overlap never flashes darker | manual |
| 9 | Highlights stick out | one accent per screen, on the action that matters most; everything else stays quiet | manual |
| 10 | Use the design system | tokens, fonts and components from `00-hq/design/` only (rule 6) | `vibecheck.mjs` + review |
| 11 | Keep the focus ring | never remove the focus outline without a `:focus-visible` ring in its place; keyboard and switch users must see where they are | FAIL `focus-ring` |
| 12 | Nothing scrolls sideways | the page never scrolls left-right at 390 px; wide tables and drawings scroll inside their own box; no `width: 100vw` | FAIL `sideways` + tap sweep |
| 13 | No thin small text | weights 100-300 only at 14 px and above; small text stays 400+ | FAIL `thin-small-text` |
| 14 | Urgency in words | a warning, deadline or error says it in words ("Pay by Friday 5 PM", "Payment not received"), never by red colour or an icon alone | manual (+ UX-PATTERNS error rows) |
| 15 | Full screens in svh | full-height screens use `100svh` (or `dvh`) after the `100vh` fallback, so phone address bars don't hide the bottom button | FAIL `vh-not-svh` |
| 16 | Tint shadows on colour | a shadow on a coloured background is a darker shade of that colour, not grey or black | manual |
| 17 | Hang the quote marks | pull quotes use `hanging-punctuation: first` (with a small negative `text-indent` fallback) so every line of text starts on one edge | WARN `hang-quotes` |

Status on 17 Dec 2026 (first run, 13 customer UIs): 2 FAIL found and fixed (two `100vh` full screens: the BotBhai embed and
the Tab Lifeboat options page); 2 false alarms on wide tables inside their own scroll box made the sideways rule sharper; slashed zeros added to BotBhai and Tab Lifeboat code text, a preview card added to Bhasha Kids
(Jyotish's page bans every remote URL by design, so its card goes on its future landing page). Details: `00-hq/audit/reel-checklists-2026-12-17.md`.

Second pass on 17 Dec 2026 (Akhil asked "what about the UI things in the screenshots"), live pages looked at in a 500 px
browser plus a code read of every customer UI:
- Tip 9 + 12: on phones the home page's sticky bottom bar (gold chat button + pilot button) sat over the signup form's Send
  button and added a second gold highlight next to the price cards' own buttons; it now slides away while the price cards
  or the form are on screen (`00-hq/site/app.js`, `index.html`).
- Tip 5 + 10: kit shop pages showed system fonts (Anek Latin and Rozha One were never loaded) and the two-column kit cards
  wrapped their Buy buttons onto two lines; fonts now load from `kits/fonts/` and cards stack below 600 px
  (`03-kits/shop/build_shop.py`, rebuilt into `00-hq/site/kits/`).
- Tip 6: the home page's two smooth gradients (sky fade, hero glow) got extra colour stops.
- Tip 16: black and grey shadows in BotBhai's inbox bubbles, website widget and dashboard tab bar are now tinted from the
  page colour (`01-botbhai/botbhai/web/`). The kit print manuals keep theirs (PDF art, not a screen).
- Home contact select: the BotBhai option text was cut off at 390 px; shortened to "BotBhai free pilot for my business".
- Tips 1, 4, 8, 14, 17 met already (no pull quotes anywhere; urgency is in words, e.g. kit dates say "NOT ANNOUNCED").


Third pass on 17 Dec 2026 (Akhil asked for the same UI fixes on BotBhai and Tab Lifeboat):
- BotBhai add-on pages (`00-hq/site/botbhai/add-ons/`, made by `01-botbhai/botbhai/tools/addon_pages.py`) and the
  BotBhai 404 page named Kalpa's fonts but never loaded them; both now load them (tip 10).
- BotBhai "How a booking works" figure: its glow and its red, green and blue lines now use BotBhai's own colours
  (hero green, bad, ok, gold) instead of black and stock red/green/blue (tips 4, 16).
- BotBhai owner pages (dashboard, inbox, billing, onboard, admin) and the offer page, plus the Tab Lifeboat popup: while
  a toast shows, the page gets room at the bottom so the toast never sits over the last button (tips 9, 12).
- Tab Lifeboat popup: the toast shadow and the dark-mode shadow are tinted green instead of black (tip 16).
- Tab Lifeboat switch pages: "Add Tab Lifeboat to Chrome, free" shortened to "Add to Chrome, free" so it stays on one
  line at 390 px (tip 5).
- Already met in both: smooth gradients (only dot and stripe patterns, no long fades), svh full screens, design tokens
  and fonts on every other page.
