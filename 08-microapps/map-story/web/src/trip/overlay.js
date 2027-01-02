// Words over the map: stop names with flag and country, arrival ring, running distance, opening title, closing card, map credit.
import { smooth } from "./plan.js";
import { FONT, clamp, fitFont, pill } from "./ink.js";
import { FLAT, drawFlat } from "./flat.js";
import * as game from "./guess.js";
import { counter, credit, photo, recap, title } from "./overlay-cards.js";

export { CREDIT, distance } from "./overlay-cards.js";

// project(stop) -> {x, y, seen}. flags(cc) -> image or null.
export function drawOverlay(x, { trip, plan, st, W, H, project, rider, seat = new Map(), flags, countries, photos, mark }) {
  const u = Math.min(W, H) / 1080,
    view = { trip, plan, st, W, H, u, project, rider, seat, flags, countries, photos, mark };
  x.save();
  x.textBaseline = "alphabetic";
  x.lineJoin = "round";
  edges(x, W, H);
  const last = st.kind === "stay" ? st.leg + 1 : st.leg,
    reached = new Set(trip.stops.map((_, i) => i).filter((i) => i === 0 || i <= last));
  dots(x, view, reached);
  pulse(x, view);
  if (rider && FLAT[rider.id])
    drawFlat(x, { id: rider.id, px: rider.x, py: rider.y, size: rider.size * 1.05, left: rider.left, time: st.time });
  if (!trip.guess) names(x, view, reached);
  if (["move", "stay", "jump"].includes(st.kind)) (trip.guess ? game.clue : counter)(x, view);
  if (st.kind === "stay") photo(x, view);
  if (st.kind === "intro" && trip.title) (trip.guess ? game.opening : title)(x, view);
  if (st.kind === "recap") (trip.guess ? game.ending : recap)(x, view);
  credit(x, view);
  x.restore();
}
// Darker edges keep white words readable on bright ground.
function edges(x, W, H) {
  const fade = (from, to, top, h) => {
    const g = x.createLinearGradient(0, top, 0, top + h);
    g.addColorStop(0, `rgba(4,10,20,${from})`);
    g.addColorStop(1, `rgba(4,10,20,${to})`);
    x.fillStyle = g;
    x.fillRect(0, top, W, h);
  };
  fade(0, 0.62, H * 0.62, H * 0.38);
  fade(0.34, 0, 0, H * 0.2);
}
// Solid dots for stops already reached, rings for the ones still to come.
function dots(x, { trip, st, u, project }, reached) {
  for (const i of reached) {
    const p = project(trip.stops[i]);
    if (p.seen) dot(x, p, u * (st.kind === "recap" ? 0.8 : 1));
  }
  for (const { i, o } of st.labels.filter((l) => !reached.has(l.i))) {
    const p = project(trip.stops[i]);
    if (!p.seen) continue;
    x.globalAlpha = o;
    x.lineWidth = 5 * u;
    x.strokeStyle = "#fff";
    x.fillStyle = "rgba(6,12,24,.55)";
    x.beginPath();
    x.ellipse(p.x, p.y, 11 * u, 11 * u, 0, 0, 7);
    x.fill();
    x.stroke();
    x.globalAlpha = 1;
  }
}
// Two rings that spread from a stop when the traveller arrives.
function pulse(x, { trip, st, u, project }) {
  const p = st.pulse && project(trip.stops[st.pulse.stop]);
  if (!p || !p.seen) return;
  for (const d of [0, 0.22]) {
    const q = (st.pulse.p - d) / 0.75;
    if (q <= 0 || q >= 1) continue;
    const r = u * (14 + 62 * smooth(q));
    x.strokeStyle = `rgba(255,255,255,${0.95 * (1 - q)})`;
    x.lineWidth = u * (7 - 4 * q);
    x.beginPath();
    x.ellipse(p.x, p.y, r, r * p.squash, 0, 0, 7);
    x.stroke();
  }
}
// What a label must not sit on: every other stop's dot, and the vehicle.
function blocked({ trip, u, project, rider }, reached) {
  const r = 15 * u,
    guards = [...reached]
      .map((i) => ({ i, name: trip.stops[i].name, p: project(trip.stops[i]) }))
      .filter((q) => q.p.seen)
      .map(({ i, name, p }) => ({ i, name, box: [p.x - r, p.y - r, p.x + r, p.y + r] }));
  if (!rider) return { guards, taken: [] };
  const h = rider.size * 0.5;
  return { guards, taken: [[rider.x - h, rider.y - h, rider.x + h, rider.y + rider.size * 0.42]] };
}
// The order names are placed in: newest first, and on the closing map home comes first.
function order(st) {
  const list = st.labels.slice().sort((a, b) => b.o - a.o || b.i - a.i);
  if (st.kind !== "recap") return list;
  return [...list.filter((l) => l.i === 0), ...list.filter((l) => l.i !== 0).sort((a, b) => b.i - a.i)];
}
// A later label never covers an earlier one, and a place visited twice is named once.
function names(x, view, reached) {
  const { trip, st, W, H, u, project, seat, flags, countries } = view,
    { guards, taken } = blocked(view, reached),
    named = new Set(),
    tight = st.kind === "recap",
    small = tight ? 0.62 : 1;
  for (const { i, o } of order(st)) {
    const s = trip.stops[i],
      id = `${s.name}|${s.lng.toFixed(2)}`;
    if (named.has(id)) continue;
    named.add(id);
    const p = project(s);
    if (!p.seen || p.x < -200 * u || p.x > W + 200 * u) continue;
    const size = fitFont(x, s.name, 750, 46 * u * small, W * 0.62),
      sub = trip.flags !== false && s.cc && !tight,
      bw = x.measureText(s.name).width + 44 * u * small,
      bh = sub ? size + 42 * u : size + 20 * u * small,
      others = guards.filter((q) => q.i !== i && q.name !== s.name).map((q) => q.box),
      spot = place(seat, i, { p, bw, bh, u: u * small, W, H, taken: taken.concat(others), time: st.time, tight });
    if (!spot) continue;
    taken.push([spot.x, spot.y, spot.x + bw, spot.y + bh]);
    const at = { l: spot.x, t: spot.y + (1 - o) * 14 * u, bw, bh, size, u };
    x.globalAlpha = o;
    label(x, s.name, at, small);
    if (sub) land(x, countries(s.cc), flags(s.cc), at);
    x.globalAlpha = 1;
  }
}
function label(x, name, { l, t, bw, bh, size, u }, small) {
  x.fillStyle = "rgba(8,14,26,.72)";
  pill(x, l, t, bw, bh, Math.min(bh / 2, 22 * u));
  x.fill();
  x.fillStyle = "#fff";
  x.textAlign = "center";
  x.fillText(name, l + bw / 2, t + size * 0.9 + 6 * u * small);
}
// Flag and country name under a stop's name.
function land(x, country, flag, { l, t, bw, size, u }) {
  x.font = `600 ${22 * u}px ${FONT}`;
  const fw = 34 * u,
    lead = flag ? fw + 10 * u : 0,
    cw = Math.min(x.measureText(country).width, bw - fw - 30 * u),
    sx = l + bw / 2 - (cw + lead) / 2,
    y = t + size + 32 * u;
  if (flag) {
    x.save();
    pill(x, sx, y - 20 * u, fw, 25 * u, 4 * u);
    x.clip();
    x.drawImage(flag, sx, y - 20 * u, fw, 25 * u);
    x.restore();
  }
  x.textAlign = "left";
  x.fillStyle = "rgba(255,255,255,.86)";
  x.fillText(country, sx + lead, y, cw + 2);
}
// Where a label goes: above its own dot, else right, left or below, whichever is free. It stays where it was while that works,
// and glides when it must move, so labels don't hop between frames.
function place(seat, i, { p, bw, bh, u, W, H, taken, time, tight }) {
  const g = 26 * u,
    all = [
      [-bw / 2, -bh - g],
      [g, -bh / 2],
      [-bw - g, -bh / 2],
      [-bw / 2, g],
      [g, -bh - g * 0.4],
      [-bw - g, -bh - g * 0.4],
      [g, g * 0.4],
      [-bw - g, g * 0.4],
      [-bw / 2, -bh - g * 4.6],
      [-bw / 2, g * 3.4],
    ];
  const was = seat.get(i),
    fresh = !was || Math.abs(time - was.time) > 0.2,
    at = ([dx, dy]) => ({ x: clamp(p.x + dx, 16 * u, W - bw - 16 * u), y: clamp(p.y + dy, 16 * u, H - bh - 16 * u) });
  const free = (k) => {
    const q = at(all[k]);
    if (tight && (Math.abs(q.x - p.x - all[k][0]) > 2 || Math.abs(q.y - p.y - all[k][1]) > 2)) return false;
    return !taken.some((b) => q.x < b[2] && q.x + bw > b[0] && q.y < b[3] && q.y + bh > b[1]);
  };
  const list = all.map((_, k) => k).slice(0, tight ? 8 : 10);
  let k = !fresh && free(was.k) ? was.k : list.find(free);
  if (k === undefined) {
    if (tight) return null;
    k = fresh ? 0 : was.k;
  }
  const w = at(all[k]),
    off = { x: w.x - p.x, y: w.y - p.y },
    f = fresh ? 1 : 1 - Math.exp(-Math.abs(time - was.time) * 9);
  const now = { k, time, dx: fresh ? off.x : was.dx + (off.x - was.dx) * f, dy: fresh ? off.y : was.dy + (off.y - was.dy) * f };
  seat.set(i, now);
  return { x: p.x + now.dx, y: p.y + now.dy };
}
function dot(x, p, u) {
  x.fillStyle = "rgba(6,12,24,.85)";
  x.beginPath();
  x.ellipse(p.x, p.y, 13 * u, 13 * u, 0, 0, 7);
  x.fill();
  x.fillStyle = "#fff";
  x.beginPath();
  x.ellipse(p.x, p.y, 8.5 * u, 8.5 * u, 0, 0, 7);
  x.fill();
}
