// PinVeil Phone Veil relay (22 Dec 2026). Carries ONE encrypted keypad layout per pairing room from the shared screen
// to the user's phone. The key lives only in the QR code's #fragment, which browsers never send, so this server stores
// ciphertext it cannot read: no PIN, no taps, no layout in the clear. Rooms are 128-bit random ids and expire after
// 10 minutes. Sequence numbers only go up, so an old message can't be replayed over a newer one.
// POST /pinveil/api/relay {r, s, c}  -> 204   (r: 32 hex, s: 0-100000, c: base64url ciphertext up to 1024 chars)
// GET  /pinveil/api/relay?r=&after= -> 200 {s, c} when newer than `after`, else 204
const ROOM = /^[0-9a-f]{32}$/, CT = /^[A-Za-z0-9_-]{24,1024}$/;
export const TTL_MS = 10 * 60_000, MAX_SEQ = 100_000, LIMIT = 300;   // 300 calls a minute per visitor: polling twice a second + taps
const hits = new Map();

export const json = (status, obj) => new Response(obj === null ? null : JSON.stringify(obj), {
  status, headers: { ...(obj === null ? {} : { "content-type": "application/json; charset=utf-8" }), "cache-control": "no-store", "x-content-type-options": "nosniff" } });

export function limited(ip, now = Date.now()) {
  const k = ip || "?", t = (hits.get(k) || []).filter((x) => now - x < 60_000);
  t.push(now); hits.set(k, t);
  // Trim without wiping everyone's count (pen test F5): idle keys first, then light ones, then the oldest.
  if (hits.size > 5000) for (const pass of [(v) => now - v[v.length - 1] >= 60_000, (v) => v.length <= 2, () => true])
    for (const [key, v] of hits) { if (hits.size <= 4000) break; if (pass(v)) hits.delete(key); }
  return t.length > LIMIT;
}
export const _reset = () => hits.clear();

export async function pvStore() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "pinveil-relay", consistency: "strong" }); }
  catch { return null; }
}

export async function relay(req, { ip, store, now = Date.now() } = {}) {
  if (req.url.length > 300) return json(414, { error: "That link is too long." });
  if (limited(ip, now)) return json(429, { error: "Too many requests. Wait a minute." });
  if (!store) return json(503, { error: "Phone pairing is resting. Use Earphones instead." });
  const u = new URL(req.url);
  if (req.method === "GET") {
    const r = u.searchParams.get("r") || "", after = Number(u.searchParams.get("after") ?? -1);
    if (!ROOM.test(r) || !Number.isInteger(after) || after < -1 || after > MAX_SEQ) return json(400, { error: "Bad pairing code." });
    const got = await store.get("room/" + r, { type: "json" });
    if (!got || now - got.t > TTL_MS || got.s <= after) return json(204, null);
    return json(200, { s: got.s, c: got.c });
  }
  if (req.method !== "POST") return json(405, { error: "Use GET or POST." });
  if (!/^application\/json\b/.test(req.headers.get("content-type") || "")) return json(415, { error: "Send JSON." });
  if (Number(req.headers.get("content-length") || 0) > 1200) return json(413, { error: "Too big." });
  const raw = await readCapped(req, 1200);           // never holds more than 1,200 bytes, whatever the sender claims (pen test F7)
  if (raw === null) return json(413, { error: "Too big." });
  let b; try { b = JSON.parse(raw); } catch { return json(400, { error: "Bad JSON." }); }
  if (!b || typeof b !== "object" || Array.isArray(b)) return json(400, { error: "Bad message." });
  if (!ROOM.test(b.r) || !Number.isInteger(b.s) || b.s < 0 || b.s > MAX_SEQ || typeof b.c !== "string" || !CT.test(b.c))
    return json(400, { error: "Bad message." });
  const key = "room/" + b.r, old = await store.get(key, { type: "json" });
  if (old && now - old.t <= TTL_MS && b.s <= old.s) return json(409, { error: "Old message." });
  await store.setJSON(key, { s: b.s, c: b.c, t: now });
  return json(204, null);
}

async function readCapped(req, max) {
  if (!req.body) return "";
  const reader = req.body.getReader(), parts = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > max) { reader.cancel().catch(() => {}); return null; }
    parts.push(value);
  }
  return Buffer.concat(parts).toString("utf8");
}
