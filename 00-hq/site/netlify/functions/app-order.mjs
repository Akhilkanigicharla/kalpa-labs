// POST /apps/api/order : creates the Razorpay order; amount and currency come from _apps/catalog.json, never from the browser.
// Input cap: readJson() in _apps/pay-core.mjs refuses a body whose text .length > 2000.
// Rate limit: createOrder() answers 429 past LIMIT tries a minute per visitor (per function copy).
import { createOrder } from "./_apps/pay-core.mjs";
export default async (req, context) => createOrder(req, { ip: context.ip });
export const config = { path: "/apps/api/order", method: "POST" };
