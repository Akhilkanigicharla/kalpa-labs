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
