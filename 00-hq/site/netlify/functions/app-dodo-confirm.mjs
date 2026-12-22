// POST /apps/api/dodo-confirm : after the buyer paid on Dodo and came back; asks Dodo for the payment (succeeded, this offer's own
// Dodo product), writes the sale down and returns the signed unlock (payment ID dd_...). Input cap: readJson() refuses a body
// whose text .length > 2000. Rate limit: confirmDodo() answers 429 past LIMIT tries a minute per visitor (per function copy).
import { confirmDodo } from "./_apps/pay-core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => confirmDodo(req, { ip: context.ip, store: await appStore() });
export const config = { path: "/apps/api/dodo-confirm", method: "POST" };
