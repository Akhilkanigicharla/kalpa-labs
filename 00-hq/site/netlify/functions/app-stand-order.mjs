// POST /apps/api/stand-order : checks the stand and delivery details, then starts a Razorpay order that carries them in its notes.
// Input cap: readJson() in _apps/stand.mjs refuses a body whose text .length > 3000 (MAX), and checkStand() caps every field.
// Rate limit: standOrder() answers 429 past 10 tries a minute per visitor (per function copy).
import { standOrder } from "./_apps/stand.mjs";
export default async (req, context) => standOrder(req, { ip: context.ip });
export const config = { path: "/apps/api/stand-order", method: "POST" };
