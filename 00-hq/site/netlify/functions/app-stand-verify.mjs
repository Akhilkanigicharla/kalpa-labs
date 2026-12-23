// POST /apps/api/stand-verify : checks Razorpay's signature and the captured amount, writes the sale down, tells Akhil.
// Input cap: readJson() in _apps/stand.mjs refuses a body whose text .length > 3000 (MAX), and checkStand() caps every field.
// Rate limit: standVerify() answers 429 past 20 tries a minute per visitor (per function copy).
import { standVerify } from "./_apps/stand.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => standVerify(req, { ip: context.ip, store: await appStore() });
export const config = { path: "/apps/api/stand-verify", method: "POST" };
