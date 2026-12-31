// Place names inside a story: which ones it uses, and the places found for names the built-in map doesn't know (story.places).
import { norm } from "../trip/places.js";

export const keyOf = (name) => norm(name).slice(0, 80);

// Every name in a camera or place spec: "Hampi", {around: "Hampi"}, {fit: ["Hyderabad", "Hampi"]}. Boxes and points hold none.
export function namesIn(spec) {
  if (typeof spec === "string") return spec && spec !== "world" ? [spec] : [];
  if (!spec || Array.isArray(spec) || typeof spec !== "object") return [];
  if ("from" in spec || "to" in spec) return [...namesIn(spec.from), ...namesIn(spec.to)];
  return spec.around != null ? namesIn(spec.around) : (spec.fit || []).flatMap(namesIn);
}
export function storyNames(story) {
  return story.scenes.flatMap((s) => [
    ...namesIn(s.view),
    ...(s.pins || []).flatMap((p) => namesIn(p.place)),
    ...(s.routes || []).flatMap((r) => [r.from, ...(r.via || []), r.to].flatMap(namesIn)),
  ]);
}
// The found places a story still uses; the rest are dropped when it changes.
export function usedPlaces(story) {
  const keys = new Set(storyNames(story).map(keyOf));
  return Object.fromEntries(Object.entries(story.places || {}).filter(([k]) => keys.has(k)));
}
// A spec with each found name replaced by its point, for the Claude skill, whose map doesn't know these names.
export function withPoints(spec, places) {
  const hit = (n) => (Object.hasOwn(places, keyOf(n)) ? places[keyOf(n)] : null);
  if (typeof spec === "string") return hit(spec) ? [hit(spec).x, hit(spec).y] : spec;
  if (!spec || Array.isArray(spec) || typeof spec !== "object") return spec;
  if ("from" in spec || "to" in spec) return { from: withPoints(spec.from, places), to: withPoints(spec.to, places) };
  if (spec.around != null) return { ...spec, around: withPoints(spec.around, places) };
  return spec.fit ? { fit: spec.fit.map((s) => withPoints(s, places)) } : spec;
}
