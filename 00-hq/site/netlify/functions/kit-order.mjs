// POST /kits/api/order : creates the Razorpay order; the amount comes from _kits/catalog.json, never from the browser.
// Input cap: readJson() in _kits/pay-core.mjs refuses a body whose text .length > 2000.
// Rate limit: createOrder() answers 429 past LIMIT tries a minute per visitor (per function copy).
import { createOrder } from "./_kits/pay-core.mjs";
export default async (req, context) => createOrder(req, { ip: context.ip });
export const config = { path: "/kits/api/order", method: "POST" };
