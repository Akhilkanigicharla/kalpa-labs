// Chart Story live data proxy (23 Dec 2026). GET /chart-story/api/data?src=wb|owid|sheet&...
// The browser's CSP is connect-src 'self', so public data reaches the app only through here. Safety (pen test 20, eng rows):
//   - no URL is ever taken from the request: the upstream address is BUILT here from checked parts (SSRF row);
//   - three hosts only (api.worldbank.org, ourworldindata.org, docs.google.com) plus Google's own *.googleusercontent.com
//     redirect for sheets, https only, at most 2 redirects, each checked again;
//   - 8 s timeout, 2 MB answer cap (read as a stream and cut), 30 calls a minute per visitor, query string cap 1,000;
//   - answers cached in memory (1 h World Bank / OWID, 60 s sheets) and at Netlify's CDN for the public sources.
// Answer: { csv, source, fetched } where csv is text the app parses like a pasted table.
import { limited } from "../_apps/pay-core.mjs";

export const MAX_BYTES = 2 * 1024 * 1024;
export const TIMEOUT_MS = 8000;
export const PER_MINUTE = 30;
const MAX_QUERY = 1000, MAX_LIST = 40, CACHE_MAX = 200;
const TTL = { wb: 3600_000, owid: 3600_000, sheet: 60_000 };
export const RX = {
  ind: /^[A-Za-z0-9]{1,10}(\.[A-Za-z0-9]{1,12}){0,6}$/,
  iso3: /^[A-Z]{3}$/,
  slug: /^[a-z0-9]+(-[a-z0-9]+){0,15}$/,
  entity: /^[A-Za-z][A-Za-z .,'&()-]{0,59}$/,
  pubId: /^2PACX-[A-Za-z0-9_-]{20,200}$/,
  docId: /^[A-Za-z0-9_-]{25,100}$/,
  gid: /^\d{1,12}$/,
  year: /^\d{4}$/,
};
export const HOSTS = ["api.worldbank.org", "ourworldindata.org", "docs.google.com"];
export const okRedirectHost = (h) => HOSTS.includes(h) || /^[a-z0-9-]{1,40}\.googleusercontent\.com$/.test(h);

const cache = new Map();
export const _cache = cache;   // tests clear it

const json = (status, obj, extra = {}) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff", ...extra } });

function years(q) {
  const now = new Date().getUTCFullYear();
  const from = q.get("from") || "1960", to = q.get("to") || String(now);
  if (!RX.year.test(from) || !RX.year.test(to)) return null;
  const a = Number(from), b = Number(to);
  return a >= 1800 && b <= now + 1 && a <= b ? [a, b] : null;
}

function list(raw, sep, rx) {
  const items = String(raw || "").split(sep).map((s) => s.trim()).filter(Boolean);
  return items.length && items.length <= MAX_LIST && items.every((s) => rx.test(s)) ? [...new Set(items)] : null;
}

// Request query -> { kind, url, label } or { error }. Exported for the allowlist tests.
export function plan(q) {
  const src = q.get("src");
  if (src === "wb") {
    const ind = q.get("ind") || "", c = list(q.get("c"), ";", RX.iso3), y = years(q);
    if (!RX.ind.test(ind)) return { error: "That World Bank indicator code doesn't look right (example: SP.POP.TOTL)." };
    if (!c) return { error: `Give 1 to ${MAX_LIST} three-letter country codes, for example IND;CHN;USA.` };
    if (!y) return { error: "Give years between 1800 and this year, from before to." };
    return { kind: "wb", label: ind, url: `https://api.worldbank.org/v2/country/${c.join(";")}/indicator/${ind}?format=json&per_page=20000&date=${y[0]}:${y[1]}` };
  }
  if (src === "owid") {
    const slug = q.get("slug") || "", c = list(q.get("c"), "~", RX.entity), y = years(q);
    if (!RX.slug.test(slug)) return { error: "That Our World in Data chart name doesn't look right (example: life-expectancy)." };
    if (!c) return { error: `Give 1 to ${MAX_LIST} country names separated by ~, for example India~China.` };
    if (!y) return { error: "Give years between 1800 and this year, from before to." };
    const country = c.map(encodeURIComponent).join("~");
    return { kind: "owid", label: slug, url: `https://ourworldindata.org/grapher/${slug}.csv?csvType=filtered&useColumnShortNames=false&country=${country}&time=${y[0]}..${y[1]}` };
  }
  if (src === "sheet") {
    const id = q.get("id"), key = q.get("key"), gid = q.get("gid") || "0";
    if (!RX.gid.test(gid)) return { error: "That sheet tab number doesn't look right." };
    if (id && RX.pubId.test(id)) return { kind: "sheet", label: "Google Sheet", url: `https://docs.google.com/spreadsheets/d/e/${id}/pub?gid=${gid}&single=true&output=csv` };
    if (key && RX.docId.test(key)) return { kind: "sheet", label: "Google Sheet", url: `https://docs.google.com/spreadsheets/d/${key}/export?format=csv&gid=${gid}` };
    return { error: "Paste the link Google Sheets gives under File > Share > Publish to web (CSV)." };
  }
  return { error: "Choose World Bank, Our World in Data or a Google Sheet." };
}

// Read at most `max` bytes of a body; { text, tooBig }.
async function readCapped(res, max) {
  const reader = res.body && res.body.getReader ? res.body.getReader() : null;
  if (!reader) { const t = await res.text(); return { text: t.slice(0, max), tooBig: t.length > max }; }
  const parts = [];
  let n = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    n += value.byteLength;
    if (n > max) { try { await reader.cancel(); } catch { /* closed */ } return { text: "", tooBig: true }; }
    parts.push(value);
  }
  return { text: new TextDecoder().decode(Buffer.concat(parts.map((p) => Buffer.from(p)))), tooBig: false };
}

export async function upstream(url, fetchImpl) {
  let u = url;
  for (let hop = 0; hop < 3; hop++) {
    const parsed = new URL(u);
    if (parsed.protocol !== "https:" || !(hop === 0 ? HOSTS.includes(parsed.hostname) : okRedirectHost(parsed.hostname))) {
      return { status: 502, error: "That source sent us somewhere we don't read from." };
    }
    const res = await fetchImpl(u, { redirect: "manual", headers: { accept: "text/csv, application/json;q=0.9, */*;q=0.1", "user-agent": "KalpaChartStory/2.0" },
      signal: AbortSignal.timeout(TIMEOUT_MS) });
    if (res.status >= 300 && res.status < 400) {
      const loc = res.headers.get("location");
      if (!loc) return { status: 502, error: "That source did not answer properly." };
      u = new URL(loc, u).toString();
      continue;
    }
    const body = await readCapped(res, MAX_BYTES);
    return { status: res.status, type: res.headers.get("content-type") || "", ...body };
  }
  return { status: 502, error: "That source redirected too many times." };
}

const csvCell = (v) => { const s = String(v ?? ""); return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };

// World Bank v2 JSON: [ {page, pages, ...} | {message:[...]}, [ {country:{value}, countryiso3code, date, value, indicator:{value}} ] ]
export function wbToCsv(text, ind) {
  let j;
  try { j = JSON.parse(text); } catch { return { error: "The World Bank answer could not be read." }; }
  if (!Array.isArray(j) || !j[0] || j[0].message) return { error: "The World Bank doesn't know that indicator or country code." };
  const rows = Array.isArray(j[1]) ? j[1] : [];
  if (!rows.length) return { error: "The World Bank has no numbers for that choice. Try other years or countries." };
  const name = String((rows[0].indicator && rows[0].indicator.value) || ind).slice(0, 120);
  const lines = [["Country", "Year", name].map(csvCell).join(",")];
  for (const r of rows) {
    const c = r && r.country && typeof r.country.value === "string" ? r.country.value : "";
    if (!c || !RX.year.test(String(r.date))) continue;
    lines.push([c, r.date, typeof r.value === "number" && Number.isFinite(r.value) ? r.value : ""].map(csvCell).join(","));
  }
  return { csv: lines.join("\n"), source: `World Bank, ${name} (${ind}), CC BY 4.0` };
}

export function owidCheck(text, slug) {
  if (!/^\ufeff?Entity,/.test(text)) return { error: "Our World in Data did not send a table for that chart name." };
  return { csv: text.replace(/^\ufeff/, ""), source: `Our World in Data, ${slug}, CC BY 4.0` };
}

export function sheetCheck(text, type) {
  if (/text\/html/i.test(type) || /^\s*</.test(text)) return { error: "That sheet isn't shared as CSV. In Google Sheets choose File > Share > Publish to web, pick CSV, then paste that link." };
  return { csv: text.replace(/^\ufeff/, ""), source: "Google Sheet" };
}

export async function dataRequest(req, { ip, fetchImpl = fetch, now = Date.now() } = {}) {
  if (req.method !== "GET") return json(405, { error: "Use GET." });
  const url = new URL(req.url);
  if (url.search.length > MAX_QUERY) return json(414, { error: "That request is too long." });
  if (limited(ip, now, "csdata", PER_MINUTE)) return json(429, { error: "Too many requests in a minute. Please wait a moment." }, { "retry-after": "60" });
  const p = plan(url.searchParams);
  if (p.error) return json(400, { error: p.error });
  const hit = cache.get(p.url);
  if (hit && now - hit.at < TTL[p.kind]) return answer(p, hit.body, true);
  let up;
  try { up = await upstream(p.url, fetchImpl); } catch (e) {
    const t = e && (e.name === "TimeoutError" || e.name === "AbortError");
    return json(t ? 504 : 502, { error: t ? "That source is slow right now. Tap Try again in a minute." : "That source did not answer. Tap Try again in a minute." });
  }
  if (up.error) return json(up.status, { error: up.error });
  if (up.tooBig) return json(413, { error: "That table is over 2 MB. Choose fewer countries or years." });
  if (up.status === 403 && p.kind === "owid") return json(403, { error: "Our World in Data doesn't allow this chart's data to be shared. Pick another chart." });
  if (up.status === 404 || (up.status === 400 && p.kind !== "wb")) return json(404, { error: p.kind === "sheet" ? "That sheet was not found or is not published." : "That source has no chart by that name." });
  if (up.status !== 200 && !(p.kind === "wb" && up.status === 400)) return json(502, { error: "That source did not answer properly. Tap Try again in a minute." });
  const body = p.kind === "wb" ? wbToCsv(up.text, p.label) : p.kind === "owid" ? owidCheck(up.text, p.label) : sheetCheck(up.text, up.type);
  if (body.error) return json(422, { error: body.error });
  body.fetched = new Date(now).toISOString();
  cache.set(p.url, { at: now, body });
  if (cache.size > CACHE_MAX) cache.delete(cache.keys().next().value);
  return answer(p, body, false);
}

function answer(p, body, cached) {
  const pub = p.kind !== "sheet";
  return json(200, body, pub
    ? { "cache-control": "public, max-age=600", "netlify-cdn-cache-control": "public, durable, s-maxage=3600, stale-while-revalidate=86400", "x-cache-hit": String(cached) }
    : { "cache-control": "private, no-store", "x-cache-hit": String(cached) });
}
