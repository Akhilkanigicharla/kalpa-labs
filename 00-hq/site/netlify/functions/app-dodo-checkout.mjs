// POST /apps/api/dodo-checkout : opens Dodo's checkout for an app offer bought from the EU, EEA or UK (Dodo is the seller of
// record and handles their VAT). Off (503) until APP_DODO_ON=yes, DODO_API_KEY and the offer's APP_DODO_PRODUCT_<OFFER> are set.
// Input cap: readJson() in _apps/pay-core.mjs refuses a body whose text .length > 2000.
// Rate limit: createDodo() answers 429 past LIMIT tries a minute per visitor (per function copy).
import { createDodo } from "./_apps/pay-core.mjs";
export default async (req, context) => createDodo(req, { ip: context.ip });
export const config = { path: "/apps/api/dodo-checkout", method: "POST" };
