# Kalpa QR against the 155 UI rules (25 Dec 2026)

Akhil, 25 Dec 2026: "Use 155 rule as standard as build every product". Rules: `/mnt/project-files/standards/ui-155-2026-12-25.md`
(Impeccable 63, UX patterns 20, motion 20, micro-interactions 20, design polish 17, forms 15). The shared score sheet of 25 Dec
listed 12 misses for Kalpa QR (70 pass). Checked again on a 390 px phone in Chromium after the fixes below.

| Rule (sheet no.) | Before | Now |
|---|---|---|
| 34 Broken picture | two empty `<img>` (the code and the shop stand) before anything was made | the pictures are made with the code, so no empty image is ever on the page |
| 48 One word alone on the last line | stand text, dashboard intro | `text-wrap: pretty` on paragraphs |
| 60 Font outside our system | Rozha One, Anek Latin/Telugu/Devanagari | IBM Plex Sans + Noto Sans Telugu/Devanagari (Kalpa type, same files as 00-hq/design/kui) |
| 61 Size outside our scale | 34, 22, 17, 15 px | 36, 24, 18, 16 px |
| 63 Too many corner styles | 5 (10, 12, 14, 18 px, round) | 4 (8, 12, 18 px, round), all from the tokens |
| 102 Number pop-in | scan total appeared at once | counts up to the total (screen readers get the number at once) |
| 107 Success check | none | a tick draws beside "Your QR code" when it is made |
| 110 Error shake | message only | the field to fix shakes, is marked invalid and gets the focus, beside the message in words |
| 111 Input clear | none | a 44 px clear button in the link and text boxes (Telugu and Hindi labels) |
| 66 Command palette, 76 Keyboard shortcuts | – | not used: the list itself says these are for desktop tools, not phone-first pages |
| 133 Slide to confirm | – | not used here: QR Pro pays on the shared pay page, where the rule applies |

Impeccable score on every page (index, dashboard, privacy, 404): 100 of 100 (was 88 to 94). Unit 24/24, worker 63/63 and the
three real-browser suites pass. The slop check scans this app in CI and the motion kit copy is kept in sync by `test_motion.py`.

## The 69 eye rules, judged on phone pictures (25 Dec 2026)

Judged by Claude on 390 px pictures of the first screen, the result screen and the live guide or dashboard. The standard asks for a reviewer from another model family; none was available in this session, so a second look by one is still owed.

69 of 69 judged (25 Dec, 03:45 UTC): 29 pass, 39 do not apply (reason given), 1 miss (132 undo countdown).

| No. | Rule | Result | Why |
|---|---|---|---|
| 64 | Optimistic UI | pass | the code redraws at once when a look or colour is tapped |
| 65 | Skeleton loaders | pass | the Pro dashboard list shows three grey shimmer rows while codes load (src/dyn/ui.js skeleton); re-checked 25 Dec |
| 66 | Command palette | n/a | the rule says not for phone-first screens |
| 68 | Loading and empty states | pass | 'No codes yet. Make your first one above.' |
| 69 | Autosave | pass | your design is kept on this phone |
| 70 | Debouncing | pass | the code redraws 120 ms after you stop changing the design |
| 71 | Throttling | pass | one code per tap |
| 72 | Smart form validation | pass | plain message beside the field, in the user's language, field shakes |
| 73 | Bulk actions | n/a | no lists to act on in bulk |
| 74 | Data table | n/a | no tables |
| 75 | Advanced filtering | n/a | nothing to filter |
| 76 | Keyboard shortcuts | n/a | phone tool; the rule is for desktop apps |
| 77 | Tier indicators | pass | Pro features labelled on the dashboard |
| 78 | Onboarding capture | n/a | no sign-up |
| 79 | Referral pages | n/a | not live yet; the rule says only once live |
| 82 | Destructive action protection | pass | deleting a code asks first in a dialog; deleting the account needs DELETE typed |
| 83 | Graceful error recovery | pass | 'Try again' on dashboard errors |
| 84 | Fewer alignment lines | pass | one left edge per card |
| 87 | Shades of one hue | pass | one green with neutral greys |
| 89 | Eased gradients | pass | no gradients |
| 91 | Fade overlaps as a group | pass | only the cards fade in |
| 92 | Highlights stick out | pass | one green button per card |
| 93 | Use the design system | pass | Kalpa type and tokens |
| 97 | Urgency in words | pass | errors say what to fill in |
| 99 | Tint shadows on colour | pass | no shadows on colour |
| 101 | 3D tilt | n/a | rule is for sales-page product cards |
| 102 | Number pop-in | pass | scan total counts up |
| 103 | Text state swap | pass | the short-link Copy button turns into Copied for 1.6 s, then back (25 Dec); its Telugu and Hindi words were wrong before and are fixed |
| 104 | Confetti | n/a | no payment on this page |
| 105 | Plus reveal | n/a | rule says skip on public pages |
| 106 | Icon swap | n/a | no on/off icon button |
| 107 | Success check | pass | tick beside 'Your QR code' |
| 108 | Avatar group | n/a | no team or people |
| 109 | Card stack | n/a | no plan tiers or notes to stack |
| 110 | Error shake | pass | empty field shakes |
| 111 | Input clear | pass | clear button in link and text boxes |
| 112 | Skeleton reveal | pass | the grey rows give way to the list with a short fade (KlMotion.reveal), still under reduced motion |
| 113 | Text reveal | n/a | optional hero effect; skipped to keep the result picture first |
| 114 | Shimmer text | n/a | no 'Thinking…' wait |
| 115 | Organic shimmer | n/a | no photo placeholders |
| 116 | Dropdown morph | n/a | language is three buttons, not a menu |
| 117 | Toast | pass | dashboard toasts |
| 118 | Like button | n/a | nothing to favourite |
| 119 | Learn more hover | n/a | no 'Learn more' links |
| 120 | Checkbox check | n/a | the one tick box is 'hidden network', not consent |
| 121 | Accordion | pass | designer, shop stand and FAQ fold open |
| 122 | Bell ring | n/a | no owner alerts |
| 123 | Liquid tabs | n/a | no product switcher |
| 124 | Dynamic island | n/a | the rule itself says keep the plain web way |
| 125 | Velocity slider | n/a | same |
| 126 | Voice record | n/a | rule says build later |
| 127 | Reaction pick | n/a | same as row 118 |
| 128 | Toast stack | n/a | one confirmation at a time |
| 129 | Pull to refresh | n/a | rule says never hijack scroll |
| 130 | Drag to reorder | n/a | rule says build later |
| 131 | Pattern unlock | n/a | never used |
| 132 | Undo countdown | miss | a deleted code is gone on the server at once after the confirm; an Undo with a 5 s countdown is next |
| 133 | Slide to confirm | n/a | Pro pays on the shared pay page |
| 134 | Typing bubble | n/a | no chat |
| 135 | Tilt card | n/a | same as row 101 |
| 136 | Long-press menu | n/a | rule says keep a visible menu |
| 137 | Battery charge | n/a | no long task with a known size |
| 138 | Streak flame | n/a | no study streak |
| 139 | Command palette (owner) | n/a | owner tools only |
| 140 | Swipe to delete | n/a | dashboard list is not swiped |
| 143 | No thank-you | pass | after making a code: tick and 'This code works forever' |
| 150 | Reason to fill it in | pass | the lead line says what you get |
| 152 | No text back | n/a | no messages sent to customers |
| 153 | Hidden below the fold | pass | the maker is on the first screen |
