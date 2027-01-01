// Live World Bank figures through our own proxy (/map-story/api/data, netlify/functions/_mapstory/live-data.mjs).
// The browser never calls the World Bank directly (CSP connect-src 'self'). The fetched value is written into the story
// (number.value + number.live, or choropleth.values), so exports are repeatable offline and the credit line can name the
// source and year. The list below must match the server's allow-list (test: indicators match).

import { humanNumber } from "../story/format.js";

export const INDICATORS = Object.freeze([
  { id: "SP.POP.TOTL", label: "Population", unit: "" },
  { id: "NY.GDP.MKTP.CD", label: "GDP (current US$)", unit: "$" },
  { id: "NY.GDP.PCAP.CD", label: "GDP per person (US$)", unit: "$" },
  { id: "SP.DYN.LE00.IN", label: "Life expectancy", unit: "years" },
  { id: "SP.URB.TOTL.IN.ZS", label: "People in cities", unit: "%" },
  { id: "AG.LND.FRST.ZS", label: "Forest cover", unit: "%" },
  { id: "IT.NET.USER.ZS", label: "Internet users", unit: "%" },
  { id: "EG.ELC.ACCS.ZS", label: "Access to electricity", unit: "%" },
  { id: "SP.DYN.TFRT.IN", label: "Births per woman", unit: "" },
  { id: "EN.POP.DNST", label: "People per km²", unit: "" },
]);
export const indicator = (id) => INDICATORS.find((x) => x.id === id) || null;

const memo = new Map();

// GET with an 8 s timeout and one retry after 1.2 s on a network error or 5xx (not on 4xx: those won't change).
// Returns {ok: true, data} or {ok: false, error} in plain words; never throws.
export async function fetchLive(ind, iso, { fetchImpl = fetch, signal, wait = (ms) => new Promise((r) => setTimeout(r, ms)) } = {}) {
  if (!indicator(ind)) return { ok: false, error: "That data set is not available." };
  const code = String(iso || "").toUpperCase();
  if (code !== "ALL" && !/^[A-Z]{3}$/.test(code)) return { ok: false, error: "Pick a country first." };
  const key = `${ind}|${code}`;
  if (memo.has(key)) return { ok: true, data: memo.get(key) };
  const url = `/map-story/api/data?ind=${encodeURIComponent(ind)}&iso=${code === "ALL" ? "all" : code}`;
  let last = "Live data is not answering right now. Your typed numbers still work.";
  for (let attempt = 0; attempt < 2; attempt++) {
    if (signal && signal.aborted) return { ok: false, error: "Stopped." };
    try {
      const t = typeof AbortSignal !== "undefined" && AbortSignal.timeout ? AbortSignal.timeout(8000) : undefined;
      const r = await fetchImpl(url, { signal: signal && t && AbortSignal.any ? AbortSignal.any([signal, t]) : signal || t, headers: { accept: "application/json" } });
      let j = null;
      try { j = await r.json(); } catch { j = null; }
      if (r.ok && j) { memo.set(key, j); if (memo.size > 60) memo.delete(memo.keys().next().value); return { ok: true, data: j }; }
      last = (j && typeof j.error === "string" && j.error.slice(0, 160)) || last;
      if (r.status < 500 && r.status !== 429) return { ok: false, error: last };
    } catch (e) {
      if (signal && signal.aborted) return { ok: false, error: "Stopped." };
    }
    if (attempt === 0) await wait(1200);
  }
  return { ok: false, error: last };
}

// A number element filled from one country's figure. The value text uses the story's number style and language.
export function liveNumber(number, data, { numfmt = "intl", lang = "en" } = {}) {
  const ind = indicator(data.ind);
  return {
    ...(number || {}),
    value: humanNumber(data.v, { style: numfmt, lang, unit: ind ? ind.unit : "" }).slice(0, 24),
    label: (number && number.label) || (ind ? ind.label : "").slice(0, 40),
    at: number && number.at != null ? number.at : 0.4,
    pos: (number && number.pos) || "center",
    live: { ind: data.ind, iso: String(data.iso || "").slice(0, 3), year: String(data.y || "").slice(0, 4) },
  };
}

// Country colouring for a scene from every country's figure.
export function liveChoropleth(data) {
  const ind = indicator(data.ind), values = {};
  for (const [k, v] of Object.entries(data.values || {}).slice(0, 300)) if (/^[A-Z]{3}$/.test(k) && Number.isFinite(v && v.v)) values[k] = v.v;
  const years = Object.values(data.values || {}).map((v) => Number(v && v.y)).filter(Number.isFinite);
  const lo = Math.min(...years), hi = Math.max(...years);
  return { ind: data.ind, label: (ind ? ind.label : data.label || "").slice(0, 40), year: years.length ? (lo === hi ? String(hi) : `${lo}-${hi}`) : "", values };
}

export const resetLiveCache = () => memo.clear();
