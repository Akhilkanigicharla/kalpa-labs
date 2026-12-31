# Kalpa standard: 20 micro-interactions (from Akhil's reel screenshot, 23 Dec 2026)

Source: "20 Micro-interactions" overview by @davidm_ai (HTML & CSS), screenshot sent by Akhil 23 Dec 2026 (19:04 IST).
The full standard, with each row's status (kit / existing / later / not relevant / never) and where to use it:
`00-hq/design/MICRO-20.md`. Kit: `00-hq/design/micro.css` + `micro.js`, demo `micro-demo.html`, tests `test_micro.py`
(static) and `test_micro_feel.py` (390 px, light + dark, reduced motion). Written fresh for Kalpa; the reel's code is
comment-gated and was not used.

Built 23 Dec 2026: accordion (1), bell ring (2), toast stack (8), undo countdown (12), slide to confirm (13),
streak flame (18), swipe to delete (20). Rules for every product: each gesture keeps a plain button or key, deletes go
through undo first, payment confirms once, 44 px targets, tokens.css colours, reduced motion stands still.
