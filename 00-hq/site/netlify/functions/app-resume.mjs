// POST /apps/api/resume : finishes a payment whose page closed, from the order this browser started. Logic and tests: _apps/resume.mjs.
// Input cap: readJson() refuses a body over 2,000 characters. Rate limit: 30 checks a minute per visitor (per function copy).
import { resumeOrder } from "./_apps/resume.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => resumeOrder(req, { ip: context.ip, store: await appStore() });
export const config = { path: "/apps/api/resume", method: "POST" };
