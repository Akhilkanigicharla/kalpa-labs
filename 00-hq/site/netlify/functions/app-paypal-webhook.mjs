// POST /apps/api/paypal-webhook : PayPal's webhook for the app checkout. Logic and tests: _apps/webhook.mjs.
// Off (503) until Akhil sets PAYPAL_CLIENT_ID, PAYPAL_CLIENT_SECRET and PAYPAL_WEBHOOK_ID in Netlify.
// Input cap: paypalAppWebhook() answers 413 when the body's text .length > 64000 (MAX_BODY). No per-IP limit: each event is
// checked with PayPal's own verify-webhook-signature call before any work.
import { paypalAppWebhook } from "./_apps/webhook.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req) => paypalAppWebhook(req, { store: await appStore() });
export const config = { path: "/apps/api/paypal-webhook", method: "POST" };
