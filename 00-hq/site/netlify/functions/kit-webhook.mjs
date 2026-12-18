// POST /kits/api/webhook : Razorpay's webhook for the kit checkout. Logic and tests: _kits/webhook.mjs.
// Input cap: kitWebhook() answers 413 when the body's text .length > 64000 (MAX_BODY). No per-IP limit: every call must carry
// Razorpay's HMAC signature, checked before any work, and a dropped event would be a lost sale alert.
// Off until Akhil creates the webhook in Razorpay and sets RAZORPAY_WEBHOOK_SECRET in Netlify (answers 503 until then).
// Netlify Blobs (already a site dependency) remembers which payments were told, across function copies.
import { kitWebhook } from "./_kits/webhook.mjs";
import { razorpayAppWebhook } from "./_apps/webhook.mjs";
import { appStore } from "./_apps/sales.mjs";

async function store() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "kit-webhook", consistency: "strong" }); }
  catch { return null; }   // no Blobs (local tests): memory only
}

// App payments and refund/dispute events on this same Razorpay webhook go to the app checkout's handler (18 Dec 2026).
const appHook = async (r) => razorpayAppWebhook(r, { store: await appStore() });
export default async (req) => kitWebhook(req, { store: await store(), appHook });
export const config = { path: "/kits/api/webhook", method: "POST" };
