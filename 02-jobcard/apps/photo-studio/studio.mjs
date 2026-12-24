// Kalpa Photo Studio: canvas helpers for the face finder, straightening, light/colour and the person mask.
// Browser only (canvas); the maths lives in adjust.mjs and quality.mjs, which have unit tests.
import { rotatedSize, rotPoint, regionStats, percentile, autoTone, applyTone, maskToAlpha, orientMask, resampleMask, crownFromMask, sharpness } from './adjust.mjs';
import { faceSummary, headBox, blendSummary } from './quality.mjs';

export const MAX_WORK_SIDE = 4000; // big enough for Canada's 1800 px upload, small enough for phone memory

const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };

// The photo (and its mask) rotated by deg about the centre, at most MAX_WORK_SIDE pixels on the long side.
// Rotation is the only geometry change the app makes; the canvas grows so no corner is cut.
export function workScale(w, h) { return Math.min(1, MAX_WORK_SIDE / Math.max(w, h)); }
export function rotated(src, w, h, deg, fill = null) {
  const k = workScale(w, h);
  return { canvas: drawRotated(src, w * k, h * k, deg, fill), scale: k };
}
// Draw src scaled to sw x sh, rotated by deg into a canvas of rotatedSize(sw, sh, deg). The mask uses the same call
// with the photo's sw x sh, so it lines up with the photo pixel for pixel.
export function drawRotated(src, sw, sh, deg, fill = null) {
  const out = rotatedSize(sw, sh, deg), c = canvas(out.w, out.h), ctx = c.getContext('2d');
  if (fill) { ctx.fillStyle = fill; ctx.fillRect(0, 0, c.width, c.height); }
  ctx.imageSmoothingQuality = 'high';
  ctx.translate(c.width / 2, c.height / 2); ctx.rotate((deg * Math.PI) / 180); ctx.translate(-sw / 2, -sh / 2);
  ctx.drawImage(src, 0, 0, sw, sh);
  return c;
}

// Points in the original photo -> points in rotated(…) (same scale cap and rotation).
export function toWork(p, w, h, deg, scale) {
  return rotPoint({ x: p.x * scale, y: p.y * scale }, w * scale, h * scale, deg);
}

function mapFace(f, fn) {
  const o = {};
  for (const [k, v] of Object.entries(f)) o[k] = v && typeof v.x === 'number' && typeof v.w !== 'number' ? fn(v) : v;
  return o;
}

// Everything measured once per photo from the finder's small copy. Returns null when no finder result.
// Coordinates come back in the ORIGINAL photo's pixels; app.js maps them to the straightened copy with toWork.
export function measure(result, origW, origH) {
  if (!result) return null;
  const { small, faces } = result, sw = small.width, sh = small.height, ks = origW / sw;
  const data = small.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, sw, sh).data;
  const m = { faces: faces.length, ms: result.ms, face: null, blend: null, light: null, clip: null, bg: null, sharp: null, crownY: null, mask: null, tone: null };
  let conf = result.mask ? resampleMask(result.mask.conf, result.mask.w, result.mask.h, sw, sh) : null;
  const all = regionStats(data, sw, sh);
  if (faces.length) {
    const big = faces.map(f => ({ f, s: faceSummary(f.landmarks, sw, sh) })).sort((a, b) => b.s.faceBox.w * b.s.faceBox.h - a.s.faceBox.w * a.s.faceBox.h)[0];
    const s = big.s, fb = s.faceBox;
    if (conf) conf = orientMask(conf, sw, sh, { x: fb.x + fb.w / 2, y: fb.y + fb.h / 2 });
    m.blend = blendSummary(big.f.blend);
    const inner = { x: fb.x + fb.w * 0.15, y: fb.y + fb.h * 0.2, w: fb.w * 0.7, h: fb.h * 0.6 };
    const left = regionStats(data, sw, sh, { ...inner, w: inner.w / 2 }), right = regionStats(data, sw, sh, { ...inner, x: inner.x + inner.w / 2, w: inner.w / 2 });
    const face = regionStats(data, sw, sh, inner);
    if (left && right) m.light = { left: left.mean, right: right.mean };
    if (face) m.clip = { low: face.clipLow, high: face.clipHigh };
    m.sharp = sharpness(data, sw, sh, inner);
    if (conf) m.crownY = crownFromMask(conf, sw, sh, fb.x + fb.w * 0.25, fb.x + fb.w * 0.75, s.top.y);
    const up = p => ({ x: p.x * ks, y: p.y * ks });
    m.face = mapFace(s, up);
    m.face.faceBox = { x: fb.x * ks, y: fb.y * ks, w: fb.w * ks, h: fb.h * ks };
    if (m.crownY != null) m.crownY *= ks;
  }
  const bg = conf ? regionStats(data, sw, sh, undefined, { mask: conf, keep: v => v < 0.2 })
    : regionStats(data, sw, sh, { x: 0, y: 0, w: sw, h: sh * 0.08 }); // no mask: the strip along the top
  if (bg) m.bg = { std: bg.std, mean: bg.mean, rgb: bg.rgb };
  m.tone = autoTone({ p99: percentile(data, sw, sh, 0.99), bgRgb: conf && bg ? bg.rgb : null, allRgb: all && all.rgb });
  if (conf) {
    const a = maskToAlpha(conf, sw, sh), c = canvas(sw, sh);
    c.getContext('2d').putImageData(new ImageData(a, sw, sh), 0, 0);
    m.mask = c; // alpha = person, same size as the small copy; drawn scaled onto the photo
  }
  return m;
}

// Head box for the straightened copy, from the measured face (original pixels) and the rotation applied.
export function workHeadBox(m, origW, origH, deg, scale) {
  const fn = p => toWork(p, origW, origH, deg, scale);
  const f = mapFace(m.face, fn);
  const crown = m.crownY != null ? fn({ x: (m.face.cheekL.x + m.face.cheekR.x) / 2, y: m.crownY }).y : null;
  return { box: headBox(f, crown), face: f };
}

// Final pixels for one crop: person drawn from the straightened copy, then light/colour, then (optional) the mask
// over a perfectly flat background colour. No pixel of the face is moved or reshaped.
export function compose({ work, workMask, cr, w, h, fill, tone, useMask }) {
  const c = canvas(w, h), ctx = c.getContext('2d', { willReadFrequently: true });
  ctx.fillStyle = fill; ctx.fillRect(0, 0, w, h);
  const k = w / cr.w;
  const draw = (g, img) => { g.imageSmoothingQuality = 'high'; g.drawImage(img, -cr.x * k, -cr.y * k, img.width * k, img.height * k); };
  const p = canvas(w, h), pg = p.getContext('2d', { willReadFrequently: true });
  draw(pg, work); // transparent outside the photo, so the flat fill below shows there
  if (tone && (tone.gain !== 1 || tone.wb.some(v => v !== 1))) {
    const d = pg.getImageData(0, 0, w, h); applyTone(d.data, tone); pg.putImageData(d, 0, 0);
  }
  if (useMask && workMask) { pg.globalCompositeOperation = 'destination-in'; draw(pg, workMask); }
  ctx.drawImage(p, 0, 0);
  return c;
}
