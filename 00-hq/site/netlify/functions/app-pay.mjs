// GET /apps/pay/:item/ : the checkout page for a Kalpa app offer (Razorpay Standard Checkout). Logic and tests: _apps/pay-core.mjs.
// Rate limit: payPage() answers 429 past PAGE_LIMIT page loads a minute per visitor (per function copy).
import { payPage } from "./_apps/pay-core.mjs";
export default async (req, context) => payPage(String(context.params.item || "").slice(0, 40), { ip: context.ip });
export const config = { path: ["/apps/pay/:item", "/apps/pay/:item/"], method: "GET" };
