// POST /apps/api/dodo-webhook : Dodo's webhook for app sales to EU, EEA and UK buyers. Logic and tests: _apps/webhook.mjs.
// Off (503) until Akhil sets APP_DODO_ON=yes, DODO_API_KEY and APP_DODO_WEBHOOK_SECRET in Netlify.
// Input cap: dodoAppWebhook() answers 413 when the body's text .length > 64000 (MAX_BODY). No per-IP limit: each event's
// Standard Webhooks signature is checked (and must be under 5 minutes old) before any work.
import { dodoAppWebhook } from "./_apps/webhook.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req) => dodoAppWebhook(req, { store: await appStore() });
export const config = { path: "/apps/api/dodo-webhook", method: "POST" };
