import test from "node:test";
import assert from "node:assert/strict";
import { merc, unmerc, fit, flyPath, slerp, distanceKm, routeLine, transform, toScreen } from "../src/geo/project.js";

const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

test("mercator round trip and clamping", () => {
  for (const [lon, lat] of [[0, 0], [78.5, 17.4], [-74, 40.7], [151, -33.9]]) {
    const [x, y] = merc(lon, lat), [l2, f2] = unmerc(x, y);
    close(l2, lon); close(f2, lat, 1e-9);
  }
  assert.ok(Number.isFinite(merc(0, 90)[1]), "poles are clamped, never Infinity");
});

test("fit keeps the whole box in the frame for every aspect", () => {
  for (const aspect of [9 / 16, 1, 16 / 9]) {
    const cam = fit([68, 6, 98, 37.5], aspect);
    const t = transform(cam, 1000 * aspect, 1000);
    for (const [lon, lat] of [[68, 6], [98, 37.5]]) {
      const [x, y] = toScreen(lon, lat, t);
      assert.ok(x >= 0 && x <= 1000 * aspect && y >= 0 && y <= 1000, `${aspect}: ${x},${y}`);
    }
  }
});

test("van Wijk-Nuij path hits both ends exactly and zooms out between far places", () => {
  const a = fit([68, 6, 98, 37.5], 9 / 16), b = fit([-10, 35, 30, 60], 9 / 16);
  const f = flyPath(a, b);
  for (const k of ["cx", "cy", "w"]) { close(f(0)[k], a[k], 1e-6); close(f(1)[k], b[k], 1e-6); }
  assert.ok(f(0.5).w > Math.max(a.w, b.w), "mid-flight is wider than both ends (zoom out, pan, zoom in)");
  assert.ok(f.S > 0);
});

test("van Wijk-Nuij pure zoom (same centre) is smooth and monotonic", () => {
  const a = { cx: 10, cy: 10, w: 100 }, b = { cx: 10, cy: 10, w: 10 };
  const f = flyPath(a, b);
  let prev = Infinity;
  for (let s = 0; s <= 1.0001; s += 0.1) { const w = f(Math.min(1, s)).w; assert.ok(w <= prev + 1e-9); prev = w; }
  close(f(1).w, 10, 1e-9);
});

test("great circles: London to Mumbai is about 7,190 km and slerp ends match", () => {
  const lon = [-0.12, 51.5], bom = [72.88, 19.07];
  const d = distanceKm(lon, bom);
  assert.ok(d > 7100 && d < 7250, String(d));
  assert.deepEqual(slerp(lon, bom, 0).map((v) => +v.toFixed(6)), lon);
  const end = slerp(lon, bom, 1);
  close(end[0], bom[0], 1e-6); close(end[1], bom[1], 1e-6);
});

test("routes across the Pacific are unwrapped, never jump across the map", () => {
  const r = routeLine([[139.7, 35.7], [-122.4, 37.8]]);
  for (let i = 1; i < r.pts.length; i++) assert.ok(Math.abs(r.pts[i][0] - r.pts[i - 1][0]) < 20);
  assert.ok(r.total > 8000 && r.total < 8400, String(r.total));
  assert.equal(r.cum.length, r.pts.length);
});
