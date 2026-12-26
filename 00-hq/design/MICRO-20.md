# Kalpa micro-interactions: 20 small interactions (standard)

**Status: Kalpa standard from 23 Dec 2026** (Akhil's rule, 22 Dec 2026: "if we put some as standard it must be standard all the
times to all the products"; reel checklists he sends become standards). Source: the "20 Micro-interactions" overview by
@davidm_ai (Facebook reel, screenshot sent by Akhil 23 Dec 2026). The names are from the reel; every rule and line of code
here is written fresh for Kalpa. The reel's own source code is behind a comment gate and was not used.

**The kit:** `00-hq/design/micro.css` + `micro.js` (no library, no network), next to `motion.css`/`motion.js` (MOTION-20.md)
and `tap.css`/`tap.js`. Try it: `00-hq/design/micro-demo.html` (internal, `noindex`). Static test: `python3 00-hq/design/test_micro.py`.

## Rules for every Kalpa product
- Opt-in: nothing changes unless a page adds a `kl-i-*` class or `data-kl-*` hook. Loading the kit changes no existing page.
- White design and tokens.css colours only; transform + opacity only; the motion.css timing tokens (140 / 240 / 380 ms).
- Every gesture has a plain way too: swipe rows keep a real Delete button (Tab reaches it), slide-to-confirm is a native range
  input (arrow keys, End), accordions are native `<details>`. Every control is 44 px or more.
- Nothing destructive happens at once: delete shows the undo countdown first and only acts when it ends (UX pattern
  "destructive-action protection"). Payment confirms once only (slide locks after the first confirm).
- Reduced motion: every movement becomes an instant change; flicker, ring and the countdown bar stop (the number still counts).
  Forced colours keep every state visible.
- Security: no `innerHTML`, no inline scripts or style attributes (works under a strict CSP), passive listeners.

## The 20
| # | Interaction | Kalpa status | Kit hook or reason | Use it for (Kalpa) |
|---|---|---|---|---|
| 1 | Accordion | kit | `details.kl-i-acc` (same `name` = one open at a time) | FAQs on kit, add-on and app sales pages |
| 2 | Bell ring | kit | `.kl-i-bell` + `KlMicro.ring(el, count)` | owner alerts in BotBhai inbox, CEO Room |
| 3 | Liquid tabs | existing | the home page product tabs (`ptab-*`) already slide; no new code | product switchers |
| 4 | Dynamic island | not relevant | a phone-OS pattern; on the web a toast (8) does the job | – |
| 5 | Velocity slider | not relevant | no product sets a value by fling; a plain range input is clearer | – |
| 6 | Voice record | later | no Kalpa product takes voice yet; build when BotBhai voice notes are planned | BotBhai voice notes |
| 7 | Reaction pick | existing | motion kit row 18 (like button) covers what we need | saving a deal or a note |
| 8 | Toast stack | kit | `KlMicro.undo()` stacks up to 3; plain toasts are motion kit row 17 | confirmations |
| 9 | Pull to refresh | not relevant | browsers already do it; we never hijack the page scroll | – |
| 10 | Drag to reorder | later | needs a keyboard way (move up/down buttons) first | ordering topics in the kit planner |
| 11 | Pattern unlock | never | a weak lock; Kalpa sign-ins follow the engineering checks (auth rows) | – |
| 12 | Undo countdown | kit | `KlMicro.undo(msg, {commit, undo, ms})` | deleting notes, tabs, rows, cancelling a schedule |
| 13 | Slide to confirm | kit | `.kl-i-slide[data-kl-slide]` around an `input[type=range]`; fires `kl:confirm` once | confirming a paid order before the payment window opens |
| 14 | Typing bubble | existing | BotBhai chat dots + motion kit row 14 ("Thinking…") | chat replies |
| 15 | Tilt card | existing | motion kit row 1 (`data-kl-tilt`) | product cards |
| 16 | Long-press menu | not relevant | hidden gestures are hard to find; use a visible menu (motion kit row 16) | – |
| 17 | Battery charge | existing | progress bars in the kit tracker and CEO Room; a native `<progress>` is enough | syllabus progress |
| 18 | Streak flame | kit | `.kl-i-streak` + `.kl-i-days` + `KlMicro.streak(el, n)` | exam kit planner study streak |
| 19 | Command palette | later | useful only in owner tools (CEO Room); not on customer pages | CEO Room search |
| 20 | Swipe to delete | kit | `li.kl-i-swipe[data-kl-swipe]` + `.kl-i-row` + `button.kl-i-del`; fires `kl:delete` | phone lists: saved tabs, notes, inbox rows |

## Check for a UI (that world's `design/ux-check.md`)
A page needs none of the 20 to pass. The rule: any of these interactions it has comes from this kit (or the motion kit),
keeps its plain way (button or key), uses undo before deleting, and stands still under reduced motion.

## Where it is used
- Built and tested on the demo page only (23 Dec 2026). Next candidates, each its own change with the 390 px tap test:
  undo countdown + swipe to delete in Tab Lifeboat's saved sessions, streak flame in the exam kit planner, accordions on
  the kit and add-on FAQs, slide to confirm before the kit checkout opens the payment window.
