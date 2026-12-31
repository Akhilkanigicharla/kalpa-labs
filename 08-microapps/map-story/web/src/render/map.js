// The base map: sea, graticule, land, borders, Indian states, lakes, highlights and country colouring (live data).
// Paths are built once per region in Mercator units (Path2D) and drawn through the camera transform, so a frame costs a few
// hundred path fills, not ninety thousand point projections. Regions outside the view are skipped.

import { mercBox, viewBox, transform } from "../geo/project.js";
import { colorOf } from "./paper.js";

const INDIA = [68, 6, 98, 37.5];

export function regionPath(world, r, makePath) {
  if (r._path) return r._path;
  const p = makePath();
  for (let i = 0; i < r.rings.length; i++) {
    const ring = world.ring(r, i);
    for (let j = 0; j < ring.length; j += 2) {
      const lat = Math.max(-85, Math.min(85, ring[j + 1]));
      const y = Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) * (180 / Math.PI);
      if (j === 0) p.moveTo(ring[j], y); else p.lineTo(ring[j], y);
    }
    p.closePath();
  }
  r._path = p;
  r._mb = mercBox(r.bbox);
  return p;
}

const overlaps = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];

// Copies of the world to draw so a camera over the Pacific (longitudes past 180) still sees land on both sides.
export function worldCopies(vb) {
  const out = [0];
  if (vb[2] > 180) out.push(360);
  if (vb[0] < -180) out.push(-360);
  return out;
}

// Five quantile classes for country colouring; returns a function value -> class 0..4 and the class breaks for the legend.
export function classify(values) {
  const v = Object.values(values).filter(Number.isFinite).sort((a, b) => a - b);
  if (!v.length) return { cls: () => -1, breaks: [] };
  const breaks = [1, 2, 3, 4].map((k) => v[Math.min(v.length - 1, Math.floor((k * v.length) / 5))]);
  return { cls: (x) => (Number.isFinite(x) ? breaks.filter((b) => x >= b).length : -1), breaks, min: v[0], max: v[v.length - 1] };
}

const mix = (a, b, t) => {
  const p = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const [x, y] = [p(a), p(b)];
  return "#" + x.map((c, i) => Math.round(c + (y[i] - c) * t).toString(16).padStart(2, "0")).join("");
};
export const classColor = (theme, k) => mix(theme.land, theme.accent2, 0.15 + k * 0.2);

export function drawMap(ctx, { world, cam, W, H, theme, makePath, scene, local, appear }) {
  const aspect = W / H, t = transform(cam, W, H), vb = viewBox(cam, aspect), px = 1 / t.k;
  ctx.save();
  ctx.fillStyle = theme.sea;
  ctx.globalAlpha = 0.55;
  ctx.fillRect(0, 0, W, H);
  ctx.globalAlpha = 1;
  ctx.setTransform(t.k, 0, 0, -t.k, t.tx, t.ty);
  // graticule: denser when zoomed in, like a printed atlas sheet
  const step = cam.w > 120 ? 15 : cam.w > 40 ? 10 : cam.w > 12 ? 5 : 1;
  ctx.strokeStyle = theme.grid;
  ctx.lineWidth = px;
  ctx.beginPath();
  for (let x = Math.floor(vb[0] / step) * step; x <= vb[2]; x += step) { ctx.moveTo(x, vb[1]); ctx.lineTo(x, vb[3]); }
  for (let y = Math.floor(vb[1] / step) * step; y <= vb[3]; y += step) { ctx.moveTo(vb[0], y); ctx.lineTo(vb[2], y); }
  ctx.stroke();
  const ch = scene && scene.choropleth && Object.keys(scene.choropleth.values || {}).length ? scene.choropleth : null;
  const cl = ch ? classify(ch.values) : null;
  const chA = ch ? appear(local, 0.3, 0.8) : 0;
  const zoomedIn = cam.w < 50 && overlaps(vb, mercBox(INDIA));
  for (const dx of worldCopies(vb)) {
    const shifted = [vb[0] - dx, vb[1], vb[2] - dx, vb[3]];
    ctx.save();
    ctx.translate(dx, 0);
    ctx.lineJoin = "round";
    for (const r of world.countries) {
      const p = regionPath(world, r, makePath);
      if (!overlaps(r._mb, shifted)) continue;
      ctx.fillStyle = theme.land;
      ctx.fill(p);
      if (cl) {
        const k = cl.cls(ch.values[r.iso]);
        if (k >= 0) { ctx.globalAlpha = chA; ctx.fillStyle = classColor(theme, k); ctx.fill(p); ctx.globalAlpha = 1; }
      }
      ctx.strokeStyle = theme.landEdge;
      ctx.lineWidth = 1.1 * px * (cam.w < 30 ? 1.4 : 1);
      ctx.stroke(p);
    }
    if (zoomedIn) {
      ctx.strokeStyle = theme.state;
      ctx.lineWidth = 0.8 * px;
      ctx.setLineDash([3 * px, 2 * px]);
      for (const s of world.states) { const p = regionPath(world, s, makePath); if (overlaps(s._mb, shifted)) ctx.stroke(p); }
      ctx.setLineDash([]);
    }
    ctx.fillStyle = theme.lake;
    for (const l of world.lakes) { if (!l.bbox) continue; const p = regionPath(world, l, makePath); if (overlaps(l._mb, shifted)) ctx.fill(p); }
    for (const h of (scene && scene.highlight) || []) drawHighlight(ctx, world, h, theme, makePath, appear(local, h.at || 0), px);
    ctx.restore();
  }
  ctx.restore();
  return t;
}

function drawHighlight(ctx, world, h, theme, makePath, a, px) {
  if (a <= 0) return;
  const p = regionPath(world, h.r, makePath), b = h.r._mb;
  ctx.save();
  ctx.globalAlpha = 0.62 * a;
  ctx.fillStyle = colorOf(theme, h.color);
  ctx.fill(p);
  ctx.globalAlpha = a;
  ctx.clip(p);
  ctx.strokeStyle = theme.hatch;
  ctx.lineWidth = 1.5 * px;
  ctx.beginPath();
  const gap = 9 * px, span = b[2] - b[0] + (b[3] - b[1]);
  for (let d = 0; d < span; d += gap) { ctx.moveTo(b[0] + d, b[1]); ctx.lineTo(b[0] + d - (b[3] - b[1]), b[3]); }
  ctx.stroke();
  ctx.restore();
  ctx.save();
  ctx.globalAlpha = a;
  ctx.strokeStyle = colorOf(theme, h.color);
  ctx.lineWidth = 2.4 * px;
  ctx.stroke(p);
  ctx.restore();
}
