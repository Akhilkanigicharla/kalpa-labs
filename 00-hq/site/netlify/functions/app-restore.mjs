// POST /apps/api/restore : {payment_id, unlocks}. Asks Razorpay again (captured, amount, currency, item of its order) and gives
// back the same signed unlock, for a buyer whose page closed, who cleared data or changed phone (audit 17 Dec 2026, fix 2).
// Input cap: readJson() in _apps/pay-core.mjs refuses a body whose text .length > 2000.
// Rate limit: restoreUnlock() answers 429 past 10 tries a minute per visitor (per function copy).
import { restoreUnlock } from "./_apps/pay-core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => restoreUnlock(req, { ip: context.ip, store: await appStore() });
export const config = { path: "/apps/api/restore", method: "POST" };
