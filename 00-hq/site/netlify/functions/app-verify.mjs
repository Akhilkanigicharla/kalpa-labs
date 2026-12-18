// POST /apps/api/verify : checks Razorpay's signature (HMAC-SHA256 of order_id|payment_id), that the payment is captured for the
// right amount and currency, then returns a signed unlock the page keeps in the buyer's browser.
// Input cap: readJson() in _apps/pay-core.mjs refuses a body whose text .length > 2000.
// Rate limit: verifyPayment() answers 429 past LIMIT tries a minute per visitor (per function copy).
import { verifyPayment } from "./_apps/pay-core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => verifyPayment(req, { ip: context.ip, store: await appStore() });
export const config = { path: "/apps/api/verify", method: "POST" };
