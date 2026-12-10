// POST /kits/api/order : creates the Razorpay order; the amount comes from _kits/catalog.json, never from the browser.
import { createOrder } from "./_kits/pay-core.mjs";
export default async (req, context) => createOrder(req, { ip: context.ip });
export const config = { path: "/kits/api/order", method: "POST" };
