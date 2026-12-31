// Earth maths for the trip maker. Points are [lng, lat] in degrees; vectors are unit [x, y, z] with z through the north pole.
export const R = 6371.0088; // km, mean Earth radius (IUGG)
const D = Math.PI / 180;

export const toVec = (lng, lat) => {
  const c = Math.cos(lat * D);
  return [c * Math.cos(lng * D), c * Math.sin(lng * D), Math.sin(lat * D)];
};
export const toLngLat = (v) => [Math.atan2(v[1], v[0]) / D, Math.atan2(v[2], Math.hypot(v[0], v[1])) / D];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const norm = (a) => {
  const l = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};
export const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];

export function km(a, b) {
  const s1 = Math.sin(((b[1] - a[1]) * D) / 2),
    s2 = Math.sin(((b[0] - a[0]) * D) / 2);
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(s1 * s1 + Math.cos(a[1] * D) * Math.cos(b[1] * D) * s2 * s2)));
}

export function slerp(a, b, t) {
  const o = Math.acos(Math.max(-1, Math.min(1, dot(a, b))));
  if (o < 1e-9) return a;
  const s = Math.sin(o);
  return add(
    a.map((x) => (x * Math.sin((1 - t) * o)) / s),
    b,
    Math.sin(t * o) / s,
  );
}

// Shortest way over the globe, bowed sideways a little (bow 0 = exact great circle) so there-and-back flights don't overlap.
export function arc(a, b, bow = 0) {
  const u = toVec(...a),
    v = toVec(...b),
    d = km(a, b),
    n = Math.max(24, Math.min(256, Math.round(d / 40))),
    side = norm(cross(u, v));
  const out = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    out.push(toLngLat(norm(add(slerp(u, v, t), side, Math.sin(Math.PI * t) * bow * Math.min(1, d / R)))));
  }
  out[0] = a;
  out[n] = b;
  return out;
}

// A line ready for animation: unit vectors, running km, and lookup by distance.
export function measure(points) {
  const v = points.map((p) => toVec(p[0], p[1])),
    at = [0];
  for (let i = 1; i < points.length; i++) at.push(at[i - 1] + km(points[i - 1], points[i]));
  return { points, v, at, length: at[at.length - 1] };
}
export function indexAt(line, d) {
  let lo = 0,
    hi = line.at.length - 1;
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1;
    if (line.at[m] <= d) lo = m;
    else hi = m;
  }
  return lo;
}
export function pointAt(line, d) {
  d = Math.max(0, Math.min(line.length, d));
  const i = indexAt(line, d),
    s = line.at[i + 1] - line.at[i];
  return s > 0 ? slerp(line.v[i], line.v[i + 1], (d - line.at[i]) / s) : line.v[i];
}
// The same line with wiggles smaller than `step` km smoothed away, its running distance kept on the real length, so a road drawn
// from far off is a clean stroke and the vehicle on it still counts true kilometres.
export function soften(line, step) {
  const n = Math.min(1600, Math.max(12, Math.round(line.length / step) * 2)),
    raw = [];
  for (let i = 0; i <= n; i++) raw.push(pointAt(line, (line.length * i) / n));
  const v = raw.map((p, i) => {
    const r = Math.min(3, i, n - i);
    if (!r) return p;
    let s = [0, 0, 0];
    for (let j = -r; j <= r; j++) s = add(s, raw[i + j], Math.exp(-(j * j) / 4.5));
    return norm(s);
  });
  return { points: v.map(toLngLat), v, at: v.map((_, i) => (line.length * i) / n), length: line.length };
}
