# PinVeil security

PinVeil is a PIN pad for screens that people can watch: kiosks, shop counters, door tablets and shared computers. This page
says, in plain words, what it protects against, what it does not, what we keep, and how to tell us about a problem.

It is not a certification. PinVeil has had a self-review and a self-run penetration test (22 December 2026) by the team that
builds it. It has **not** had an independent third-party audit yet.

## What PinVeil protects against, and how

| Risk | What PinVeil does |
|---|---|
| Someone (or a camera) watching only the hand | Every tap gets a fresh, random keypad layout, so finger positions don't repeat from one entry to the next. Heat marks and smudges point at positions, not digits. |
| A camera that sees the screen as well as the hand | **Earphones mode** (Earphone Shift): the screen shows a shifted keypad and the shift (0 to 9, fresh and random for every digit) is spoken only into the person's earphones. **Phone Veil**: the shared screen shows no digits at all; only the person's own phone shows where each digit is. Plain shuffle does **not** help here. |
| A tampered page faking "PIN correct" | The PIN is checked on our server. Your server asks us for the result with its secret key, once. The browser never learns whether the PIN was right. |
| Replaying a recorded entry | Layouts are single use and deleted when the entry ends. A finished result can be read once. An entry must finish within 3 minutes. |
| Guessing the PIN | Per person: 5 free tries, then waits of 30 seconds, 5 minutes and 1 hour, and a hard lock at 10 wrong tries until your server unlocks it. Very easy PINs (0000, 1234, repeats and the most common PINs) are refused. |
| Telling right from wrong by timing | The last tap answers no faster than 700 ms, right PIN or wrong. Every key gives the same feedback. |
| Another website using your keypad | Browser routes answer only the exact website addresses you list (https only; localhost only with test keys). Our pages can't be framed. |
| A second phone scanning the Phone Veil code | The code works once, for 60 seconds. A second scan ends the entry. A 4-digit match code shows on both the phone and the big screen, and the person confirms they match. |
| Forged webhooks | Every webhook is signed (HMAC-SHA256 with a timestamp). Our Node and Python libraries check the signature in constant time and refuse old messages. |
| Our webhook sender being pointed at private networks | Webhook addresses must be public https. Private, loopback, link-local and cloud metadata addresses are refused, including IPv6 forms that carry an IPv4 address, and the address is checked again at the moment of connecting. Redirects are never followed. |
| Someone else signing in to your dashboard | Passkeys only (no passwords). The sign-in cookie is HttpOnly, Secure and SameSite=Strict, lives 12 hours and ends for real on sign-out. Every change needs a header a cross-site form can't send. Adding a new passkey needs a sign-in from the last 10 minutes. Your dashboard keeps a 90-day log of sign-ins and key, website and webhook changes. |

## What PinVeil does NOT protect against

- **Bank card PINs.** PinVeil is not certified under PCI PTS POI or PCI MPoC, and a web page can't be. Don't use it for card PINs.
- **A compromised kiosk, browser, browser extension or operating system.** Anything that can record the screen can record the keypad picture. A compromised phone breaks Phone Veil the same way.
- **Other scripts on your pad page.** A script can't read the picture's pixels, but any script running in the page (tag managers, chat widgets, analytics or session-recording tools, or an injected script) can copy the picture's one-time address and download it while the entry is open. Keep the pad page free of third-party scripts and give it a strict Content Security Policy. Phone Veil keeps the layout off the shared screen entirely.
- **A camera that sees the phone, or hears the numbers.** Phone Veil only helps while the phone's screen stays private; Earphones mode only while nobody else hears the numbers.
- **Plain shuffle against a camera that sees the screen and the hand.** Use Earphones or Phone Veil where that matters.
- **A person who presses "codes match" without comparing.** The Phone Veil match code only works if someone looks at both screens.
- **Someone using up a person's tries.** Anyone who can start a PIN entry for a person can make wrong tries until it locks. Start entries only for people your own site has already identified, and keep an unlock path for staff.
- **Coercion, a PIN written down or shared, or an insider watching.**
- **Our stored data and our server secret leaking together.** We keep a salted hash made with a secret held apart from the data. If both leak at the same time, short PINs can be guessed.
- **Everything AI or new research will do.** PinVeil is not "AI-proof". Published attack results are often lower bounds.
- **Phishing on its own.** A fake page can copy any keypad. Keep the pad on your own domain.
- **Full privacy and independence for everyone.** The keypad is a picture, so screen readers can't read the digits. Offer another way in.

## Data we store, and data we never store

We store, per project: the person's id that **your** server chooses (for example `cust_42`), a salted and keyed hash of their
PIN with its length and failure count; the allowed website addresses; webhook addresses and their signing secrets (encrypted);
finished-entry counts per month; events (session id, person id, mode, tries left) for 30 days; and your dashboard audit log
(action names and times, no keys, secrets, addresses or IPs) for 90 days. For the owner: business name and passkey public keys.

We never store: a PIN in clear; layouts or taps after an entry ends (an open entry lives at most 3 minutes); secret or
publishable keys in clear (only SHA-256 hashes); IP addresses (shared rate limits keep only a keyed hash of an IP, deleted about two hours later; the per-minute limit counts in memory); passwords
(there are none); card data. Server logs hold a route name and a short error text, never request bodies, PINs, tokens or
person ids.

## Keys: how to handle them

- **Secret key** (`pv_secret_test_…` / `pv_secret_live_…`): on your server only, in an environment variable. It is shown once.
  Our SDKs refuse to run in a browser, refuse a publishable key in its place, never print it, and never follow a redirect
  (so it can't be carried to another address). If it leaks, roll it in the dashboard: the old key stops at once.
- **Publishable key** (`pv_pub_…`): safe in a browser; it does nothing alone.
- **Session token**: one PIN entry, at most 3 minutes. It is the only thing the browser gets.
- **Webhook secret** (`pv_hook_…`): on your server only, to check our signatures. Roll it if it leaks.
- Test keys only ever touch test data and are never billed. Use them in development and in AI coding assistants.

## Reporting a vulnerability

Write to **hustlerlobo29@gmail.com** with what you found, the steps to see it, and what you think the impact is.
Please test only against your own projects and test keys, don't read or change other people's data, and don't run
denial-of-service tests. We aim to reply within two working days and will tell you what we changed. We don't run a paid
bug bounty.
