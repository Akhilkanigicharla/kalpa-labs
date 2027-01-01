// GET /map-story/api/load : how many paid video orders are open, as a count only (see openLoad in _mapstory/core.mjs).
// Rate limit: 30 a minute per visitor; the count is cached for a minute.
import { openLoad, msStore } from "./_mapstory/core.mjs";
export default async (req, context) => openLoad(req, { ip: context.ip, store: await msStore() });
export const config = { path: "/map-story/api/load", method: "GET" };
