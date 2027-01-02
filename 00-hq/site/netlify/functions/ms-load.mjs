// GET /map-story/api/load : how many paid video orders are open, as a count only (see openLoad in _mapstory/core.mjs).
// Private: needs the MS_LOAD_KEY site setting in the x-kalpa-key header, else 404. Rate limit: 30 a minute per visitor; cached a minute.
import { openLoad, msStore } from "./_mapstory/core.mjs";
export default async (req, context) => openLoad(req, { ip: context.ip, store: await msStore() });
export const config = { path: "/map-story/api/load", method: "GET" };
