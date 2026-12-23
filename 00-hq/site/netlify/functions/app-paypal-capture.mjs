// POST /apps/api/paypal-capture : after the buyer approved on PayPal; captures once, checks amount, currency and item, writes
// the sale down, and returns the signed unlock. Input cap: readJson() refuses a body whose text .length > 2000.
// Rate limit: capturePaypal() answers 429 past LIMIT tries a minute per visitor (per function copy).
import { capturePaypal } from "./_apps/pay-core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => capturePaypal(req, { ip: context.ip, store: await appStore() });
export const config = { path: "/apps/api/paypal-capture", method: "POST" };
