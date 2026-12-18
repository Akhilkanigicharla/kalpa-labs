// POST /apps/api/webhook : Razorpay's webhook for the app checkout (sale written down when the tab closed; refund or lost
// dispute ends the unlock). Logic and tests: _apps/webhook.mjs. Off (503) until Akhil adds this URL in Razorpay → Webhooks
// and RAZORPAY_WEBHOOK_SECRET is set in Netlify.
// Input cap: razorpayAppWebhook() answers 413 when the body's text .length > 64000 (MAX_BODY). No per-IP limit: every call
// must carry Razorpay's HMAC signature, checked before any work.
import { razorpayAppWebhook } from "./_apps/webhook.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req) => razorpayAppWebhook(req, { store: await appStore() });
export const config = { path: "/apps/api/webhook", method: "POST" };
