// POST /map-story/api/claim : binds one paid video unlock to one brief, once (see _mapstory/core.mjs).
// Input cap: 4000 characters. Rate limit: 20 a minute per visitor.
import { claimBrief, msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => claimBrief(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/map-story/api/claim", method: "POST" };
