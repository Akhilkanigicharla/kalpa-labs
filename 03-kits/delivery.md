# Kit delivery (A21 · K-06)

> **Not the current flow (audit 13 Dec 2026).** Since 10 Dec 2026 kits are sold through the Netlify checkout (`00-hq/site/netlify/functions/kit-order.mjs`, `kit-verify.mjs`, logic in `_kits/pay-core.mjs`) and Akhil emails each kit by hand within 24 hours (root `CLAUDE.md`, b3 `CLAUDE.md`). The Cloudflare webhook flow below is not wired to that checkout; it is kept as the design for automatic delivery later. Since 17 Dec 2026 the Netlify checkout has its own webhook, `/kits/api/webhook` (`_kits/webhook.mjs`); since 18 Dec 2026 it also delivers the kit automatically (next section).

## Automatic kit email and download (18 Dec 2026 IST)

**Why:** the first live ₹199 test (17 Dec 2026, pay_UDHtMRTG7NXBUj, refunded) was captured and its webhook passed the signature check, but every call answered 502 because the Telegram alert to Akhil failed, so Razorpay kept retrying and no kit went out (the design relied on that alert and a hand-sent email). Akhil: "Set off, fix it".

**Now:** `/kits/api/webhook` (`_kits/webhook.mjs`) writes the sale down in Netlify Blobs first, then emails the kit (`_kits/deliver.mjs` → the Apps Script in `delivery/kit-mailer.gs`), then tells Akhil on Telegram whether the kit went or must be sent by hand. A failed email or alert is logged with its reason and the answer is still 200. One email per payment: a create-only Blobs lock (`onlyIfNew`) stops the twin `order.paid` + `payment.captured` events and Razorpay's repeats from sending twice; the mailer also remembers each payment ID for 6 hours. Everything fits Razorpay's 5-second window. The pay page shows the kit's button right after a verified payment, and a clear "your kit comes by email" box when no link is set.

**Email choice (research 17 Dec 2026, provider pages read that day):** Google Apps Script `MailApp` from the support Gmail. Mail sent by Gmail itself passes gmail.com's SPF/DKIM/DMARC; free; 100 recipients a day on a Gmail account (developers.google.com/apps-script/guides/services/quotas). Not picked: Brevo (300/day free, but rewrites a Gmail From address to a t-sender-sib.com one, help.brevo.com article 14925263522578), Resend, Mailjet, SMTP2GO, MailerSend (each wants a verified domain; kalpalabs.dpdns.org has only an A record today). gmail.com DMARC read 17 Dec 2026: `p=none; sp=quarantine`. Past 100 a day the script answers `quota` and Akhil's Telegram line says to send by hand.

**Env vars (Netlify → kalpa-labs → Environment variables, Functions scope, typed by Akhil, never pasted in chat):**
- `KIT_LINKS`: one line of JSON, kit id → link, for example `{"ssc-cgl":"https://docs.google.com/spreadsheets/d/<id>/copy","tgpsc-group2":"https://docs.google.com/spreadsheets/d/<id>/copy"}`. Only https links on docs.google.com or drive.google.com are used. The bundle uses a `"bundle"` entry, or else all six kits' links. A kit without a link is sent by hand.
- `KIT_MAIL_URL`: the Apps Script web app URL (ends in `/exec`). `KIT_MAIL_SECRET`: 32+ random characters, the same value as the script's `KIT_MAIL_SECRET` property.
- Already set: `RAZORPAY_WEBHOOK_SECRET`, `OPS_ALERT_BOT_TOKEN`, `OPS_ALERT_CHAT_ID`. The token is now cleaned of spaces, quotes and a stray `bot` prefix, and a failed alert logs Telegram's own reason (for example "chat not found") in the Netlify function log, event `ops_alert_failed`.

### Akhil: switch on the automatic email (laptop, about 25 min)
1. **Kit links:** for each kit file in `03-kits/products/`, upload it to Google Drive in the support Gmail, open it as a Google Sheet, Share → General access → "Anyone with the link" → Viewer. Copy the link and change its ending `/edit…` to `/copy`. Put them in `KIT_LINKS`.
2. **Mailer:** signed in to the support Gmail, open script.google.com → New project. Paste all of `03-kits/delivery/kit-mailer.gs` into Code.gs and save.
3. Project Settings (gear) → Script Properties → Add `KIT_MAIL_SECRET` = 32+ random characters (for example from a password manager's generator).
4. Deploy → New deployment → type Web app → Execute as **Me** → Who has access **Anyone** → Deploy, and allow the Gmail permission Google asks for. Copy the web app URL.
5. In Netlify set `KIT_MAIL_URL` (that URL) and `KIT_MAIL_SECRET` (the same secret), then redeploy.
6. Test with Razorpay **test** keys: buy one kit with your own email. The page should show "Open your … kit", the email should arrive within a minute, and Telegram should say "Kit emailed to the buyer automatically".
If Telegram stays silent, Netlify → Logs → Functions → kit-webhook shows `ops_alert_failed` with Telegram's reason.

## Verified buyer reviews (22 Dec 2026, OFF until Akhil switches it on)

**What:** each paid kit order can get one review from its buyer. The kit email can carry a private link (`/review/?p=<payment id>&t=<HMAC token>`); the buyer picks 1-5 stars, writes an optional line and an optional name, and ticks "Show my review on the Kalpa Labs site" if they want it shown. Every rating is shown, low ones too; nothing is shown without the tick; the same link changes or deletes it. Rules: `/reviews-policy`. Code: `00-hq/site/netlify/functions/_reviews/`, `review/`, `03-kits/shop/reviews.js`; tests `00-hq/site/tests/reviews.test.mjs`.

**The ask (written by the mailer itself, added under the receipt lines of the same kit email; Apps Script has no delayed send without an extra trigger and a stored list of buyer emails, so the words ask the buyer to rate it after a few days of use):**
> After you have used the kit for a few days, would you tell other buyers what you think? Any rating is welcome, high or low, and it is completely up to you.
> Rate the kit: <link>
> This link is only for your order. You can change or delete your review with it at any time.

### Akhil: switch it on (laptop, about 15 min, only after you approve the words above)
1. Netlify → Environment variables (Functions scope): `REVIEW_SECRET` = 32+ random characters (a password manager's generator). Without it the review pages answer "not open yet".
2. Apps Script: paste the new `03-kits/delivery/kit-mailer.gs` into Code.gs, then Deploy → Manage deployments → edit → Version: New version → Deploy (the URL stays the same).
3. Netlify: `REVIEWS_ASK` = `on`, then redeploy. Any other value, or none, keeps the ask out of the email.
4. Optional, only if ever needed: `REVIEWS_HIDDEN` = payment IDs, comma-separated, to hide a review for abuse, personal data or illegal content (never for a low rating); `REVIEWS_INSIDERS` = payment IDs of people who work with Kalpa Labs (their review is labelled). Each needs a redeploy.

## Older design (Cloudflare, not wired)

**Flow:** buyer pays on a Razorpay Payment Page → Razorpay calls `POST /api/razorpay-webhook` → we verify the signature and log the order in Cloudflare KV → the buyer is sent to `/kits/thanks/?razorpay_payment_id=…` → that page shows the "Make a copy" link and a guide PDF stamped with the buyer's email and payment ID.

**Code:** `05-deals/site/src/lib/delivery.ts` (logic) and `05-deals/site/functions/api/*` (Cloudflare Pages Functions).

**Tests:** `npm test` in `05-deals/site` (30 tests, fake payloads only). They cover:
- forged, wrong and tampered signatures
- duplicate events
- a ₹1 payment for a ₹199 kit going to review, not delivery; the early-bird price accepted only while the offer is on
- a refund closing the order, even when a captured event comes later
- product found from notes or from the page title
- status and copy link only for paid orders
- the stamp on every page of the guide

**Rules followed (Razorpay docs):**
- verify the raw body with HMAC-SHA256;
- de-duplicate with `x-razorpay-event-id`;
- deliver only on `payment.captured` / `order.paid`; `payment.refunded` / `refund.processed` close the order for good;
- the amount must equal the page price;
- the buyer ticked "18 or older, or parent/guardian" (`notes.age_consent`, A175); no tick → review, no copy link.

## Akhil: switch it on (20 min, after Razorpay KYC and C10 Cloudflare Pages)
1. Cloudflare → Workers & Pages → KV → create a namespace `kits`. In the Pages project → Settings → Functions → KV bindings, add `KITS_KV` = `kits`.
2. Razorpay → each kit's Payment Page:
   - add a hidden note, or put the kit name in the page title, exactly as on the site (for example "GATE 2027 Final-120-Days Tracker (Kit Pro)");
   - set **Redirect after payment** to `https://<your site>/kits/thanks/`.
   - add a **required** field named exactly `age_consent` (A175, DPDP), labelled "I am 18 or older, or I am the parent or guardian buying for a student under 18", with the answer `yes`. A payment without it is held for review, not delivered.
3. Razorpay → Settings → Webhooks → add `https://<your site>/api/razorpay-webhook`, events `payment.captured`, `order.paid`, `payment.refunded` and `refund.processed`, and make a secret there.
4. Cloudflare Pages → Settings → Environment variables (encrypted):
   - `RAZORPAY_WEBHOOK_SECRET` = that secret;
   - `KIT_COPY_URLS` = `{"gate-2027:kit":"…/copy","gate-2027:pro":"…/copy","upsc-2027:kit":"…/copy","upsc-2027:pro":"…/copy","tax-sip-2026-27:kit":"…/copy"}` (replace each `…/copy` with that sheet's copy link; a paid kit without one shows the PDF and "We'll email your sheet link").
   - Never paste these into a chat.
5. Nothing emails you about orders yet. Orders a human must handle (amount or consent wrong, or no copy link set) are in the `kits` KV namespace under keys `review:pay_…`: check them daily.
6. Test in Razorpay **Test mode** with a test card: the thank-you page should show the kit within seconds.
