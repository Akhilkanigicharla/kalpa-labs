// POST /map-story/api/claim : binds one paid video unlock to one brief, once (see _mapstory/core.mjs).
// Input cap: readJson() in _mapstory/core.mjs answers 413 when the body's text .length > 4000 (MAX_BODY); fields are type-checked and allow-listed there.
// brief must be 24 hex characters (BRIEF_ID); the unlock is shape-checked by checkUnlock(). Rate limit: 20 a minute per visitor.
import { claimBrief, msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => claimBrief(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/map-story/api/claim", method: "POST" };
