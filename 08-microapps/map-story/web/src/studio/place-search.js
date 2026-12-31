// Finds places the built-in map doesn't hold (villages, hill stations, small islands) in the trip maker's place list of 4.7 million
// names (trip/places.js): static files on our own site, so no search service sees what a buyer types. Without those files the
// studio works as before and only knows its built-in 7,000 places.
import { country } from "../trip/flags.js";
import { createSearch, norm } from "../trip/places.js";

const TIED = 1.5; // two places with the same name and scores this close: say which one we took, and offer the other
const note = (r) => [r.region !== r.name ? r.region : "", country(r.cc)].filter(Boolean).join(", ");
const toPlace = (r) => ({ n: r.name, x: r.lng, y: r.lat, note: note(r) });

// How many letters differ between two short names.
export function far(a, b) {
  let row = [...b, ""].map((_, j) => j);
  [...a].forEach((ca, i) => {
    const next = [i + 1];
    [...b].forEach((cb, j) => next.push(Math.min(row[j + 1] + 1, next[j] + 1, row[j] + (ca === cb ? 0 : 1))));
    row = next;
  });
  return row[row.length - 1];
}
// "Manali, Himachal Pradesh": the part after the comma picks the region or country.
function split(text) {
  const [name, ...rest] = String(text).split(",");
  return { name: name.trim(), where: norm(rest.join(" ")) };
}
const isIn = (r, where) => !where || [r.region, country(r.cc), r.cc].some((x) => norm(x || "").startsWith(where));

export function createPlaceSearch(load) {
  const find = createSearch(load);
  // In: what was typed and [lng, lat] of a place nearby in the story, or null.
  // Out: {place, others} when a place has exactly this name; {close} with up to 3 names like it; null when the list can't be reached.
  async function look(text, near = null) {
    const { name, where } = split(text);
    try {
      const all = (await find(name, { near, limit: 40 })).filter((r) => isIn(r, where)),
        same = all.filter((r) => r.exact);
      if (same.length)
        return { place: toPlace(same[0]), others: where ? [] : same.slice(1, 4).filter((r) => same[0].s - r.s < TIED && Math.hypot(r.lat - same[0].lat, r.lng - same[0].lng) > 1).map(toPlace) };
      return { close: await like(name, near) };
    } catch {
      return null; // the list is not there or the connection dropped: the caller falls back to the built-in names
    }
  }
  // Names a letter or two away, the closest first: search with the end cut off, keep what looks like the word that was typed.
  async function like(name, near) {
    const q = [...norm(name)],
      rows = await find(q.slice(0, Math.max(3, q.length - 2)).join(""), { near, limit: 2000 }),
      hits = rows.map((r) => ({ r, d: far(norm(r.name), q.join("")) })).filter((x) => x.d <= (q.length > 5 ? 2 : 1));
    hits.sort((a, b) => a.d - b.d || b.r.s - a.r.s);
    return [...new Map(hits.map((x) => [norm(x.r.name), toPlace(x.r)])).values()].slice(0, 3);
  }
  // For the list under a place box, while typing.
  const offer = (text, near = null) => find(split(text).name, { near, limit: 6 }).then((rows) => rows.map(toPlace), () => [] /* no list, no offers */);
  return { look, offer };
}
