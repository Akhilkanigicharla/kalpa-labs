// POST /chart-story/api/skill {unlock}: the Chart Story skill for Claude (zip), the bonus for Chart Story Pro buyers.
// Reuses Map Story's checked helpers (unlockRefusal asks the app checkout, as /apps/api/unlock does; readJson caps the body at
// 4,000 characters) and reads the same "chart:zip" blob that /map-story/api/file serves to skill buyers, so both get the
// one tested file. Map Story's files are imported, never changed here.
import { unlockRefusal, readJson, BIG, json } from "../_mapstory/core.mjs";
import { limited, SUPPORT } from "../_apps/pay-core.mjs";

export const PRO = ["chartstory-pro"];

export async function skillZip(req, { env = process.env, store, ip, fetchImpl = fetch, now = Date.now(), salesStore = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, now, "cs-skill", 20)) return json(429, { error: "Too many downloads. Please wait a minute." });
  const b = await readJson(req);
  if (b === BIG) return json(413, { error: "That request is too large." });
  const no = await unlockRefusal(b && b.unlock, PRO,
    "We could not find Chart Story Pro on this browser. Use Restore with your payment ID.", { env, store: salesStore, ip, fetchImpl });
  if (no) return no;
  let zip = null;
  try { const r = store && await store.get("chart:zip", { type: "arrayBuffer" }); zip = r || null; } catch { zip = null; }
  if (!zip) return json(503, { error: `The download is being prepared. Please try again in an hour or write to ${SUPPORT}.` });
  return new Response(zip, { status: 200, headers: { "content-type": "application/zip", "cache-control": "private, no-store",
    "content-disposition": 'attachment; filename="chart-story-skill.zip"', "x-content-type-options": "nosniff" } });
}
