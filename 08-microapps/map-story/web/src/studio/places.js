// Places the built-in map doesn't know: looked up a moment after the story changes, put into the story by themselves, and kept
// with it, so it opens the same next time and offline. What stays unknown, or has a namesake close by, goes to the list under
// the preview (issues.js).
import { createAssets } from "../trip/assets.js";
import { keyOf, namesIn, storyNames } from "../story/names.js";
import { clean } from "../story/schema.js";
import { createPlaceSearch } from "./place-search.js";
import { app, edit, story } from "./ctx.js";

export const answers = new Map(); // name key -> what look() said; undefined = not asked yet
const waiting = new Set(); // name keys being looked up now
export const isWaiting = (name) => waiting.has(keyOf(name));

function listLoader() {
  const meta = document.querySelector('meta[name="trip-data"]'),
    files = createAssets({ data: (meta && meta.content) || "/map-story/trip/data", sat: "" });
  let gone = false;
  return async (path) => {
    if (gone) throw new Error("no place list on this site");
    const rows = await files.json(path);
    if (rows) return rows;
    gone = true;
    throw new Error("no place list on this site");
  };
}
let search = null;
const finder = () => (search ||= createPlaceSearch(listLoader()));

// Goes through the story's names in order, so "Manali" after "Delhi" means the one near Delhi.
async function lookAll(mine, st) {
  const names = [...new Map(storyNames(st).map((n) => [keyOf(n), n])).values()],
    points = names.map((n) => app.world.place(n)),
    got = {};
  let near = points.find(Boolean) || null;
  for (const [i, name] of names.entries()) {
    const k = keyOf(name);
    if (points[i]) { near = points[i]; continue; }
    if (!answers.has(k)) {
      const a = await finder().look(name, near);
      if (a) answers.set(k, a);
      if (mine !== run) return null;
    }
    const a = answers.get(k);
    if (a && a.place) { got[k] = a.place; near = [a.place.x, a.place.y]; }
  }
  return got;
}
let run = 0, timer = 0, last = Promise.resolve();
// Called after every change of the story. show() redraws the list of things to check.
export function findPlaces(show, wait = 600) {
  const mine = ++run, unknown = app.compiled.issues.filter((x) => x.field !== "highlight" && !answers.has(keyOf(x.name)));
  clearTimeout(timer);
  waiting.clear();
  for (const x of unknown) waiting.add(keyOf(x.name));
  const cached = app.compiled.issues.some((x) => (answers.get(keyOf(x.name)) || {}).place);
  if (!unknown.length && !cached) return;
  last = new Promise((done) => {
    timer = setTimeout(async () => {
      const got = await lookAll(mine, story());
      if (got) {
        waiting.clear();
        if (Object.keys(got).length) app.hist.amend((st) => clean({ ...st, places: { ...got, ...st.places } }));
        else show();
      }
      done();
    }, unknown.length ? wait : 0);
  });
}
// Resolves when nothing is being looked up, or after `most` milliseconds.
export const placesSettled = (most = 6000) => Promise.race([last, new Promise((ok) => setTimeout(ok, most))]);

// The buyer picks another place with the same name.
export const choosePlace = (name, place) => edit((st) => ({ ...st, places: { ...st.places, [keyOf(name)]: { ...place, ok: true } } }));
// The buyer meant another name: put it everywhere the wrong one stands.
export function renamePlace(from, place) {
  const swap = (v) => {
    if (typeof v === "string") return keyOf(v) === keyOf(from) ? place.n : v;
    if (!v || Array.isArray(v) || !namesIn(v).length) return v;
    if ("from" in v || "to" in v) return { ...v, from: swap(v.from), to: swap(v.to) };
    return v.around != null ? { ...v, around: swap(v.around) } : { ...v, fit: v.fit.map(swap) };
  };
  const scenes = (st) => st.scenes.map((s) => ({ ...s, view: swap(s.view), pins: (s.pins || []).map((p) => ({ ...p, place: swap(p.place) })),
    routes: (s.routes || []).map((r) => ({ ...r, from: swap(r.from), to: swap(r.to), via: (r.via || []).map(swap) })) }));
  edit((st) => ({ ...st, scenes: scenes(st), places: place.x == null ? st.places : { ...st.places, [keyOf(place.n)]: { ...place, ok: true } } }));
}
// Offers under a place box while typing: "Hampi" with "Karnataka, India" beside it.
export async function offers(typed) {
  const at = typed.lastIndexOf(" + "), before = at < 0 ? "" : typed.slice(0, at + 3), rows = await finder().offer(typed.slice(before.length)),
    twice = (r) => rows.filter((x) => x.n === r.n).length > 1;
  return rows.map((r) => ({ value: before + (twice(r) && r.note ? `${r.n}, ${r.note.split(",")[0]}` : r.n), label: r.note }));
}
