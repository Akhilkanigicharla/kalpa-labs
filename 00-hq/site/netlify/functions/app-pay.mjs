// GET /apps/pay/:item/ : the checkout page for a Kalpa app offer (Razorpay in India, Dodo Payments for buyers outside India once set up, PayPal as the fallback; by
// the visitor's country from Netlify geolocation). Logic and tests: _apps/pay-core.mjs.
// Rate limit: payPage() answers 429 past PAGE_LIMIT page loads a minute per visitor (per function copy).
import { payPage } from "./_apps/pay-core.mjs";
export default async (req, context) => payPage(String(context.params.item || "").slice(0, 40), { ip: context.ip, country: context.geo && context.geo.country ? context.geo.country.code : "" });
export const config = { path: ["/apps/pay/:item", "/apps/pay/:item/"], method: "GET" };
