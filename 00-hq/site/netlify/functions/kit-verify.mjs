// POST /kits/api/verify : checks Razorpay's signature (HMAC-SHA256 of order_id|payment_id) and that the payment is captured.
// Input cap: readJson() in _kits/pay-core.mjs refuses a body whose text .length > 2000.
// Rate limit: verifyPayment() answers 429 past LIMIT tries a minute per visitor (per function copy).
import { verifyPayment } from "./_kits/pay-core.mjs";
export default async (req, context) => verifyPayment(req, { ip: context.ip });
export const config = { path: "/kits/api/verify", method: "POST" };
