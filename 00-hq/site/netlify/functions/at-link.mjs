// POST /agent-team/api/link : a 10-minute signed download link for a paid, unrefunded Agent Team Template (see _agentteam/core.mjs).
// Input cap: readJson() in _mapstory/core.mjs answers 413 when the body is over 4000 characters; the unlock is shape-checked
// (item, pid, exp, 64-hex sig) by checkUnlock() in _apps/pay-core.mjs. Rate limit: 20 a minute per visitor.
import { makeLink } from "./_agentteam/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => makeLink(req, { ip: context.ip, salesStore: await appStore() });
export const config = { path: "/agent-team/api/link", method: "POST" };
