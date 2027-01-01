// GET /map-story/api/video?p=&k= : the finished MP4, streamed (see _mapstory/core.mjs). Rate limit: 30 a minute per visitor.
// Input cap: authed() in _mapstory/core.mjs refuses a link whose .length > 2000 (MAX_URL) and any p/k that fail the payment ID / 32-hex key patterns.
import { videoFile, msStore } from "./_mapstory/core.mjs";
import { appStore } from "./_apps/sales.mjs";
export default async (req, context) => videoFile(req, { ip: context.ip, store: await msStore(), salesStore: await appStore() });
export const config = { path: "/map-story/api/video", method: "GET" };
