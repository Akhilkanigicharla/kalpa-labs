// GET /map-story/api/video?p=&k= : the finished MP4, streamed (see _mapstory/core.mjs). Rate limit: 30 a minute per visitor.
import { videoFile, msStore } from "./_mapstory/core.mjs";
export default async (req, context) => videoFile(req, { ip: context.ip, store: await msStore() });
export const config = { path: "/map-story/api/video", method: "GET" };
