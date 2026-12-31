// Ledger Peaks server side (23 Dec 2026). The X-ray itself runs in the buyer's browser; only two things live here:
//   GET  /ledger-peaks/api/prices   the live model price table (LiteLLM MIT price file + OpenRouter public models API),
//                                   normalised by 06-finops/src/feed/normalise.mjs, cached 12 h in Netlify Blobs
//   POST /ledger-peaks/api/pack     {unlock}: the paid audit pack text, only for a signed, unrefunded "ledgerpeaks" unlock
//                                   (checked by the app checkout, _apps/pay-core.mjs checkUnlock)
// No usage data, prompt or file reaches this server. Off switch: LP_PACK_ON=no answers 503 without a deploy of new code.
import { build, SOURCES } from "../../../../../06-finops/src/feed/normalise.mjs";
import { pack } from "../../../../../06-finops/src/pack/content.mjs";
import { checkUnlock, limited, PAGE_LIMIT, SUPPORT } from "../_apps/pay-core.mjs";

export const CACHE_MS = 12 * 3600_000;
export const MAX_BODY = 2000;
const MAX_SRC = 30 * 1024 * 1024;
const KEY = "prices:v1";

export const json = (status, obj, extra = {}) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "x-content-type-options": "nosniff", "cache-control": "no-store", ...extra } });

export async function lpStore() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "ledgerpeaks", consistency: "strong" }); }
  catch { return null; }
}

async function getJson(url, fetchImpl, ms = 9000) {
  try {
    const r = await fetchImpl(url, { signal: AbortSignal.timeout(ms), headers: { accept: "application/json" } });
    if (!r.ok) return null;
    const t = await r.text();
    return t.length > MAX_SRC ? null : JSON.parse(t);
  } catch { return null; }
}

// One refresh at a time per function copy; callers during a refresh get the cached table.
let refreshing = null;

export async function prices(req, { ip, store = null, fetchImpl = fetch, now = Date.now() } = {}) {
  if (req.method !== "GET") return json(405, { error: "Use GET." });
  if (limited(ip, Date.now(), "lp-prices", PAGE_LIMIT)) return json(429, { error: "Too many requests. Please wait a minute." }, { "retry-after": "60" });
  let cached = null;
  try { cached = store && await store.get(KEY, { type: "json" }); } catch { cached = null; }
  const fresh = cached && now - Date.parse(cached.built_at) < CACHE_MS;
  if (!fresh) {
    refreshing ||= (async () => {
      const [litellm, openrouter] = await Promise.all([getJson(SOURCES[0].url, fetchImpl), getJson(SOURCES[1].url, fetchImpl)]);
      try {
        const t = build({ litellm, openrouter, now: new Date(now), fx: (cached && cached.fx) || null, prev: cached });
        if (cached && Object.keys(t.m).length < Object.keys(cached.m).length / 2) return cached;   // a broken source never wipes prices
        try { if (store) await store.setJSON(KEY, t); } catch { /* serve it anyway */ }
        return t;
      } catch { return cached; }
    })().finally(() => { refreshing = null; });
    cached = await refreshing;
  }
  if (!cached) return json(503, { error: "Live prices are not available right now. The page uses its dated copy." });
  return json(200, cached, { "cache-control": "public, max-age=900" });
}

export async function readJson(req) {
  if (!(req.headers.get("content-type") || "").includes("application/json")) return null;
  if (Number(req.headers.get("content-length") || 0) > MAX_BODY) return null;
  const t = await req.text();
  if (t.length > MAX_BODY) return null;
  try { const v = JSON.parse(t); return v && typeof v === "object" && !Array.isArray(v) ? v : null; } catch { return null; }
}

export async function packFor(req, { env = process.env, ip, store = null, fetchImpl = fetch } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (String(env.LP_PACK_ON || "yes").toLowerCase() === "no") return json(503, { error: `The audit pack is paused for a moment. Write to ${SUPPORT} if you need it now.` });
  if (limited(ip, Date.now(), "lp-pack", 20)) return json(429, { error: "Too many tries. Please wait a minute." }, { "retry-after": "60" });
  const b = await readJson(req);
  if (!b || !b.unlock || typeof b.unlock !== "object") return json(400, { error: "That unlock is not complete." });
  const r = await checkUnlock(new Request("https://local/apps/api/unlock", { method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ unlock: b.unlock }) }), { env, ip, store, fetchImpl });
  const j = await r.json().catch(() => ({}));
  if (r.status === 503) return json(503, { error: "Unlocks are not switched on yet." });
  if (j.ok !== true || j.item !== "ledgerpeaks") {
    return json(403, { ok: false, refunded: !!j.refunded, error: j.refunded ? `This payment was refunded, so the pack is closed. Questions? ${SUPPORT}` : `We could not confirm this unlock. Restore it with your payment ID, or write to ${SUPPORT}.` });
  }
  return json(200, { ok: true, pack: pack() });
}
