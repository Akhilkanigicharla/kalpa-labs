# PinVeil: launch facts for the marketing swarm (19 Dec 2026)

Checked from PinVeil v0.1 (PR 138, merged 19 Dec 2026, built and tested, NOT live): `08-microapps/pinveil/README.md`
and `08-microapps/research/pinveil-2026-12-19.md`. Only these facts may be stated. NOT LIVE: posts wait in the queue
until the product passes Kalpa's production-grade check.

## What it is
- PinVeil is a PIN pad that cameras and AI can't read, for screens that many people use.
- Every mode reshuffles the numbers after every tap (secure random).
- Two more layers hide the layout itself:
  1. **Earphones (Earphone Shift)**: a secret number 0-9 is spoken into the user's earphones before each tap; they tap
     the last digit of their PIN digit plus the secret. A camera that sees the screen and the hand gets nothing, because
     the secret is new for every tap.
  2. **Phone Veil**: the big screen shows blank keys and the user's own phone shows the labels. In v0.1 this pairs two
     windows in one browser; pairing across devices by QR is the next step (not built yet, never claim it works).
- Honest limit: anyone who also sees the user's phone or hears their earphones still gets the PIN. Never call it
  unbreakable or 100% safe.
- It is a drop-in web component for kiosks and shared screens. Keys have labels for screen readers in Shuffle mode.

## Why it matters (research, with sources)
- A deep-learning model guessed 41% of 4-digit ATM PINs in 3 tries from video even when the typing hand was covered
  (Cardaioli et al., "Hand Me Your PIN!", arXiv 2110.08113); it needs a known, fixed keypad layout.
- People watching phone PIN videos got the PIN 80% of the time within 4 views (University of Waterloo, CHI 2018).
- These attacks need a fixed layout; PinVeil removes it.

## Who it's for
- Businesses with shared screens: kiosks, gym and door tablets, point-of-sale screens, staff logins.

## Competitors
- Moving-digit keypads exist inside other products (Lockly smart locks, Korean bank security keyboards, Indian door
  locks with "spy code"); open-source shuffled keypads exist (MotionShield, secure-keypad). PinVeil's difference: the
  secret reaches only the user (earphones or their own phone), so a camera that sees screen and hand gets nothing.

## Rules for launch posts
- Name no prices or plans: pricing is not decided.
- Write the link as LINK_HERE (no address yet; the queue fills it in at launch).
- Speak to businesses (owners, managers, IT), not to people about their bank PIN; no fear-mongering, no "hackers will
  steal your money".
- No launch date, no "now live", no claim that cross-device Phone Veil already works.
