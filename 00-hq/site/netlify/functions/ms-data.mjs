// GET /map-story/api/data?ind=&iso= : live World Bank figures for Map Story Studio (see _mapstory/live-data.mjs).
// Input cap: a URL whose .length > 300 gets 414; ind is allow-listed, iso must be three letters or "all".
// Rate limit: 60 a minute per visitor (per function copy). No visitor data is stored or logged.
import { liveData } from "./_mapstory/live-data.mjs";
export default async (req, context) => liveData(req, { ip: context.ip });
export const config = { path: "/map-story/api/data", method: "GET" };
