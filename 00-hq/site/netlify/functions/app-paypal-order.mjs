// POST /apps/api/paypal-order : starts a PayPal payment for an app offer sold outside India; answers {approve} (PayPal's page).
// Amount and currency come from _apps/catalog.json only. Off (503) until PAYPAL_CLIENT_ID / PAYPAL_CLIENT_SECRET are set.
// Input cap: readJson() in _apps/pay-core.mjs refuses a body whose text .length > 2000.
// Rate limit: createPaypal() answers 429 past LIMIT tries a minute per visitor (per function copy).
import { createPaypal } from "./_apps/pay-core.mjs";
export default async (req, context) => createPaypal(req, { ip: context.ip, country: context.geo && context.geo.country ? context.geo.country.code : "" });
export const config = { path: "/apps/api/paypal-order", method: "POST" };
