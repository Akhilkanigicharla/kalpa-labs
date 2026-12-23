# Kalpa motion: 20 small transitions (proposed standard)

**Status: proposed, 22 Dec 2026.** Akhil said yes to using it on the pages below; joining the Kalpa standard in CLAUDE.md rule 6 still waits on his word.
Source: Charles Liu's reel "20 High Craft Transitions AI Won't Do Unless You Ask" (Facebook, shared by Akhil 22 Dec 2026).
The list of names is from the reel; every rule and line of code here is written fresh for Kalpa (no code was copied).

**The kit:** `00-hq/design/motion.css` + `motion.js` (no library, no network, under 4 KB each gzipped), next to `tap.css` + `tap.js`.
Try it: `00-hq/design/motion-demo.html` (internal, `noindex`). Tests: `python3 00-hq/design/test_motion.py` (static, CI design job)
and `python 00-hq/design/test_motion_feel.py` (Playwright, 390 px, light + dark + reduced motion, CI tap job).

## How it fits the design system
- Opt-in: nothing moves unless a page adds a `kl-m-*` class or `data-kl-*` attribute. Loading the kit changes no existing page.
- tokens.css colours only; transform + opacity only, so no layout shift; 140 / 240 / 380 ms with one ease (`--kl-m-*`).
- DESIGN.md still holds: one rise-in on view change, confetti only on a real win (quest complete, payment done).
- Touch first: hover effects also answer `:focus-visible` and a tap; 3D tilt runs for a mouse or pen only; every control stays 44 px+.
- Reduced motion: every movement becomes an instant state change; confetti, shimmer and tilt switch off. Forced colours hide confetti.
- Accessibility: motion is never the only sign. An error shake comes with `aria-invalid` + a text message; a count-up sets `aria-label`
  to the final number; toasts sit in one polite `role=status` region with a 44 px close button; the native checkbox stays.
- Security: no `innerHTML`, no inline script or style attributes (works under the strict CSP), passive listeners only.

## The 20
| # | Transition | Kit hook | Use it for (Kalpa) | Skip it when |
|---|---|---|---|---|
| 1 | 3D tilt | `data-kl-tilt` | product cards on a sales page (kit covers, Tab Lifeboat) | phones (auto off), long lists |
| 2 | Number pop-in | `data-kl-count="1250"` or `KlMotion.count()` | savings, scores, kit counts, dashboard totals | money a customer must read exactly mid-change (show final at once) |
| 3 | Text state swap | `.kl-m-swap` + `KlMotion.swap()` | Copy → Copied, Pay → Paid, Save → Saved | the label is the only status (also announce it) |
| 4 | Confetti burst | `KlMotion.confetti(el)` | payment done, quest complete, kit unlocked | anything routine; never twice in a minute |
| 5 | Plus reveal | `.kl-m-plus` + `data-kl-plus` | a floating "+" with 2-4 quick actions in apps | public pages (a plain button row is clearer) |
| 6 | Icon swap | `.kl-m-icon-swap` in an `aria-pressed` button | mute, show/hide password, play/pause, theme toggle | icons that change meaning without a label |
| 7 | Success check | `svg.kl-m-check` + `KlMotion.check()` | form sent, order saved, link copied | errors (use 10) |
| 8 | Avatar group hover | `.kl-m-avatars` (+ `data-kl-open` for tap) | team pages, "who's on this job" in BotBhai/JobCard | single avatars |
| 9 | Card stack hover | `.kl-m-stack` (+ `data-kl-open`) | plan tiers, saved notes, deal bundles | content people must read side by side |
| 10 | Error state shake | `KlMotion.shake(field)` | a bad email, an empty required field, a wrong coupon code | as the only error sign |
| 11 | Input clear with dissolve | `data-kl-clear="#id"` or `KlMotion.clear()` | search boxes, chat input, QR text box | password fields |
| 12 | Skeleton loader and reveal | `.kl-m-skel` + `KlMotion.reveal(box)` | any list or card that loads (UX-PATTERNS #2) | content already in the HTML |
| 13 | Text reveal | `data-kl-reveal` on one heading | the hero line, once per page | body text, more than one per view |
| 14 | Shimmer text | `.kl-m-shimmer-text` | "Thinking…" in BotBhai chat, "Saving…" | finished text (it must stop) |
| 15 | Organic shimmer | `.kl-m-skel.kl-m-organic` | image and photo placeholders (Photo Studio, Map Story) | text rows (use 12) |
| 16 | Dropdown menu morph | `details.kl-m-menu` | sort/filter menus, language picker | navigation menus with many items |
| 17 | Toast open/close | `KlMotion.toast('Saved')` | short confirmations that need no action | errors that need a fix (show them next to the field) |
| 18 | Like button | `.kl-m-like` + `data-kl-like` | save a deal, favourite a kit note | anything that costs money |
| 19 | Learn more hover | `a.kl-m-more` | "Learn more" / "See plans" links | buttons (they already press in via tap.js) |
| 20 | Checkbox check | `.kl-m-box` (native input + SVG tick), `.kl-m-checkbox` row | consent boxes, notify-me, to-do lists | the legal-consent box keeps its full text label next to it |

## Check for a UI (fill in that world's `design/ux-check.md` next to the 20 UX patterns)
Each row used: ✅ done (hook named), ➖ not relevant (why), ❌ missing (roadmap id). A page needs none of the 20 to pass;
the rule is that any motion it has comes from this kit, honours reduced motion and never hides a state behind animation.

## Where it is used (Akhil, 22 Dec 2026: "Add it to those pages")
- BotBhai web chat (`01-botbhai/botbhai/web`): the reply bubble shows the dots plus a shimmering "Thinking…" (14); the message-card
  pictures show organic loading shapes until each picture arrives (15).
- Kit checkout (`_kits/pay-core.mjs`) and app checkout incl. Map Story (`_apps/pay-core.mjs`): the consent box draws its tick (20);
  after a payment is confirmed the paid amount counts up (2) and one confetti burst plays (4). A restored or reloaded
  payment shows the same screen with no count-up or confetti.
- Copies served at `/motion.css` + `/motion.js` (00-hq/site) and in BotBhai `web/` (build.py ships them); `test_motion.py --sync` refreshes them.
- Next candidates (not done): 17 for copy/save confirmations, 12 for lists that load.
