// Camera maths for Map Story Studio: Web Mercator (same projection as the Claude skill's renderer, so a story looks the same
// in both), boxes fitted to the frame, the van Wijk-Nuij smooth zoom-and-pan path (IEEE InfoVis 2003; rho = sqrt 2, the value
// their users preferred) and great-circle points for routes. Pure functions, no DOM, tested in test/project.test.js.

const RAD = Math.PI / 180;
const MAX_LAT = 85;

export const clampLat = (lat) => Math.max(-MAX_LAT, Math.min(MAX_LAT, lat));

// Mercator x/y in degrees-like units: x = lon, y grows north. Using degrees keeps numbers readable in tests.
export function merc(lon, lat) {
  const y = Math.log(Math.tan(Math.PI / 4 + (clampLat(lat) * RAD) / 2)) / RAD;
  return [lon, y];
}

export function unmerc(x, y) {
  return [x, (2 * Math.atan(Math.exp(y * RAD)) - Math.PI / 2) / RAD];
}

// [west, south, east, north] in degrees -> Mercator box.
export function mercBox(b) {
  const [x0, y0] = merc(b[0], b[1]);
  const [x1, y1] = merc(b[2], b[3]);
  return [x0, y0, x1, y1];
}

// A camera is {cx, cy, w}: centre and visible width in Mercator units. fit() pads the box and grows the short side so the
// whole box shows in a frame of the given aspect (width / height).
export function fit(box, aspect, pad = 0.08) {
  const m = mercBox(box);
  let w = Math.max(m[2] - m[0], 0.05), h = Math.max(m[3] - m[1], 0.05);
  w *= 1 + pad * 2; h *= 1 + pad * 2;
  if (w / h < aspect) w = h * aspect;
  return { cx: (m[0] + m[2]) / 2, cy: (m[1] + m[3]) / 2, w: Math.min(w, 400) };
}

// Screen transform for a camera in a frame of W x H pixels: Mercator point -> pixel.
export function transform(cam, W, H) {
  const k = W / cam.w;
  return { k, tx: W / 2 - cam.cx * k, ty: H / 2 + cam.cy * k };
}

export function toScreen(lon, lat, t) {
  const [x, y] = merc(lon, lat);
  return [x * t.k + t.tx, -y * t.k + t.ty];
}

// The visible Mercator box of a camera (for culling).
export function viewBox(cam, aspect) {
  const h = cam.w / aspect;
  return [cam.cx - cam.w / 2, cam.cy - h / 2, cam.cx + cam.w / 2, cam.cy + h / 2];
}

const RHO = Math.SQRT2, R2 = RHO * RHO, R4 = R2 * R2, EPS = 1e-6;

// van Wijk & Nuij: returns f(s) for s in [0, 1] giving the camera, zooming out while panning far and back in.
export function flyPath(a, b) {
  const ux = b.cx - a.cx, uy = b.cy - a.cy, d2 = ux * ux + uy * uy, w0 = a.w, w1 = b.w;
  if (d2 < EPS * EPS) {
    const S = Math.log(w1 / w0) / RHO;
    return Object.assign((s) => ({ cx: a.cx + s * ux, cy: a.cy + s * uy, w: w0 * Math.exp(RHO * s * S) }), { S: Math.abs(S) });
  }
  const d = Math.sqrt(d2);
  const b0 = (w1 * w1 - w0 * w0 + R4 * d2) / (2 * w0 * R2 * d);
  const b1 = (w1 * w1 - w0 * w0 - R4 * d2) / (2 * w1 * R2 * d);
  const r0 = Math.log(Math.sqrt(b0 * b0 + 1) - b0);
  const r1 = Math.log(Math.sqrt(b1 * b1 + 1) - b1);
  const S = (r1 - r0) / RHO;
  const f = (s) => {
    const z = s * S, c0 = Math.cosh(r0);
    const u = (w0 / (R2 * d)) * (c0 * Math.tanh(RHO * z + r0) - Math.sinh(r0));
    return { cx: a.cx + u * ux, cy: a.cy + u * uy, w: (w0 * c0) / Math.cosh(RHO * z + r0) };
  };
  return Object.assign(f, { S });
}

export const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
export const easeOut = (t) => 1 - Math.pow(1 - t, 3);
export const clamp01 = (t) => (t < 0 ? 0 : t > 1 ? 1 : t);

// Great-circle point between two [lon, lat] points at fraction f (spherical linear interpolation).
export function slerp(p, q, f) {
  const [l1, f1, l2, f2] = [p[0] * RAD, p[1] * RAD, q[0] * RAD, q[1] * RAD];
  const v1 = [Math.cos(f1) * Math.cos(l1), Math.cos(f1) * Math.sin(l1), Math.sin(f1)];
  const v2 = [Math.cos(f2) * Math.cos(l2), Math.cos(f2) * Math.sin(l2), Math.sin(f2)];
  const dot = Math.max(-1, Math.min(1, v1[0] * v2[0] + v1[1] * v2[1] + v1[2] * v2[2]));
  const om = Math.acos(dot);
  if (om < 1e-9) return [p[0], p[1]];
  const s1 = Math.sin((1 - f) * om) / Math.sin(om), s2 = Math.sin(f * om) / Math.sin(om);
  const x = s1 * v1[0] + s2 * v2[0], y = s1 * v1[1] + s2 * v2[1], z = s1 * v1[2] + s2 * v2[2];
  return [Math.atan2(y, x) / RAD, Math.atan2(z, Math.hypot(x, y)) / RAD];
}

// Great-circle distance in km (mean Earth radius 6371 km).
export function distanceKm(p, q) {
  const dl = (q[0] - p[0]) * RAD, f1 = p[1] * RAD, f2 = q[1] * RAD;
  const h = Math.sin((f2 - f1) / 2) ** 2 + Math.cos(f1) * Math.cos(f2) * Math.sin(dl / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)));
}

// A route through several stops as a dense list of [lon, lat], with the cumulative length (km) at each point, so a fraction of
// the route can be drawn. Longitudes are unwrapped so a Pacific crossing does not jump across the map.
export function routeLine(stops, perLeg = 48) {
  const pts = [], cum = [];
  let total = 0;
  for (let i = 0; i < stops.length - 1; i++) {
    for (let j = i === 0 ? 0 : 1; j <= perLeg; j++) {
      const p = slerp(stops[i], stops[i + 1], j / perLeg);
      if (pts.length) {
        const prev = pts[pts.length - 1];
        while (p[0] - prev[0] > 180) p[0] -= 360;
        while (p[0] - prev[0] < -180) p[0] += 360;
        total += distanceKm(prev, p);
      }
      pts.push(p); cum.push(total);
    }
  }
  return { pts, cum, total };
}
