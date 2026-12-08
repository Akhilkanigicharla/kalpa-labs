# A448 · QR libraries for Kalpa QR (8 Dec 2026)

Checked today with `npm view <pkg> license version repository.url` (npm registry, live). GitHub star counts could **not** be fetched (GitHub API not enabled for other repos in this run): stars are **unverified**.

| Package | Version | Licence (npm, today) | Use |
|---|---|---|---|
| qrcode-generator (kazuhikoarase) | 2.0.4 | MIT | **Chosen**: plain JS, no dependencies, UTF-8 mode, works in browser + Node. Vendored unmodified. |
| qrcode (soldair/node-qrcode) | 1.5.4 | MIT | Good, but pulls dependencies; not needed. |
| @nuintun/qrcode | 5.1.0 | MIT | Encoder + decoder; heavier. |
| qr-code-styling | 1.9.2 | MIT | Logos/rounded dots: candidate for a "styled code" feature later (styling lowers scan rate; test first). |
| uqr (unjs) | 0.1.3 | MIT | Tiny, ESM-only; fine alternative. |
| jsqr | 1.4.0 | Apache-2.0 | **Tests only**: decodes our codes to prove they scan. Not shipped. |

Formats used: UPI deep link `upi://pay?pa=&pn=&am=&cu=INR&tn=` (NPCI linking format; not checked against NPCI's own page today, so unverified; proven only by decoding in tests, a real UPI-app scan is still needed), Wi-Fi `WIFI:T:WPA;S:;P:;H:true;;` (ZXing convention).

Before launch: one real scan of each type with GPay / PhonePe / Paytm and the phone camera (Akhil, 5 min).
