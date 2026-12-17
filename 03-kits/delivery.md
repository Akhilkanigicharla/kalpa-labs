# Kit delivery (A21 · K-06)

> **Not the current flow (audit 13 Dec 2026).** Since 10 Dec 2026 kits are sold through the Netlify checkout (`00-hq/site/netlify/functions/kit-order.mjs`, `kit-verify.mjs`, logic in `_kits/pay-core.mjs`) and Akhil emails each kit by hand within 24 hours (root `CLAUDE.md`, b3 `CLAUDE.md`). The Cloudflare webhook flow below is not wired to that checkout; it is kept as the design for automatic delivery later. Since 17 Dec 2026 the Netlify checkout has its own webhook, `/kits/api/webhook` (`_kits/webhook.mjs`): it checks Razorpay's signature and sends Akhil one Telegram line per sale (masked email); it does nothing until `RAZORPAY_WEBHOOK_SECRET`, `OPS_ALERT_BOT_TOKEN` and `OPS_ALERT_CHAT_ID` are set in Netlify.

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
