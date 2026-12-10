// GET /kits/pay/:kit/ : the kit's checkout page (Razorpay Standard Checkout). Logic and tests: _kits/pay-core.mjs.
// Rate limit: payPage() answers 429 past LIMIT page loads a minute per visitor (per function copy).
import { payPage } from "./_kits/pay-core.mjs";
export default async (req, context) => payPage(String(context.params.kit || "").slice(0, 40), { ip: context.ip });
export const config = { path: ["/kits/pay/:kit", "/kits/pay/:kit/"], method: "GET" };
