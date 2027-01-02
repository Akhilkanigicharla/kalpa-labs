// Turns stops into measured legs: by road, by rail, over the sea or through the air. Keeps answers, so changing one stop only
// works out the legs that touch it. A leg with no road is drawn as a plain curve and says so; it never blocks the film.
import { arc, measure } from "./geo.js";
import { tidy } from "./route.js";
import { VEHICLES } from "./vehicle-list.js";

const at = (s) => [s.lng, s.lat],
  key = (a, b, s) =>
    `${a.lng.toFixed(5)},${a.lat.toFixed(5)}|${b.lng.toFixed(5)},${b.lat.toFixed(5)}|${VEHICLES[s.by].way}|${s.track ? s.track.length : 0}`;
export function createLegs(router) {
  const memo = new Map();
  async function one(a, b) {
    const v = VEHICLES[b.by],
      p = at(a),
      q = at(b),
      k = key(a, b, b);
    if (Math.hypot(p[0] - q[0], p[1] - q[1]) < 1e-4) return { line: measure([p, [q[0] + 1e-3, q[1]]]), note: "same" };
    if (b.track) return { line: measure(tidy([p, ...b.track, q])), note: "track" };
    if (memo.has(k)) return memo.get(k);
    const curve = (bow) => measure(arc(p, q, bow));
    let r;
    if (v.way === "air") r = { line: curve(0.04) };
    else if (v.way === "sea") r = { line: curve(0.12) };
    else
      try {
        r = { line: await router.route(p, q, v.way) };
      } catch (e) {
        r = { line: curve(0.05), note: e.name === "NoRoute" ? (v.way === "rail" ? "norail" : "noroad") : "offline" };
        if (r.note === "offline") return r; // try again next time
      }
    memo.set(k, r);
    return r;
  }
  return async (trip, onLeg = () => {}) =>
    Promise.all(
      trip.stops.slice(1).map(async (s, i) => {
        if (s.jump) return null;
        const r = await one(trip.stops[i], s),
          leg = { ...r, way: VEHICLES[s.by].way, mode: s.by, color: s.color, km: s.km };
        onLeg(i, leg);
        return leg;
      }),
    );
}
export const NOTES = Object.freeze({
  noroad: "No road found, so this leg is a plain line. Try a plane or boat, or add a stop.",
  norail: "No railway found, so this leg is a plain line. Try a road vehicle.",
  offline: "The road map did not load. Check your connection; it tries again on the next change.",
  track: "Your own track.",
  same: "These two stops are the same place.",
});
