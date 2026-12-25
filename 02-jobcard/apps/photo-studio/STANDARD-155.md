# Photo Studio against the 155 UI rules (25 Dec 2026)

Akhil, 25 Dec 2026: "Use 155 rule as standard as build every product". The six lists live in the repo:
Impeccable 63 (`00-hq/design/kui/slopcheck.py`), UX patterns 20 (`00-hq/design/UX-PATTERNS.md`), motion 20
(`00-hq/design/MOTION-20.md`), micro-interactions 20 (`00-hq/design/MICRO-20.md`, PR 240), design polish 17
(`00-hq/design/DESIGN-POLISH.md`), forms 15 (`00-hq/design/FORM-CHECKS.md`). Checked on a 390 px phone, light and dark
(the app stays white in dark mode), in Chromium. "n/a" = the list's own row says it does not apply to this kind of page.

## Before and after

| List | Before (24 Dec) | After (25 Dec) | What changed |
|---|---|---|---|
| Impeccable 63 | 60 of 63; score 91 (index), 94 (404) | 63 of 63; score 100 and 100 | Kalpa type (IBM Plex) in place of Rozha One + Anek; sizes on the scale (28 to 30, 15 to 16, 17 to 18); no one-word last lines (`text-wrap: pretty`) |
| Design polish 17 | 8 machine rows clean; row 5 failed | 17 of 17 | Row 5: "Remove the mark: ₹99 for 30 days", "Paying from outside India…" and the live guide's "Switch camera" wrapped to two lines; now one line each |
| UX patterns 20 | 12 pass, 1 miss, 7 n/a | 13 pass, 7 n/a | Row 6: the chosen country and document are remembered on this phone |
| Motion 20 | 0 used | rows 3, 17 used; rest n/a | Save button says "Saved" for 2 s, and a white toast confirms (no black box) |
| Micro-interactions 20 | row 1 only | rows 1, 8 | Accordion ("Full photo rule", "Countries we don't make photos for yet"); toast |
| Forms 15 | restore box: button said "Restore" | 15 of 15 (or n/a) | Row 9: the button says what you get, "Restore my 30 days" |

## The shared score sheet's 16 misses (25 Dec 2026)

| Rule (sheet no.) | Now |
|---|---|
| 48, 60, 61 one-word last lines, font, sizes | fixed (Impeccable 100) |
| 65, 112, 115 skeleton and organic shimmer | the finished-photo preview shimmers while the face finder works, then fades in |
| 104 confetti | once, when a payment completes and the unlock first shows |
| 107 success check | a tick beside "Check and save" after each save |
| 110 error shake | a wrong payment ID shakes the box, keeps the text and says what an ID looks like |
| 117 toast | "Saved to your phone" |
| 66 command palette | not used: the list says not for phone-first screens |
| 106 icon swap, 128 toast stack, 132 undo, 133 slide to confirm, 137 progress | not used: no toggle, nothing is deleted, payment happens on the shared pay page, no long task with a known size |

## Row by row where a person judged it

UX patterns: 1 optimistic (preview redraws at once) pass; 2 skeleton (the "Finding your face" line with a pulse while the
finder loads) pass; 3 command palette n/a (phone tool); 4 persistent nav n/a (one page); 5 loading and empty states pass
(rules load with Retry, finder status); 6 autosave pass (new); 7 debounce n/a; 8 throttle pass (one save at a time); 9 smart
validation pass (payment ID message next to the box, text kept); 10-12 n/a (no tables or lists); 13 shortcuts n/a; 14 tier
labels pass (free preview mark said in words); 15 onboarding n/a; 16 referral n/a (not live); 17 custom 404 pass; 18 phone
layout pass (no sideways scroll, 44 px taps, 16 px inputs, light and dark); 19 destructive actions n/a (nothing to delete);
20 error recovery pass (plain reason + Save again, works offline after the first visit).

Motion: rows used where the list says "use it for" (3 text swap, 17 toast); the others are for sales pages, chat,
dashboards or checkout and are skipped as the list says. Micro-interactions: 1 accordion and 8 toast in use; 2, 12, 13, 18, 20
are for alerts, deletes, paid checkout, study streaks and phone lists, none of which this app has.

Forms: the only field is the payment-ID restore box. 1 fields (one) pass; 2 no phone pass; 3 thank-you (the unlock shows)
pass; 4-6 n/a (nothing sent to Kalpa's inbox, no captcha); 7 16 px and 44 px pass; 8 text kept on error pass; 9 button words
pass (new); 10 reason above it pass; 11-13 n/a; 14 privacy link on the page pass; 15 tested on every change (`test/unlock.test.mjs`).

## How it is kept

- `slopcheck.py --dir 02-jobcard/apps/photo-studio` runs in the quality workflow on every push.
- `node 00-hq/design/polishcheck.mjs` covers this app (8 machine rows).
- `npm test` (75 tests) and `test/live_guide.py` (real Chromium, fake camera) in CI.

## The 69 eye rules, judged on phone pictures (25 Dec 2026)

Judged by Claude on 390 px pictures of the first screen, the result screen and the live guide or dashboard. The standard asks for a reviewer from another model family; none was available in this session, so a second look by one is still owed.

69 of 69 judged: 28 pass, 41 do not apply (reason given), 0 miss; 0 not judged this round.

| No. | Rule | Result | Why |
|---|---|---|---|
| 64 | Optimistic UI | pass | the preview redraws the moment the box moves |
| 65 | Skeleton loaders | pass | the finished preview shimmers while the face finder works |
| 66 | Command palette | n/a | the rule says not for phone-first screens |
| 68 | Loading and empty states | pass | rules load with Retry; 'Finding your face' status |
| 69 | Autosave | pass | the chosen document is remembered |
| 70 | Debouncing | n/a | no search box |
| 71 | Throttling | pass | one save at a time; a double tap gives one file |
| 72 | Smart form validation | pass | payment ID: message beside the box, text kept |
| 73 | Bulk actions | n/a | no lists to act on in bulk |
| 74 | Data table | n/a | no tables |
| 75 | Advanced filtering | n/a | nothing to filter |
| 76 | Keyboard shortcuts | n/a | phone tool; the rule is for desktop apps |
| 77 | Tier indicators | pass | free preview mark and what unlocks it said in words |
| 78 | Onboarding capture | n/a | no sign-up |
| 79 | Referral pages | n/a | not live yet; the rule says only once live |
| 82 | Destructive action protection | n/a | nothing is deleted |
| 83 | Graceful error recovery | pass | plain reason + 'tap Save again'; works offline after the first visit |
| 84 | Fewer alignment lines | pass | one left edge per card on the phone pictures |
| 87 | Shades of one hue | pass | greens plus the world teal of the step numbers |
| 89 | Eased gradients | pass | no hard gradient bands |
| 91 | Fade overlaps as a group | pass | only the toast fades |
| 92 | Highlights stick out | pass | one green button per screen part |
| 93 | Use the design system | pass | Kalpa type and tokens |
| 97 | Urgency in words | pass | every warning says what to do in words |
| 99 | Tint shadows on colour | pass | shadows are tinted with the accent |
| 101 | 3D tilt | n/a | rule is for sales-page product cards |
| 102 | Number pop-in | n/a | no totals |
| 103 | Text state swap | pass | Save → Saved |
| 104 | Confetti | pass | once, when a payment completes |
| 105 | Plus reveal | n/a | rule says skip on public pages |
| 106 | Icon swap | n/a | no on/off icon button |
| 107 | Success check | pass | tick beside 'Check and save' |
| 108 | Avatar group | n/a | no team or people |
| 109 | Card stack | n/a | no plan tiers or notes to stack |
| 110 | Error shake | pass | wrong payment ID shakes the box |
| 111 | Input clear | n/a | no search or long text box |
| 112 | Skeleton reveal | pass | preview reveal after the finder |
| 113 | Text reveal | n/a | optional hero effect; skipped to keep the result picture first |
| 114 | Shimmer text | n/a | no 'Thinking…' wait |
| 115 | Organic shimmer | pass | organic shimmer on the photo |
| 116 | Dropdown morph | n/a | 14 documents fit the phone's own picker |
| 117 | Toast | pass | 'Saved to your phone', at the top |
| 118 | Like button | n/a | nothing to favourite |
| 119 | Learn more hover | n/a | no 'Learn more' links |
| 120 | Checkbox check | n/a | the two tick boxes are edit options, not consent or lists |
| 121 | Accordion | pass | full rule, countries not offered, tips in full |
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
| 132 | Undo countdown | n/a | nothing to undo |
| 133 | Slide to confirm | n/a | payment happens on the shared pay page |
| 134 | Typing bubble | n/a | no chat |
| 135 | Tilt card | n/a | same as row 101 |
| 136 | Long-press menu | n/a | rule says keep a visible menu |
| 137 | Battery charge | pass | rule-check progress bar on the result |
| 138 | Streak flame | n/a | no study streak |
| 139 | Command palette (owner) | n/a | owner tools only |
| 140 | Swipe to delete | n/a | no lists |
| 143 | No thank-you | pass | payment complete says what is unlocked and until when |
| 150 | Reason to fill it in | pass | restore box says what you get back |
| 152 | No text back | n/a | no messages sent to customers |
| 153 | Hidden below the fold | pass | the first button is on the first screen |
