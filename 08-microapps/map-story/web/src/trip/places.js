// Place search over a static index (tools/trip/places_build.py): 4.7 million named places in small files, found by their first
// letters. Every word stays between the browser and our own files: no search service sees what a buyer types.
export function norm(s) {
  return [...String(s).toLowerCase().normalize("NFKD")].filter((c) => !(/\p{Mn}/u.test(c) && c.codePointAt(0) < 0x900)).join("").normalize("NFC").replace(/[\s\-'’.,/()]+/g, " ").trim();
}
export const BUCKETS = 4096;
export function bucket(q) { let h = 2166136261; for (const c of [...q.replace(/ /g, "")].slice(0, 3).join("")) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619) >>> 0; } return h % BUCKETS; }

// Rows are [name, lat, lng, country, region, score, local name, matched name?].
export function rank(rows, q, near) {
  const out = [], seen = new Map();
  for (const r of rows) {
    const names = [norm(r[0]), r[7] ? norm(r[7]) : null, r[6] ? norm(r[6]) : null];
    let m = 0;
    for (const n of names) { if (!n) continue; if (n === q) m = Math.max(m, 9); else if (n.startsWith(q)) m = Math.max(m, 3 - Math.min(2, (n.length - q.length) * 0.08)); }
    if (!m) continue;
    let s = m + r[5] * 0.8;
    if (near) { const d = Math.hypot((r[2] - near[0]) * Math.cos(r[1] * Math.PI / 180), r[1] - near[1]); s += 4.5 / (1 + d / 2.5); }
    const id = `${r[1].toFixed(2)},${r[2].toFixed(2)}`, was = seen.get(id);
    if (was) { if (was.s >= s) continue; out.splice(out.indexOf(was), 1); }
    const hit = { s, name: r[7] && norm(r[7]).startsWith(q) && !norm(r[0]).startsWith(q) ? r[7] : r[0], also: r[7] && !norm(r[0]).startsWith(q) ? r[0] : "", lat: r[1], lng: r[2], cc: r[3], region: r[4] };
    seen.set(id, hit); out.push(hit);
  }
  return out.sort((a, b) => b.s - a.s);
}
// load(path) -> parsed JSON or null. near = [lng, lat] of the stop before, so "Salem" after Madurai means the one in Tamil Nadu.
export function createSearch(load) {
  const memo = new Map();
  const get = (path) => { if (!memo.has(path)) memo.set(path, load(path).catch((e) => { memo.delete(path); throw e; })); return memo.get(path); };
  return async function find(text, { near = null, limit = 7 } = {}) {
    const q = norm(text);
    if ([...q].length < 2) return [];
    const rows = [...q.replace(/ /g, "")].length < 3 ? await get("places/top.json") : await get(`places/${bucket(q)}.json`);
    return rank(rows || [], q, near).slice(0, limit);
  };
}
