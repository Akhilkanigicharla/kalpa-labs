// Place search over a static index (tools/trip/places_build.py): 4.7 million named places in small files, found by their first
// letters. Every word stays between the browser and our own files: no search service sees what a buyer types.
export function norm(s) {
  return [...String(s).toLowerCase().normalize("NFKD")]
    .filter((c) => !(/\p{Mn}/u.test(c) && c.codePointAt(0) < 0x900))
    .join("")
    .normalize("NFC")
    .replace(/[\s\-'’.,/()]+/g, " ")
    .trim();
}
export const BUCKETS = 4096;
export function bucket(q) {
  let h = 2166136261;
  for (const c of [...q.replace(/ /g, "")].slice(0, 3).join("")) {
    h ^= c.codePointAt(0);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h % BUCKETS;
}

// How well a name fits what was typed: 9 for the whole name, up to 3 for its beginning, 0 for no match.
function fits(n, q) {
  if (n === q) return 9;
  return n && n.startsWith(q) ? 3 - Math.min(2, (n.length - q.length) * 0.08) : 0;
}
// Places close to the stop before get a lift.
function lift([, lat, lng], near) {
  if (!near) return 0;
  const d = Math.hypot((lng - near[0]) * Math.cos((lat * Math.PI) / 180), lat - near[1]);
  return 4.5 / (1 + d / 2.5);
}
// Rows are [name, lat, lng, country, region, score, local name, matched name?].
// typed = the words as the buyer wrote them: "Leh" is Leh before it is Léh.
export function rank(rows, q, near, typed = "") {
  const raw = typed.trim().toLowerCase();
  const top = new Map(); // one place per spot on the map: the best match wins
  for (const r of rows) {
    const [name, lat, lng, cc, region, score, local, other] = r,
      main = norm(name),
      alias = norm(other || ""),
      m = Math.max(fits(main, q), fits(alias, q), fits(norm(local || ""), q));
    if (!m) continue;
    const same = raw && [name, other].some((n) => n && n.toLowerCase().startsWith(raw)) ? 1 : 0;
    const s = m + same + score * 0.8 + lift(r, near),
      id = `${lat.toFixed(2)},${lng.toFixed(2)}`,
      byAlias = !main.startsWith(q);
    if (top.has(id) && top.get(id).s >= s) continue;
    top.delete(id);
    top.set(id, {
      s,
      exact: m >= 9,
      name: byAlias && alias.startsWith(q) ? other : name,
      also: byAlias && other ? name : "",
      lat,
      lng,
      cc,
      region,
    });
  }
  return [...top.values()].sort((a, b) => b.s - a.s);
}
// load(path) -> parsed JSON or null. near = [lng, lat] of the stop before, so "Salem" after Madurai means the one in Tamil Nadu.
export function createSearch(load) {
  const memo = new Map();
  const get = (path) => {
    if (!memo.has(path))
      memo.set(
        path,
        load(path).catch((e) => {
          memo.delete(path);
          throw e;
        }),
      );
    return memo.get(path);
  };
  return async function find(text, { near = null, limit = 7 } = {}) {
    const q = norm(text);
    if ([...q].length < 2) return [];
    const rows = [...q.replace(/ /g, "")].length < 3 ? await get("places/top.json") : await get(`places/${bucket(q)}.json`);
    return rank(rows || [], q, near, String(text)).slice(0, limit);
  };
}
