# Grove kit: ten moving page parts

Akhil, 24 Dec 2026, about React Bits and 21st.dev: "you need to work out and make it or find a way those very useful".
This is our own set with the same kinds of effect, in the white design with the leaves and branches: `grove.css` and
`grove.js` here, copied to the site by `python3 00-hq/design/test_grove.py --sync`. Try every part in `grove-demo.html`.

| # | Part | Hook | Use it for | Live on |
|---|---|---|---|---|
| 1 | Drifting leaves | `data-kl-leaves` | the opening of a page; they fall once, for under 5 seconds | kit pages |
| 2 | Growing branch | `kl-g-branch` | the space between two sections | home |
| 3 | Turning phrase | `data-kl-turn` | one phrase in a headline with 2 or 3 honest versions | home |
| 4 | Edge light | `kl-g-light` | a price card or order card, when touched or focused | home, kit pages, checkout |
| 5 | Sliding pick | `kl-g-pick` | a language switch or 2 to 4 choices | home |
| 6 | Swipe gallery | `kl-g-gallery` | real screens or photos of the product | kit pages |
| 7 | Before and after | `kl-g-compare` | photo or design changes | demo only |
| 8 | Buy bar | `data-kl-buybar` | phones, once the price card has scrolled away | kit pages |
| 9 | Checkout steps | `kl-g-steps` | two to four steps, with `KlGrove.step(list, n)` | checkout |
| 10 | Moving strip | `kl-g-strip` | short phrases; it comes with a pause button | demo only |

## Rules
- Pick one or two parts for a screen. A part that hides something a buyer needs is the wrong part.
- Every part reads without the script, by keyboard and by screen reader. Buttons are 44 px or more.
- Moves use transform and opacity, plus the stroke of the branch and the ticks. Nothing loops without a pause button.
- `prefers-reduced-motion` shows the finished state at once. Data saver gets no leaves.
- Pictures in the gallery are real screens, and say so when the numbers in them are samples.
- The whole kit stays under 4 KB for each file, gzipped, with no library and nothing loaded from another site.
- Look here, then in `MOTION-20.md` for small button and form motions, before writing a new effect.

## Using other people's components
Checked at the source on 24 Dec 2026: the licence file of React Bits, and the terms and help pages of 21st.dev.

| Source | Inside a website or app we sell | Selling or sharing the parts themselves |
|---|---|---|
| React Bits (MIT with the Commons Clause) | Allowed, for any purpose, with its notice kept in the code | Not allowed, alone, in a bundle or as a port. So never in the agent template, a code pack or this kit |
| 21st.dev | Each part has its own licence, shown on its page. Take an MIT one from its original project, with its notice | Not allowed for anything copied from the site itself. Never its previews, pictures or videos |

- A React Bits part needs React, so it suits an app that already uses React. Our plain pages use this kit instead.
- When one is used: put it in that product only, keep the notice, and add a row to that product's `THIRD_PARTY.md`.
- This kit was written from the table above without opening their component code, so it owes them nothing.
