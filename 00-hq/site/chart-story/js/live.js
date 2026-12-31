// Live data through Kalpa's own proxy (/chart-story/api/data), so the page's CSP stays connect-src 'self' and the
// buyer's browser never talks to a third party. The proxy builds the upstream address itself from these checked parts.
export const API = '/chart-story/api/data';

// Ready-made sources (World Bank indicator codes and Our World in Data chart slugs, both CC BY 4.0).
export const PRESETS = [
  { id: 'wb-pop', label: 'Population, 12 big countries', src: 'wb', ind: 'SP.POP.TOTL', c: 'IND;CHN;USA;IDN;PAK;NGA;BRA;BGD;RUS;MEX;JPN;ETH', from: 1960, to: 2024, unit: { style: 'short', prefix: '', suffix: '', decimals: 1 } },
  { id: 'wb-gdp', label: 'GDP (current US$), 12 economies', src: 'wb', ind: 'NY.GDP.MKTP.CD', c: 'USA;CHN;DEU;JPN;IND;GBR;FRA;ITA;CAN;BRA;RUS;KOR', from: 1990, to: 2024, unit: { style: 'short', prefix: '$', suffix: '', decimals: 1 } },
  { id: 'wb-net', label: 'Internet users (% of people)', src: 'wb', ind: 'IT.NET.USER.ZS', c: 'IND;CHN;USA;BRA;NGA;IDN;PAK;BGD;GBR;DEU', from: 1995, to: 2023, unit: { style: 'plain', prefix: '', suffix: '%', decimals: 1 } },
  { id: 'owid-life', label: 'Life expectancy (Our World in Data)', src: 'owid', slug: 'life-expectancy', c: 'India~China~United States~Japan~Brazil~Nigeria~United Kingdom~Russia', from: 1950, to: 2023, unit: { style: 'plain', prefix: '', suffix: ' yrs', decimals: 1 } },
  { id: 'owid-co2', label: 'CO2 emissions, tonnes (Our World in Data)', src: 'owid', slug: 'annual-co2-emissions-per-country', c: 'China~United States~India~Russia~Japan~Germany~Iran~Saudi Arabia~Indonesia~South Korea', from: 1950, to: 2023, unit: { style: 'short', prefix: '', suffix: ' t', decimals: 1 } },
];

// Checks match the server's (_chartdata/core.mjs); the server checks again.
export const RX = {
  ind: /^[A-Za-z0-9]{1,10}(\.[A-Za-z0-9]{1,12}){0,6}$/,
  iso3: /^[A-Z]{3}$/,
  slug: /^[a-z0-9]+(-[a-z0-9]+){0,15}$/,
  entity: /^[A-Za-z][A-Za-z .,'&()-]{0,59}$/,
  pubId: /^2PACX-[A-Za-z0-9_-]{20,200}$/,
  docId: /^[A-Za-z0-9_-]{25,100}$/,
};

// "https://docs.google.com/spreadsheets/d/e/2PACX-.../pub?gid=0&single=true&output=csv" or ".../d/<id>/edit#gid=12"
// -> { id } | { key } plus gid. Anything else -> null.
export function sheetFromUrl(text) {
  let u;
  try { u = new URL(String(text || '').trim().slice(0, 600)); } catch { return null; }
  if (u.protocol !== 'https:' || u.hostname !== 'docs.google.com') return null;
  const parts = u.pathname.split('/').filter(Boolean);
  const gidRaw = u.searchParams.get('gid') || (/gid=(\d{1,12})/.exec(u.hash) || [])[1] || '0';
  const gid = /^\d{1,12}$/.test(gidRaw) ? gidRaw : '0';
  if (parts[0] !== 'spreadsheets' || parts[1] !== 'd') return null;
  if (parts[2] === 'e' && RX.pubId.test(parts[3] || '')) return { id: parts[3], gid };
  if (RX.docId.test(parts[2] || '')) return { key: parts[2], gid };
  return null;
}

export function query(q) {
  const s = new URLSearchParams();
  for (const [k, v] of Object.entries(q)) if (v !== undefined && v !== null && v !== '') s.set(k, String(v));
  return `${API}?${s.toString()}`;
}

// A credit line we wrote ourselves (the example's or a live source's), not one the customer typed.
export const ourCredit = (s) => /^(World Bank|Our World in Data), .{1,140}, CC BY 4\.0$|^Google Sheet$/.test(String(s || ''));

// -> { ok: true, csv, source, fetched } | { ok: false, message }
export async function fetchLive(q, { fetchImpl = globalThis.fetch, signal } = {}) {
  let r;
  try {
    r = await fetchImpl(query(q), { headers: { accept: 'application/json' }, signal: signal || (AbortSignal.timeout ? AbortSignal.timeout(20000) : undefined) });
  } catch (e) {
    if (e && e.name === 'AbortError') return { ok: false, message: 'Stopped.', aborted: true };
    return { ok: false, message: 'Could not reach Kalpa. Check your internet and tap Try again. Your work is saved.' };
  }
  let j = {};
  try { j = await r.json(); } catch { j = {}; }
  if (r.status === 429) return { ok: false, message: 'Too many requests in a minute. Wait a moment and tap Try again.' };
  if (!r.ok || typeof j.csv !== 'string') return { ok: false, message: j.error || 'That source did not answer just now. Tap Try again in a minute.' };
  return { ok: true, csv: j.csv, source: String(j.source || '').slice(0, 160), fetched: String(j.fetched || '') };
}
