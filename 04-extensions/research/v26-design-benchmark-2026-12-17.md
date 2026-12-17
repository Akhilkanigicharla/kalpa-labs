# Tab Lifeboat 2.6 design benchmark (17 Dec 2026)

Why: Akhil, 17 Dec 2026: "Ui is shit … beat in the world class". Read-only research of Linear, Raycast, Arc, Things 3,
Superhuman, Toby, Workona, OneTab and Session Buddy, plus Chrome, W3C, NN/g and Material 3 guidance. Values marked
(3rd-party) come from blakecrosley.com reconstructions, not official specs. Contrast ratios computed with a script.

## What the best products share
- One neutral base and one accent; structure "felt, not seen" (fewer borders, dimmer navigation). linear.app/now/how-we-redesigned-the-linear-ui, linear.app/now/behind-the-latest-design-refresh
- Inter / Inter Display; 13px base, 11–20px scale (3rd-party). Hierarchy by weight more than size (Things, macstories.net).
- One icon set, one stroke; larger leading icons in lists. raycast.com/blog/a-fresh-look-and-feel; lucide.dev (ISC, 24px grid, 2px stroke)
- Keyboard first with shortcuts shown on screen (Raycast action bar, Superhuman command palette). blog.superhuman.com/how-to-build-a-remarkable-command-palette
- Under 100 ms per interaction; little motion. blog.superhuman.com/superhuman-is-built-for-speed
- Motion: 100/150/220 ms; M3 easing cubic-bezier(0.2,0,0,1), enter (0.05,0.7,0.1,1), exit (0.3,0,0.8,0.15).
- Loading: nothing under 1 s; skeleton that mirrors the layout for 2–10 s; cached data first. nngroup.com/articles/skeleton-screens, developers.raycast.com/information/best-practices
- Popups: 800×600 max; fixed body width; Toby reviewers dislike wide 260px cards (dense rows win); OneTab's flat unsearchable list is the thing to avoid.
- Focus: 2px ring, 2px offset (WCAG 2.4.13); input borders ≥ 3:1 (1.4.11). Windows ClearType: no weights under 400, body ≥ 13px, serifs only ≥ 20px.

## Two directions (drawn in design/directions/render.mjs, screenshots on the shots/tab-lifeboat branch)
- **Harbor**: Inter + Geist Mono; neutral #FAFAF9 / #111113 with one blue (#3451D1 light, #8EA2FF dark); 36px rows, 8px radii; sidebar layout on the full page; flat list with an accent bar on the open session.
- **Lantern**: Fraunces (display ≥ 17px) + Figtree; cream #F6F1E7 / plum #7A3F5E kept and refined; 40px rows as paper cards, 10–14px radii; a "Your tabs are safe" card on top of the popup; top tabs on the full page; Rozha One retired (poor under ClearType).
- Both: Lucide icons, 4px spacing scale, date-grouped sessions, autofocused search with "/" and Ctrl K, footer action bar with shortcut hints, renewal wording on every timed price card, no "Most popular" badge (no data to back it).

## Ten cheap-looking popup mistakes to avoid
Size jumping while loading; spinners for sub-second waits; several accents plus gradients; borders around everything;
mixed icon sets; flat lists with no search or dates; hidden shortcuts; thin or decorative small fonts on Windows;
low-contrast grey meta text and no focus ring; wide padded cards that waste a 380px popup.

Not covered: Notion's own design writing; Arc's official docs.
