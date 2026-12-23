// POST /apps/api/unlock : the app asks whether the unlock stored in this browser was signed by the server (APP_UNLOCK_SECRET)
// and is still running. Answers {ok:true,item,exp} or {ok:false}; 503 until Akhil sets the secret. No Razorpay call, no PII.
// Input cap: readJson() in _apps/pay-core.mjs refuses a body whose text .length > 2000.
// Rate limit: checkUnlock() answers 429 past PAGE_LIMIT checks a minute per visitor (per function copy).
import { checkUnlock } from "./_apps/pay-core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => checkUnlock(req, { ip: context.ip, store: await appStore() });
export const config = { path: "/apps/api/unlock", method: "POST" };
