# Kit delivery by email (Akhil chose email, 10 Dec 2026)

Per sale (about a minute): open Razorpay's payment email → copy the buyer's email → Gmail: Compose → paste the subject and text below for that kit → attach that kit's file from the Drive folder "Kalpa exam kits: files to send" → Send.

Kit files are built by `python3 03-kits/exam-kits/build.py` and `python3 03-kits/gate-2027/build_kit.py` into `03-kits/products/` (git-ignored; never commit them, the repo is public).

## Razorpay Payment Pages (one per kit)

| Page title | Price | Price field |
|---|---|---|
| TGPSC Group 2 exam kit | ₹199 | Fixed Amount |
| TGPSC Group 3 exam kit | ₹199 | Fixed Amount |
| SSC CGL exam kit | ₹199 | Fixed Amount |
| GATE 2027 CS exam kit | ₹199 | Fixed Amount |
| Kalpa exam kits bundle (all 4 kits) | ₹499 | Fixed Amount |
| Exam kit for coaching institutes (later: per-student names are not built yet) | ₹99 a copy | Item with Quantity, minimum 30 |

Email and phone are on every Payment Page by default (Razorpay docs, create a Payment Page, read 10 Dec 2026). Page Settings → Action after successful payment → Show custom message:

> Payment received, thank you. Your kit will reach the email you entered within 24 hours, from Kalpa Labs. Please check your Spam and Promotions folders too. Questions: hustlerlobo29@gmail.com

Paste each page's link into `03-kits/shop/shop.json` → `pay_url` (`kit:tgpsc-group2`, `kit:tgpsc-group3`, `kit:ssc-cgl`, `kit:gate-2027-cs`, `bundle`), rebuild the shop, deploy.

## Emails to paste

### TGPSC Group 2

Subject: Your TGPSC Group 2 exam kit from Kalpa Labs

Attach: Kalpa-Exam-Kit-tgpsc-group-2.xlsx

```
Hi,

Thank you for buying the TGPSC Group 2 exam kit from Kalpa Labs. Your kit file is attached: Kalpa-Exam-Kit-tgpsc-group-2.xlsx. Tap it in this email and choose Open with Google Sheets, or open it in Excel. Begin on the Start sheet.

Your phone tracker, with a daily study reminder you can add to your calendar, is here:
TGPSC Group 2: https://kalpalabs.dpdns.org/kits/app/tgpsc-group-2/
Open it in Chrome and save it to your home screen.

If anything doesn't open or looks wrong, reply to this email or write to hustlerlobo29@gmail.com. We fix it within 48 hours or refund you in full within 7 days of buying.

Akhil
Kalpa Labs, Hyderabad
```

### TGPSC Group 3

Subject: Your TGPSC Group 3 exam kit from Kalpa Labs

Attach: Kalpa-Exam-Kit-tgpsc-group-3.xlsx

```
Hi,

Thank you for buying the TGPSC Group 3 exam kit from Kalpa Labs. Your kit file is attached: Kalpa-Exam-Kit-tgpsc-group-3.xlsx. Tap it in this email and choose Open with Google Sheets, or open it in Excel. Begin on the Start sheet.

Your phone tracker, with a daily study reminder you can add to your calendar, is here:
TGPSC Group 3: https://kalpalabs.dpdns.org/kits/app/tgpsc-group-3/
Open it in Chrome and save it to your home screen.

If anything doesn't open or looks wrong, reply to this email or write to hustlerlobo29@gmail.com. We fix it within 48 hours or refund you in full within 7 days of buying.

Akhil
Kalpa Labs, Hyderabad
```

### SSC CGL

Subject: Your SSC CGL exam kit from Kalpa Labs

Attach: Kalpa-Exam-Kit-ssc-cgl.xlsx

```
Hi,

Thank you for buying the SSC CGL exam kit from Kalpa Labs. Your kit file is attached: Kalpa-Exam-Kit-ssc-cgl.xlsx. Tap it in this email and choose Open with Google Sheets, or open it in Excel. Begin on the Start sheet.

Your phone tracker, with a daily study reminder you can add to your calendar, is here:
SSC CGL: https://kalpalabs.dpdns.org/kits/app/ssc-cgl/
Open it in Chrome and save it to your home screen.

If anything doesn't open or looks wrong, reply to this email or write to hustlerlobo29@gmail.com. We fix it within 48 hours or refund you in full within 7 days of buying.

Akhil
Kalpa Labs, Hyderabad
```

### GATE 2027 CS

Subject: Your GATE 2027 CS exam kit from Kalpa Labs

Attach: Kalpa-GATE-2027-CS-Kit.xlsx

```
Hi,

Thank you for buying the GATE 2027 CS exam kit from Kalpa Labs. Your kit file is attached: Kalpa-GATE-2027-CS-Kit.xlsx. Tap it in this email and choose Open with Google Sheets, or open it in Excel. Begin on the Start sheet.

Your phone tracker, with a daily study reminder you can add to your calendar, is here:
GATE 2027 CS: https://kalpalabs.dpdns.org/kits/app/gate-2027-cs/
Open it in Chrome and save it to your home screen.

If anything doesn't open or looks wrong, reply to this email or write to hustlerlobo29@gmail.com. We fix it within 48 hours or refund you in full within 7 days of buying.

Akhil
Kalpa Labs, Hyderabad
```

### Bundle (all 4 kits)

Subject: Your Kalpa exam kits bundle

Attach: all 4 files above

```
Hi,

Thank you for buying the Kalpa exam kits bundle from Kalpa Labs. Your kit files are attached: Kalpa-Exam-Kit-tgpsc-group-2.xlsx, Kalpa-Exam-Kit-tgpsc-group-3.xlsx, Kalpa-Exam-Kit-ssc-cgl.xlsx, Kalpa-GATE-2027-CS-Kit.xlsx. Tap a file in this email and choose Open with Google Sheets, or open it in Excel. Begin on the Start sheet.

Your phone tracker, with a daily study reminder you can add to your calendar, is here:
TGPSC Group 2: https://kalpalabs.dpdns.org/kits/app/tgpsc-group-2/
TGPSC Group 3: https://kalpalabs.dpdns.org/kits/app/tgpsc-group-3/
SSC CGL: https://kalpalabs.dpdns.org/kits/app/ssc-cgl/
GATE 2027 CS: https://kalpalabs.dpdns.org/kits/app/gate-2027-cs/
Open it in Chrome and save it to your home screen.

If anything doesn't open or looks wrong, reply to this email or write to hustlerlobo29@gmail.com. We fix it within 48 hours or refund you in full within 7 days of buying.

Akhil
Kalpa Labs, Hyderabad
```

## Added 12 Dec 2026: UPSC CSE 2027 and the Tax and SIP Planner

Both went on sale on 12 Dec (PR #14). Their emails and the 6-kit bundle email are in the Drive doc "Kalpa kit emails (copy and paste)", and their files (`Kalpa-Exam-Kit-upsc-cse.xlsx`, `Kalpa-Tax-SIP-Planner-2026-27.xlsx`) are in the same Drive folder. The checkout price list sells both at ₹199.

## Razorpay checkout on the site (Akhil, 10 Dec 2026: "Do you integrate razorpay")

The kit pages can take payment themselves with Razorpay Standard Checkout instead of Payment Page links. The kit still goes out by email.

**How it works:** Buy button → `/kits/pay/<kit>/` (18+ tick, Pay) → `POST /kits/api/order` creates a Razorpay order for the price in `00-hq/site/netlify/functions/_kits/catalog.json` (written by `build_shop.py` from `shop.json`; the browser never sets the amount) → Razorpay's window → `POST /kits/api/verify` checks the signature (HMAC-SHA256 of `order_id|payment_id` with the key secret) and that Razorpay shows the payment **captured** for the right amount → the buyer reads "Payment received for the … kit. Your kit comes to this email within 24 hours: …". Cancel, failed payment, offline and Razorpay errors each get a plain message that says whether anything was charged.

**Where Akhil sees each sale:** Razorpay Dashboard → Transactions → Payments: the buyer's email and phone, and in Notes the kit (`kit`, `kit_name`) and `age_consent: yes`. Then send that kit's email from the doc in Drive.

**Code:** `00-hq/site/netlify/functions/_kits/pay-core.mjs` (all logic), `kit-pay.mjs`, `kit-order.mjs`, `kit-verify.mjs` (routes). Tests: `node --test 00-hq/site/tests/kit-pay.test.mjs` (Razorpay mocked: forged signature, wrong amount/currency/order, not captured, off-sale kit, rate limit, no secret in any reply) and `03-kits/shop/test_shop.py` (pay page at 390 px light + dark, checkout links, price list in sync).

### Akhil's steps (laptop, about 10 minutes)
1. Razorpay Dashboard: switch to **Test Mode** → Account & Settings → API Keys → Generate Key. Keep the Key Secret window open; it is shown once. Never paste it in a chat.
2. Razorpay Dashboard → Account & Settings → **Payment Capture** → automatic (only captured payments count as paid).
3. Netlify → project **kalpa-labs** → Project configuration → Environment variables → Add a variable:
   - `RAZORPAY_KEY_ID` = the Key ID (starts `rzp_test_`), scope **Functions**;
   - `RAZORPAY_KEY_SECRET` = the Key Secret, tick **Contains secret values**, scope **Functions**.
4. Tell Claude "keys set". Claude deploys (keys take effect on the next deploy) and tests `/kits/pay/ssc-cgl/` in test mode: UPI `success@razorpay` must show "Payment received…", UPI `failure@razorpay` must show "Payment failed…" (Razorpay test-integration docs).
5. For real money: generate **Live Mode** keys (needs Razorpay KYC), replace both values in Netlify, tell Claude "go live"; Claude sets `"checkout": true` in `03-kits/shop/shop.json`, rebuilds and deploys, so the Buy buttons open the pay page.
