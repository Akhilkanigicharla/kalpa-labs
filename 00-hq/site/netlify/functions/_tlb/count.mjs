// Tab Lifeboat visit counter (24 Dec 2026, Akhil: "show me real traffic"). First-party and cookie-free: no third-party
// script, no cookie, nothing kept in the browser, no IP and no ID stored. Each hit is one empty blob whose key holds
// only the day, the event, the page name and the link's source tag, so counting is a key listing and two hits never race.
//   POST /tab-lifeboat/api/hit   {"e":"view"|"store","p":"<page>","s":"<source>","c":"<campaign>"}  -> 204
//   GET  /tab-lifeboat/api/stats?days=7                                                             -> totals per day
// The stats are public on purpose: they are only counts (no person in them), like a public download counter.
export const EVENTS = new Set(["view", "store"]);
export const PAGES = new Set(["home", "compare", "switch-onetab", "switch-session-buddy", "privacy", "terms", "invite",
  "uninstall", "guide", "map-story", "chart-story", "other"]);
// 1 Jan 2027: the Map Story and Chart Story pages use the same counter (stories-count.js); on them "store" counts a click on a
// Buy button (/apps/pay/...), so the scorecard reads their views and buy clicks per page (goal: Rs 50,000 of sales by March).
const TAG = /^[a-z0-9][a-z0-9_.-]{0,31}$/;
export const MAX_BODY = 400;
export const KEEP_DAYS = 365;   // the privacy page says counts are kept up to 12 months: hits now and then clear older days
const BOT = /bot|crawl|spider|slurp|preview|headless|lighthouse|pagespeed|facebookexternalhit|embedly|curl|wget|python|node-fetch|go-http/i;

/** One clean tag: lower case, only a-z 0-9 _ . -, at most 32 characters; anything else is "direct" or "other". */
export function tag(v, empty = "direct") {
  if (v == null || v === "") return empty;
  const t = String(v).trim().toLowerCase().replace(/\s+/g, "-").slice(0, 32);
  return TAG.test(t) ? t : "other";
}

export const dayOf = (now) => new Date(now).toISOString().slice(0, 10);

/** Turns a request body into a blob key prefix, or null when the hit is not one we count. */
export function hitKey(body, { now = Date.now(), ua = "" } = {}) {
  if (!body || typeof body !== "object" || Array.isArray(body)) return null;
  if (BOT.test(ua || "")) return null;
  const e = String(body.e || "");
  if (!EVENTS.has(e)) return null;
  const p = PAGES.has(String(body.p)) ? String(body.p) : "other";
  return `d/${dayOf(now)}/${e}/${p}/${tag(body.s)}/${tag(body.c, "none")}`;
}

/** Adds up hit keys into {days:[{day, view, store, sources:{src:{view,store}}, pages:{page:{view,store}}}], total}. */
export function summarise(keys, days, now = Date.now()) {
  const want = new Set(Array.from({ length: days }, (_, i) => dayOf(now - i * 86_400_000)));
  const by = new Map();
  for (const k of keys) {
    const [d, day, e, p, s] = k.split("/");
    if (d !== "d" || !want.has(day) || !EVENTS.has(e)) continue;
    const row = by.get(day) || { day, view: 0, store: 0, sources: {}, pages: {} };
    row[e] += 1;
    (row.sources[s] ||= { view: 0, store: 0 })[e] += 1;
    (row.pages[p] ||= { view: 0, store: 0 })[e] += 1;
    by.set(day, row);
  }
  const out = [...want].sort().reverse().map((day) => by.get(day) || { day, view: 0, store: 0, sources: {}, pages: {} });
  return { days: out, total: { view: out.reduce((a, r) => a + r.view, 0), store: out.reduce((a, r) => a + r.store, 0) } };
}

const noStore = { "cache-control": "no-store" };
const json = (obj, status = 200, extra = {}) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", ...noStore, ...extra } });

/** POST handler. store = {set(key)}; limited(ip) = true when this visitor sent too many hits this minute (kept in memory). */
export async function hit(req, { store, limited = () => false, ip, now = Date.now(), rnd = Math.random } = {}) {
  if (req.method !== "POST") return json({ state: "bad" }, 405, { allow: "POST" });
  if (req.headers.get("sec-gpc") === "1" || req.headers.get("dnt") === "1") return new Response(null, { status: 204, headers: noStore });
  if (limited(ip)) return json({ state: "slow-down" }, 429, { "retry-after": "60" });
  const text = await req.text();
  if (text.length > MAX_BODY) return json({ state: "bad" }, 413);
  let body; try { body = JSON.parse(text); } catch { return json({ state: "bad" }, 400); }
  const key = hitKey(body, { now, ua: req.headers.get("user-agent") || "" });
  if (key && store) {
    const rand = Math.random().toString(36).slice(2, 10);
    try { await store.set(`${key}/${now.toString(36)}${rand}`); } catch { /* a lost count never breaks the page */ }
    if (store.del && store.list && rnd() < 0.02) await prune(store, now).catch(() => {});
  }
  return new Response(null, { status: 204, headers: noStore });
}

/** Deletes the counts of the 7 days just past the keep limit (run now and then by a hit, so nothing needs a timer). */
export async function prune(store, now = Date.now()) {
  let n = 0;
  for (let i = KEEP_DAYS; i < KEEP_DAYS + 7; i++) for (const k of await store.list(`d/${dayOf(now - i * 86_400_000)}/`)) { await store.del(k); n++; }
  return n;
}

/** GET handler. store = {list(prefix) -> keys[]}. */
export async function stats(req, { store, now = Date.now() } = {}) {
  if (req.method !== "GET") return json({ state: "bad" }, 405, { allow: "GET" });
  const n = Math.min(Math.max(parseInt(new URL(req.url).searchParams.get("days") || "7", 10) || 7, 1), 31);
  if (!store) return json({ state: "not-set-up" }, 503);
  const keys = [];
  for (let i = 0; i < n; i++) keys.push(...(await store.list(`d/${dayOf(now - i * 86_400_000)}/`)));
  return json({ ...summarise(keys, n, now), from: "kalpalabs.dpdns.org/tab-lifeboat", counted: "page views and Chrome Web Store button clicks; bots and Do Not Track visits not counted" },
    200, { "cache-control": "public, max-age=300" });
}

/** Netlify Blobs wrapper: each hit is an empty blob, a listing counts them. */
export async function countStore() {
  const { getStore } = await import("@netlify/blobs");
  const st = getStore({ name: "tl-visits" });
  return {
    set: (k) => st.set(k, ""),
    list: async (prefix) => { const { blobs } = await st.list({ prefix }); return blobs.map((b) => b.key); },
    del: (k) => st.delete(k),
  };
}
