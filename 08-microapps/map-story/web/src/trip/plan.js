// The film plan: turns a trip with measured legs into a timeline, and answers "what is on screen at second t".
// Pure maths (no drawing), so tests can check every moment and the preview and the export can never disagree.
import { toVec, dot, cross, norm, add, pointAt, slerp, km, R } from "./geo.js";

const RATE = 30, clamp = (x, a, b) => Math.max(a, Math.min(b, x));
export const smooth = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const cruise = (x) => { const e = 0.16; x = clamp(x, 0, 1); const v = 1 / (1 - e); // speeds up, holds, slows down
  return x < e ? v * x * x / (2 * e) : x > 1 - e ? 1 - v * (1 - x) ** 2 / (2 * e) : v * (x - e / 2); };

export const COUNTDOWN = 2.1; // seconds that "3, 2, 1" takes before a guessing game shows its answer
export const PACE = Object.freeze({ calm: 1.35, normal: 1, quick: 0.68 });
const legSeconds = (d) => clamp(1.7 + 0.88 * Math.log2(1 + d / 60), 1.9, 8.5);
export const spanFor = (d, way) => (way === "air" || way === "sea" ? clamp(d * 0.85, 120, 9500) : clamp(d * 0.6, 42, 2600)); // km across the short side
const pitchFor = (span) => 50 - 38 * smooth((Math.log10(span) - 2.2) / 1.6);

// trip: {title, stops[], pace, intro, recap}; legs[i] joins stop i to i+1: {line, way, mode} or null for a jump to a new trip.
export function makePlan(trip, legs, { aspect = 9 / 16 } = {}) {
  const pace = (PACE[trip.pace] || 1) * (trip.guess ? 0.5 : 1), segs = []; // a game moves faster, but stops longer to let a clue be read
  const near = (l) => spanFor(l.line.length, l.way) * (trip.guess && l.way !== "air" && l.way !== "sea" ? 1.6 : 1); // a game stays a little higher, so a coast or a border can be recognised
  let t = 0;
  const push = (s, d) => { segs.push({ ...s, t0: t, t1: t + d }); t += d; };
  if (trip.intro !== false) push({ kind: "intro" }, 2.1);
  legs.forEach((leg, i) => {
    if (!leg) return push({ kind: "jump", leg: i }, 1.15 * Math.max(0.8, pace));
    push({ kind: "move", leg: i, mode: leg.mode }, trip.guess ? Math.min(2.2, legSeconds(leg.line.length) * pace) : legSeconds(leg.line.length) * pace);
    push({ kind: "stay", leg: i }, trip.stops[i + 1].photo ? 2.4 : trip.guess ? 1 : 0.55 * pace);
  });
  if (trip.recap !== false) push({ kind: "recap" }, trip.guess ? 3.2 + COUNTDOWN : 5);
  const total = t, before = [0];
  legs.forEach((l, i) => before.push(before[i] + (l ? l.km ?? l.line.length : 0)));
  const seen = segs.filter((s) => s.kind === "move");
  const whole = fit(trip.stops.map((s) => toVec(s.lng, s.lat)).concat(...legs.filter(Boolean).map((l) => sample(l.line))), aspect);

  const segAt = (time) => segs.find((s) => time < s.t1) || segs[segs.length - 1];
  function raw(time) {
    const s = segAt(time), p = (time - s.t0) / (s.t1 - s.t0);
    if (s.kind === "intro") {
      const first = toVec(trip.stops[0].lng, trip.stops[0].lat), l = legs.find(Boolean), span = l ? near(l) : 200;
      return shot(first, Math.exp(Math.log(Math.max(whole.span, span * 3)) * (1 - smooth(p)) + Math.log(span) * smooth(p)), 0);
    }
    // a guess about a trip round the world ends on a turning globe, so the whole line is seen while people think
    if (s.kind === "recap" && trip.guess && whole.span > 11000) return { v: toVec(trip.stops[trip.stops.length - 1].lng + 300 * p, 12), span: whole.span, pitch: 8, bearing: 0 };
    if (s.kind === "recap") return { v: whole.v, span: whole.span, pitch: Math.min(14, pitchFor(whole.span)), bearing: -5 + 10 * p };
    const leg = legs[s.leg];
    if (s.kind === "jump") {
      const a = toVec(trip.stops[s.leg].lng, trip.stops[s.leg].lat), b = toVec(trip.stops[s.leg + 1].lng, trip.stops[s.leg + 1].lat), d = km([trip.stops[s.leg].lng, trip.stops[s.leg].lat], [trip.stops[s.leg + 1].lng, trip.stops[s.leg + 1].lat]);
      return shot(slerp(a, b, smooth(p)), Math.max(90, d * 1.1), 0);
    }
    const d = s.kind === "move" ? cruise(p) * leg.line.length : leg.line.length, span = near(leg);
    const ahead = pointAt(leg.line, d + leg.line.length * 0.06 * Math.sin(Math.PI * clamp(d / leg.line.length, 0, 1)));
    return shot(ahead, span * (1 + 0.22 * Math.sin(Math.PI * d / leg.line.length)), s.leg);
  }
  const shot = (v, span, i) => ({ v, span, pitch: pitchFor(span), bearing: 11 * Math.sin(i * 1.9 + 0.6) });

  // Camera track: sample the wanted shots, then blur them in time. That gives one unbroken glide through every cut.
  const n = Math.ceil(total * RATE) + 1, rows = Array.from({ length: n }, (_, i) => { const r = raw(Math.min(total - 1e-6, i / RATE)); return [...r.v, Math.log(r.span), r.pitch, r.bearing]; });
  const track = blur(rows, 0.42 * RATE);
  function camera(time) {
    const x = clamp(time * RATE, 0, n - 1), i = Math.min(n - 2, Math.floor(x)), f = n > 1 ? x - i : 0, a = track[i], b = track[Math.min(n - 1, i + 1)], m = a.map((q, k) => q + (b[k] - q) * f);
    return { v: norm(m), span: Math.exp(m[3]), pitch: m[4], bearing: m[5] };
  }

  function at(time) {
    time = clamp(time, 0, total);
    const s = segAt(Math.min(time, total - 1e-6)), p = clamp((time - s.t0) / (s.t1 - s.t0), 0, 1), leg = s.leg === undefined ? null : legs[s.leg];
    const st = { time, total, kind: s.kind, p, sec: time - s.t0, left: s.t1 - time, leg: s.leg ?? (s.kind === "intro" ? -1 : legs.length), cam: camera(time), drawn: [], vehicle: null, km: 0, legKm: 0, labels: [], pulse: null };
    legs.forEach((l, i) => { st.drawn.push(!l ? 0 : i < st.leg ? 1 : i > st.leg ? 0 : s.kind === "move" ? cruise(p) : 1); });
    st.km = before[Math.max(0, Math.min(legs.length, st.leg))] + (leg ? st.drawn[st.leg] * (leg.km ?? leg.line.length) : 0);
    if (leg) st.legKm = st.drawn[st.leg] * (leg.km ?? leg.line.length);
    if (leg) {
      const d = st.drawn[st.leg] * leg.line.length, next = legs[st.leg + 1], shrink = s.kind === "move" ? smooth((time - s.t0) / 0.3) : next && next.mode === leg.mode ? 1 : 1 - smooth(st.sec / 0.35);
      st.vehicle = { mode: leg.mode, color: leg.color, leg: st.leg, d, way: leg.way, scale: s.kind === "move" && prevSame(st.leg) ? 1 : shrink };
    }
    trip.stops.forEach((_, i) => { const o = labelAt(i, time, st); if (o > 0.01) st.labels.push({ i, o }); });
    const arrive = segs.filter((x) => (x.kind === "stay" || (x.kind === "move" && (x.leg === 0 || !legs[x.leg - 1]))) && time >= x.t0 && time < x.t0 + 1).pop();
    if (arrive) st.pulse = { stop: arrive.kind === "stay" ? arrive.leg + 1 : arrive.leg, p: time - arrive.t0 };
    return st;
  }
  const prevSame = (i) => i > 0 && legs[i - 1] && legs[i] && legs[i - 1].mode === legs[i].mode;
  function labelAt(i, time, st) {
    if (st.kind === "recap") return trip.guess ? 0 : smooth((st.sec - 0.7 - Math.min(0.9, i * 0.07)) / 0.4);
    let o = 0; const [early, late] = trip.guess ? [0.94, 0.12] : [0.62, 0.45]; // a clue waits until the traveller is there
    for (const m of seen) {
      if (m.leg === i) o = Math.max(o, Math.min(smooth((time - m.t0 + 0.9) / 0.35), 1 - smooth((time - m.t0 - (m.t1 - m.t0) * late) / 0.45)));
      if (m.leg + 1 === i) { const next = segs.find((x) => x.t0 >= m.t1 && x.kind !== "stay"), end = next ? next.t0 + (next.kind === "move" ? 0 : 0.5) : total; o = Math.max(o, Math.min(smooth((time - (m.t0 + (m.t1 - m.t0) * early)) / 0.35), 1 - smooth((time - end) / 0.4))); }
    }
    if (st.kind === "intro" && i === 0) o = Math.max(o, smooth((st.p - 0.8) / 0.18));
    return o;
  }
  return { total, segs, at, before, km: before[before.length - 1], places: new Set(trip.stops.map((s) => `${s.name}|${s.lng.toFixed(2)}|${s.lat.toFixed(2)}`)).size, whole };
}

const sample = (line) => { const out = []; for (let i = 0; i <= 12; i++) out.push(pointAt(line, line.length * i / 12)); return out; };
// Centre and width that hold every point, with room for the title below.
function fit(vs, aspect) {
  let c = norm(vs.reduce((a, b) => add(a, b), [0, 0, 0]));
  if (!Number.isFinite(c[0]) || Math.hypot(...c) < 0.5) c = vs[0];
  let span = 0;
  for (let pass = 0; pass < 2; pass++) {
    const e = norm(cross([0, 0, 1], c)), n = cross(c, e);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, far = 0;
    for (const v of vs) { const x = dot(v, e), y = dot(v, n); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); far = Math.max(far, Math.acos(clamp(dot(v, c), -1, 1))); }
    const tall = 1 / aspect, need = Math.max((x1 - x0) * (aspect < 1 ? 1 : tall), (y1 - y0) / (aspect < 1 ? tall * 0.62 : 0.62));
    span = clamp(Math.max(need * R * 1.38, 60), 60, 15500);
    if (far < 1.2) c = norm(add(add(c, e, (x0 + x1) / 2), n, (y0 + y1) / 2 - (y1 - y0) * 0.1));
  }
  return { v: c, span };
}
function blur(rows, sigma) {
  const r = Math.ceil(sigma * 2.6), w = [];
  for (let i = -r; i <= r; i++) w.push(Math.exp(-(i * i) / (2 * sigma * sigma)));
  const sum = w.reduce((a, b) => a + b, 0), n = rows.length;
  return rows.map((row, i) => row.map((_, k) => { let s = 0; for (let j = -r; j <= r; j++) s += rows[clamp(i + j, 0, n - 1)][k] * w[j + r]; return s / sum; }));
}
