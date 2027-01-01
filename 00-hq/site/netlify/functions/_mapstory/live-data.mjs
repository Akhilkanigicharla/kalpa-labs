// Live country data for Map Story Studio: GET /map-story/api/data?ind=<indicator>&iso=<ISO3|all>
// A small, allow-listed proxy to the World Bank Indicators API v2 (no key; data licence CC BY 4.0, so the source travels with
// every answer and the studio writes it into the video credit). The browser only ever talks to our own origin (CSP
// connect-src 'self'). Latest non-empty value per country (mrnev=1).
// Limits: 60 requests a minute per visitor; 8 s upstream timeout; upstream body over 2 MB refused; 6 h memory cache per
// function copy + 24 h CDN cache; if the World Bank is down, an answer up to 7 days old is served and marked stale.
import { limited } from "../_apps/pay-core.mjs";

export const INDICATORS = Object.freeze({
  "SP.POP.TOTL": { label: "Population", unit: "" },
  "NY.GDP.MKTP.CD": { label: "GDP (current US$)", unit: "$" },
  "NY.GDP.PCAP.CD": { label: "GDP per person (US$)", unit: "$" },
  "SP.DYN.LE00.IN": { label: "Life expectancy", unit: "years" },
  "SP.URB.TOTL.IN.ZS": { label: "People in cities", unit: "%" },
  "AG.LND.FRST.ZS": { label: "Forest cover", unit: "%" },
  "IT.NET.USER.ZS": { label: "Internet users", unit: "%" },
  "EG.ELC.ACCS.ZS": { label: "Access to electricity", unit: "%" },
  "SP.DYN.TFRT.IN": { label: "Births per woman", unit: "" },
  "EN.POP.DNST": { label: "People per km²", unit: "" },
});
export const SOURCE = "World Bank, World Development Indicators (CC BY 4.0)";
const API = "https://api.worldbank.org/v2";
const TTL = 6 * 3600_000, STALE = 7 * 24 * 3600_000, MAX_BYTES = 2_000_000, MAX_CACHE = 200, PER_MIN = 60;
const cache = new Map();

const reply = (status, obj, cacheable = false) => new Response(JSON.stringify(obj), {
  status,
  headers: {
    "content-type": "application/json; charset=utf-8", "x-content-type-options": "nosniff",
    "cache-control": cacheable ? "public, max-age=3600" : "no-store",
    ...(cacheable ? { "netlify-cdn-cache-control": "public, durable, s-maxage=86400, stale-while-revalidate=604800" } : {}),
  },
});

const log = (f) => console.log(JSON.stringify({ evt: "ms_data", ...f }));

// World Bank answer -> {ISO3: {v, y}}. Anything not shaped like the documented [meta, rows] is refused.
export function parseRows(body) {
  if (!Array.isArray(body) || body.length < 2 || !Array.isArray(body[1])) return null;
  const out = {};
  for (const r of body[1].slice(0, 400)) {
    const iso = r && r.countryiso3code, v = r && r.value, y = r && r.date;
    if (typeof iso === "string" && /^[A-Z]{3}$/.test(iso) && typeof v === "number" && Number.isFinite(v) && /^\d{4}$/.test(String(y))) out[iso] = { v, y: String(y) };
  }
  return out;
}

export async function liveData(req, { ip, fetchImpl = fetch, now = Date.now(), store = cache } = {}) {
  if (req.url.length > 300) return reply(414, { error: "That request is too long." });
  if (limited(ip, now, "msdata", PER_MIN)) return reply(429, { error: "Too many data requests. Please wait a minute." });
  const u = new URL(req.url), ind = u.searchParams.get("ind") || "", iso = (u.searchParams.get("iso") || "").toUpperCase();
  if (!Object.hasOwn(INDICATORS, ind)) return reply(400, { error: "That data set is not available." });
  if (iso !== "ALL" && !/^[A-Z]{3}$/.test(iso)) return reply(400, { error: "Give a three-letter country code, like IND." });
  const key = `${ind}|${iso}`, hit = store.get(key);
  if (hit && now - hit.at < TTL) return reply(200, hit.body, true);
  const url = `${API}/country/${iso === "ALL" ? "all" : iso}/indicator/${ind}?format=json&mrnev=1&per_page=400`;
  const t0 = Date.now();
  let values = null, status = 0;
  try {
    const r = await fetchImpl(url, { signal: AbortSignal.timeout(8000), headers: { accept: "application/json" } });
    status = r.status;
    const text = r.ok ? await r.text() : "";
    if (r.ok && text.length <= MAX_BYTES) values = parseRows(JSON.parse(text));
  } catch { values = null; }
  log({ ind, iso, status, ms: Date.now() - t0, ok: !!values });
  if (!values) {
    if (hit && now - hit.at < STALE) return reply(200, { ...hit.body, stale: true });
    return reply(502, { error: "Live data is not answering right now. Your typed numbers still work; try again in a minute." });
  }
  const meta = INDICATORS[ind];
  const body = { ind, label: meta.label, unit: meta.unit, source: SOURCE, source_url: `https://data.worldbank.org/indicator/${ind}`, fetched: new Date(now).toISOString() };
  if (iso === "ALL") body.values = values;
  else if (values[iso]) Object.assign(body, { iso, v: values[iso].v, y: values[iso].y });
  else return reply(404, { error: "The World Bank has no recent figure for that country." });
  if (store.size >= MAX_CACHE) store.delete(store.keys().next().value);
  store.set(key, { at: now, body });
  return reply(200, body, true);
}
