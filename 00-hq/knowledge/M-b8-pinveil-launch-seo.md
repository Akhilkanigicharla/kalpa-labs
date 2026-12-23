# M-b8-pinveil-launch-seo · SEO help page draft: M-b8-pinveil-launch

_Agent: Sutra · model gemini-4-hydrogen · Vigil: PASS (qwen/qwen3.8-27b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-20T02:51:08Z · status: needs Akhil/Claude review_

Title (under 60 characters): PinVeil: A PIN Pad Cameras and AI Cannot Read
Meta description (under 155 characters): PinVeil is a drop-in web component PIN pad for kiosks and shared screens. It reshuffles numbers after every tap and hides the layout.
H1: PinVeil: A PIN Pad for Kiosks and Shared Screens

Body:
PinVeil is a PIN pad that cameras and AI cannot read, built for screens that many people use. It is a drop-in web component for businesses with shared screens, such as kiosks, gym and door tablets, point-of-sale screens, and staff logins.

Standard PIN pads use a fixed layout. Research shows that a deep-learning model guessed 41% of 4-digit ATM PINs in 3 tries from video, even when the typing hand was covered, because it relied on a known, fixed keypad layout. Another study found that people watching phone PIN videos got the PIN 80% of the time within 4 views. PinVeil removes that fixed layout.

In every mode, PinVeil reshuffles the numbers after every tap using secure random order. Keys also have labels for screen readers in Shuffle mode.

PinVeil adds two more layers to hide the layout itself.

Earphone Shift speaks a secret number from 0 to 9 into the user's earphones before each tap. The user taps the last digit of their PIN digit plus that secret number. A camera that sees both the screen and the hand gets nothing, because the secret changes for every tap.

Phone Veil shows blank keys on the big shared screen while the user's own phone shows the number labels. In v0.1, this pairs two windows in one browser. Pairing across devices by QR is the next step and is not built yet.

Moving-digit keypads exist inside other products, such as Lockly smart locks, Korean bank security keyboards, and Indian door locks with spy code. Open-source shuffled keypads like MotionShield and secure-keypad also exist. PinVeil's difference is that the secret reaches only the user through earphones or their own phone.

PinVeil has an honest limit. Anyone who also sees the user's phone or hears their earphones can still get the PIN.

FAQ:
Is PinVeil 100% safe or unbreakable?
No. Anyone who also sees the user's phone or hears their earphones still gets the PIN.

Does cross-device Phone Veil work right now?
No. In v0.1, Phone Veil pairs two windows in one browser, and pairing across devices by QR is not built yet.

Who is PinVeil built for?
It is a drop-in web component for businesses with shared screens, including kiosks, gym and door tablets, point-of-sale screens, and staff logins.

Internal link: LINK_HERE
