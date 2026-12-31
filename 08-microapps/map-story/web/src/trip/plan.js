// The film plan: turns a trip with measured legs into a timeline, and answers "what is on screen at second t".
// Pure maths (no drawing), so tests can check every moment and the preview and the export can never disagree.
import { toVec, dot, cross, norm, add, pointAt, slerp, km, R } from "./geo.js";

const RATE = 30,
  clamp = (x, a, b) => Math.max(a, Math.min(b, x));
export const smooth = (x) => {
  x = clamp(x, 0, 1);
  return x * x * (3 - 2 * x);
};
const cruise = (x) => {
  const e = 0.16;
  x = clamp(x, 0, 1);
  const v = 1 / (1 - e); // speeds up, holds, slows down
  return x < e ? (v * x * x) / (2 * e) : x > 1 - e ? 1 - (v * (1 - x) ** 2) / (2 * e) : v * (x - e / 2);
};

export const COUNTDOWN = 2.1; // seconds of 3, 2, 1 before a guessing game shows its answer
export const PACE = Object.freeze({ calm: 1.35, normal: 1, quick: 0.68 });
const legSeconds = (d) => clamp(1.7 + 0.88 * Math.log2(1 + d / 60), 1.9, 8.5);
export const spanFor = (d, way) => (way === "air" || way === "sea" ? clamp(d * 0.85, 120, 9500) : clamp(d * 0.6, 42, 2600)); // km across the short side
const pitchFor = (span) => 50 - 38 * smooth((Math.log10(span) - 2.2) / 1.6);

const vec = (s) => toVec(s.lng, s.lat);
const measured = (leg) => (leg ? (leg.km ?? leg.line.length) : 0);
// The scenes of the film, each with its start and end second.
function timeline(trip, legs) {
  const game = trip.guess,
    pace = (PACE[trip.pace] || 1) * (game ? 0.5 : 1), // short legs and room to read each clue: a game has to keep moving
    longest = game ? 2.2 : Infinity,
    pause = game ? 1 : 0.55 * pace,
    segs = [];
  let t = 0;
  const push = (s, d) => {
    segs.push({ ...s, t0: t, t1: t + d });
    t += d;
  };
  if (trip.intro !== false) push({ kind: "intro" }, 2.1);
  legs.forEach((leg, i) => {
    if (!leg) return push({ kind: "jump", leg: i }, 1.15 * Math.max(0.8, pace));
    push({ kind: "move", leg: i, mode: leg.mode }, Math.min(longest, legSeconds(leg.line.length) * pace));
    push({ kind: "stay", leg: i }, trip.stops[i + 1].photo ? 2.4 : pause);
  });
  if (trip.recap !== false) push({ kind: "recap" }, game ? COUNTDOWN + 3.2 : 5);
  return { segs, total: t };
}
const shot = (v, span, i) => ({ v, span, pitch: pitchFor(span), bearing: 11 * Math.sin(i * 1.9 + 0.6) });
// A game shows a land leg from further away, so its quick cuts stay calm.
const spanOf = ({ trip }, { line, way }) => spanFor(line.length, way) * (trip.guess && way !== "air" && way !== "sea" ? 1.6 : 1);
// The view wanted at p (0 to 1) of each kind of scene, before smoothing.
const SHOTS = {
  intro(film, s, p) {
    const { trip, legs, whole } = film,
      l = legs.find(Boolean),
      near = l ? spanOf(film, l) : 200,
      far = Math.max(whole.span, near * 3),
      k = smooth(p);
    return shot(vec(trip.stops[0]), Math.exp(Math.log(far) * (1 - k) + Math.log(near) * k), 0);
  },
  recap({ trip, whole }, s, p) {
    const turns = trip.guess && whole.span > 11000, // a trip round the world: the globe turns once more past all of it
      home = trip.stops[trip.stops.length - 1];
    if (turns) return { v: toVec(home.lng + 300 * p, 12), span: whole.span, pitch: 8, bearing: 0 };
    return { ...whole, pitch: Math.min(14, pitchFor(whole.span)), bearing: -5 + 10 * p };
  },
  jump({ trip }, s, p) {
    const a = trip.stops[s.leg],
      b = trip.stops[s.leg + 1];
    return shot(slerp(vec(a), vec(b), smooth(p)), Math.max(90, km([a.lng, a.lat], [b.lng, b.lat]) * 1.1), 0);
  },
  move: (film, s, p) => follow(film, s.leg, cruise(p)),
  stay: (film, s) => follow(film, s.leg, 1),
};
// Looks a little ahead of the traveller, and widens in the middle of a leg.
function follow(film, i, done) {
  const { line } = film.legs[i],
    L = line.length,
    d = done * L,
    bump = Math.sin(Math.PI * clamp(done, 0, 1));
  return shot(pointAt(line, d + L * 0.06 * bump), spanOf(film, film.legs[i]) * (1 + 0.22 * Math.sin(Math.PI * done)), i);
}
// Camera track: sample the wanted shots, then blur them in time. That gives one unbroken glide through every cut.
function cameraTrack(film, segAt) {
  const n = Math.ceil(film.total * RATE) + 1,
    rows = Array.from({ length: n }, (_, i) => {
      const time = Math.min(film.total - 1e-6, i / RATE),
        s = segAt(time),
        r = SHOTS[s.kind](film, s, (time - s.t0) / (s.t1 - s.t0));
      return [...r.v, Math.log(r.span), r.pitch, r.bearing];
    }),
    track = blur(rows, 0.42 * RATE);
  return (time) => {
    const x = clamp(time * RATE, 0, n - 1),
      i = Math.min(n - 2, Math.floor(x)),
      f = n > 1 ? x - i : 0,
      a = track[i],
      b = track[Math.min(n - 1, i + 1)],
      m = a.map((q, k) => q + (b[k] - q) * f);
    return { v: norm(m), span: Math.exp(m[3]), pitch: m[4], bearing: m[5] };
  };
}
// How strongly stop i's name shows at a moment: in before you set off or arrive, out once you are on your way.
// In a game the next stop stays a surprise until the traveller is there, and the closing map names nothing.
function labelAt(film, i, time, st) {
  const game = film.trip.guess,
    soon = game ? 0.94 : 0.62,
    gone = game ? 0.12 : 0.45;
  if (st.kind === "recap") return game ? 0 : smooth((st.sec - 0.7 - Math.min(0.9, i * 0.07)) / 0.4);
  const { segs, total } = film,
    shown = [0];
  for (const m of segs.filter((s) => s.kind === "move")) {
    const len = m.t1 - m.t0;
    if (m.leg === i) shown.push(Math.min(smooth((time - m.t0 + 0.9) / 0.35), 1 - smooth((time - m.t0 - len * gone) / 0.45)));
    if (m.leg + 1 === i) {
      const next = segs.find((x) => x.t0 >= m.t1 && x.kind !== "stay"),
        end = next ? next.t0 + (next.kind === "move" ? 0 : 0.5) : total;
      shown.push(Math.min(smooth((time - (m.t0 + len * soon)) / 0.35), 1 - smooth((time - end) / 0.4)));
    }
  }
  if (st.kind === "intro" && i === 0) shown.push(smooth((st.p - 0.8) / 0.18));
  return Math.max(...shown);
}
// The vehicle on a leg. It grows in at the start and shrinks away at the end, unless the next leg keeps the same vehicle.
function vehicleAt({ legs }, s, st) {
  const leg = legs[st.leg],
    same = (i) => !!(legs[i] && legs[i + 1] && legs[i].mode === legs[i + 1].mode),
    grows = s.kind === "move",
    stays = same(grows ? st.leg - 1 : st.leg),
    fade = grows ? smooth(st.sec / 0.3) : 1 - smooth(st.sec / 0.35);
  return {
    mode: leg.mode,
    color: leg.color,
    leg: st.leg,
    d: st.drawn[st.leg] * leg.line.length,
    way: leg.way,
    scale: stays ? 1 : fade,
  };
}
// The ring round a stop just reached, or just left at the start of a trip.
function pulseAt({ segs, legs }, time) {
  const starts = (x) => x.kind === "stay" || (x.kind === "move" && !legs[x.leg - 1]),
    s = segs.filter((x) => starts(x) && time >= x.t0 && time < x.t0 + 1).pop();
  return s ? { stop: s.kind === "stay" ? s.leg + 1 : s.leg, p: time - s.t0 } : null;
}
function share(i, leg, now) {
  if (i < leg) return 1;
  return i > leg ? 0 : now;
}
function moment(film, s, time) {
  const { legs, total, before } = film,
    p = clamp((time - s.t0) / (s.t1 - s.t0), 0, 1),
    at = s.leg ?? (s.kind === "intro" ? -1 : legs.length),
    now = s.kind === "move" ? cruise(p) : 1,
    drawn = legs.map((l, i) => (l ? share(i, at, now) : 0)),
    legKm = legs[at] ? drawn[at] * measured(legs[at]) : 0;
  return {
    time,
    total,
    kind: s.kind,
    p,
    sec: time - s.t0,
    left: s.t1 - time,
    leg: at,
    drawn,
    km: before[clamp(at, 0, legs.length)] + legKm,
    legKm,
    vehicle: null,
    pulse: pulseAt(film, time),
  };
}

// trip: {title, stops[], pace, intro, recap}; legs[i] joins stop i to i+1: {line, way, mode} or null for a jump to a new trip.
export function makePlan(trip, legs, { aspect = 9 / 16 } = {}) {
  const { segs, total } = timeline(trip, legs),
    before = [0],
    points = [...trip.stops.map(vec), ...legs.filter(Boolean).flatMap((l) => sample(l.line))],
    film = { trip, legs, segs, total, before, whole: fit(points, aspect) };
  legs.forEach((l, i) => before.push(before[i] + measured(l)));
  const segAt = (time) => segs.find((s) => time < s.t1) || segs[segs.length - 1],
    camera = cameraTrack(film, segAt);
  function at(when) {
    const time = clamp(when, 0, total),
      s = segAt(Math.min(time, total - 1e-6)),
      st = moment(film, s, time);
    st.cam = camera(time);
    if (legs[st.leg]) st.vehicle = vehicleAt(film, s, st);
    st.labels = trip.stops.map((_, i) => ({ i, o: labelAt(film, i, time, st) })).filter((l) => l.o > 0.01);
    return st;
  }
  const spots = new Set(trip.stops.map((s) => `${s.name}|${s.lng.toFixed(2)}|${s.lat.toFixed(2)}`));
  return { total, segs, at, before, km: before[before.length - 1], places: spots.size, whole: film.whole };
}

const sample = (line) => {
  const out = [];
  for (let i = 0; i <= 12; i++) out.push(pointAt(line, (line.length * i) / 12));
  return out;
};
// Centre and width that hold every point, with room for the title below.
function fit(vs, aspect) {
  let c = norm(vs.reduce((a, b) => add(a, b), [0, 0, 0]));
  if (!Number.isFinite(c[0]) || Math.hypot(...c) < 0.5) c = vs[0];
  let span = 0;
  for (let pass = 0; pass < 2; pass++) {
    const e = norm(cross([0, 0, 1], c)),
      n = cross(c, e);
    let x0 = Infinity,
      x1 = -Infinity,
      y0 = Infinity,
      y1 = -Infinity,
      far = 0;
    for (const v of vs) {
      const x = dot(v, e),
        y = dot(v, n);
      x0 = Math.min(x0, x);
      x1 = Math.max(x1, x);
      y0 = Math.min(y0, y);
      y1 = Math.max(y1, y);
      far = Math.max(far, Math.acos(clamp(dot(v, c), -1, 1)));
    }
    const tall = 1 / aspect,
      need = Math.max((x1 - x0) * (aspect < 1 ? 1 : tall), (y1 - y0) / (aspect < 1 ? tall * 0.62 : 0.62));
    span = clamp(Math.max(need * R * 1.38, 60), 60, 15500);
    if (far < 1.2) c = norm(add(add(c, e, (x0 + x1) / 2), n, (y0 + y1) / 2 - (y1 - y0) * 0.1));
  }
  return { v: c, span };
}
function blur(rows, sigma) {
  const r = Math.ceil(sigma * 2.6),
    w = [];
  for (let i = -r; i <= r; i++) w.push(Math.exp(-(i * i) / (2 * sigma * sigma)));
  const sum = w.reduce((a, b) => a + b, 0),
    n = rows.length;
  return rows.map((row, i) =>
    row.map((_, k) => {
      let s = 0;
      for (let j = -r; j <= r; j++) s += rows[clamp(i + j, 0, n - 1)][k] * w[j + r];
      return s / sum;
    }),
  );
}
