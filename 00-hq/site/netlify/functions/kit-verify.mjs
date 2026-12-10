// POST /kits/api/verify : checks Razorpay's signature (HMAC-SHA256 of order_id|payment_id) and that the payment is captured.
import { verifyPayment } from "./_kits/pay-core.mjs";
export default async (req) => verifyPayment(req);
export const config = { path: "/kits/api/verify", method: "POST" };
