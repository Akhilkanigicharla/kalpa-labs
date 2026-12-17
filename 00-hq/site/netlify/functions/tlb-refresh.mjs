// POST /tlb/api/refresh {key} : the extension swaps its licence key for the newest one after a renewal, or learns that a
// purchase was refunded. It sends only the key (licence id, plan, dates): never tabs. Only extension pages get CORS.
import { blobStore, extCors, json, limited, redeem, refresh, settings } from "./_tlb/core.mjs";
export async function refreshKey(req, { env = process.env, store, ip } = {}) {
  const cors = extCors(req.headers.get("origin"), settings(env).extIds);
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (limited(ip, "tlb-refresh", 30)) return json({ state: "slow-down" }, 429, cors);
  const s = settings(env); if (s.missing.length) return json({ state: "not-set-up" }, 503, cors);
  const text = await req.text(); if (text.length > 2000) return json({ state: "bad-key" }, 413, cors);
  let body; try { body = JSON.parse(text); } catch { return json({ state: "bad-key" }, 400, cors); }
  store ??= await blobStore();
  return json(typeof body?.dodoKey === "string" ? await redeem(store, body.dodoKey) : await refresh(s, store, body?.key), 200, cors);
}
export default async (req, context) => refreshKey(req, { ip: context.ip });
export const config = { path: "/tlb/api/refresh", method: ["POST", "OPTIONS"] };
