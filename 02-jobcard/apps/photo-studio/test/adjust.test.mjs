import test from 'node:test';
import assert from 'node:assert/strict';
import {
  luma, levelAngle, rotatedSize, rotPoint, regionStats, percentile, autoTone, applyTone, maskToAlpha, orientMask, resampleMask, crownFromMask, sharpness, GAIN, WB, MAX_LEVEL_DEG,
} from '../adjust.mjs';

const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) <= eps, `${a} != ${b}`);
const img = (w, h, f) => { const d = new Uint8ClampedArray(w * h * 4); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const [r, g, b] = f(x, y); const i = (y * w + x) * 4; d[i] = r; d[i + 1] = g; d[i + 2] = b; d[i + 3] = 255; } return d; };

test('levelAngle: level eyes = 0; right eye lower by 5 degrees = rotate back 5; capped at 15', () => {
  close(levelAngle({ x: 100, y: 200 }, { x: 300, y: 200 }), 0);
  const t = Math.tan((5 * Math.PI) / 180) * 200;
  close(levelAngle({ x: 100, y: 200 }, { x: 300, y: 200 + t }), -5, 1e-9);
  close(levelAngle({ x: 300, y: 200 + t }, { x: 100, y: 200 }), -5, 1e-9); // order does not matter
  assert.equal(levelAngle({ x: 0, y: 0 }, { x: 10, y: 10 }), -MAX_LEVEL_DEG);
});

test('rotPoint + levelAngle: after the suggested rotation both eyes sit on one row', () => {
  const w = 1200, h = 1600, a = { x: 500, y: 700 }, b = { x: 760, y: 742 };
  const deg = levelAngle(a, b), A = rotPoint(a, w, h, deg), B = rotPoint(b, w, h, deg);
  close(A.y, B.y, 1e-6);
  close(Math.hypot(B.x - A.x, B.y - A.y), Math.hypot(b.x - a.x, b.y - a.y), 1e-6); // rotation keeps distances: no reshaping
});

test('rotatedSize: 0 degrees keeps the size; 90 degrees swaps it; any angle holds all four corners', () => {
  assert.deepEqual(rotatedSize(400, 300, 0), { w: 400, h: 300 });
  const r = rotatedSize(400, 300, 90); assert.ok(Math.abs(r.w - 300) <= 1 && Math.abs(r.h - 400) <= 1);
  const deg = 7, s = rotatedSize(400, 300, deg);
  for (const p of [{ x: 0, y: 0 }, { x: 400, y: 0 }, { x: 0, y: 300 }, { x: 400, y: 300 }]) {
    const q = rotPoint(p, 400, 300, deg);
    assert.ok(q.x >= -1e-9 && q.y >= -1e-9 && q.x <= s.w + 1e-9 && q.y <= s.h + 1e-9, JSON.stringify(q));
  }
});

test('regionStats: mean, spread and clipping; mask picks only background pixels', () => {
  const w = 10, h = 10, d = img(w, h, x => (x < 5 ? [0, 0, 0] : [255, 255, 255]));
  const s = regionStats(d, w, h);
  close(s.mean, 127.5, 1e-6); close(s.clipLow, 0.5); close(s.clipHigh, 0.5);
  const mask = new Float32Array(w * h).map((_, p) => (p % w < 5 ? 1 : 0)); // person on the left half
  const bg = regionStats(d, w, h, undefined, { mask, keep: v => v < 0.2 });
  assert.equal(bg.n, 50); close(bg.mean, 255, 1e-6); close(bg.std, 0, 1e-6);
  assert.equal(regionStats(d, w, h, { x: 20, y: 20, w: 5, h: 5 }), null, 'outside the picture');
});

test('autoTone: gain from the bright end, white balance from the background; both capped; colour fix keeps brightness', () => {
  assert.deepEqual(autoTone({ p99: 240, bgRgb: [230, 230, 230] }), { gain: 1, wb: [1, 1, 1] });
  assert.equal(autoTone({ p99: 120, allRgb: [100, 100, 100] }).gain, GAIN.max);
  assert.equal(autoTone({ p99: 255, allRgb: [100, 100, 100] }).gain, Math.round((240 / 255) * 1000) / 1000);
  const warm = autoTone({ p99: 240, bgRgb: [240, 220, 190] });
  assert.ok(warm.wb[2] > 1 && warm.wb[0] < 1, 'a yellow wall gets bluer');
  assert.ok(warm.wb.every(v => v >= WB.min && v <= WB.max));
  const fixed = [240, 220, 190].map((v, i) => v * warm.wb[i]);
  close(luma(...fixed), luma(240, 220, 190), 3);
});

test('applyTone: identity is a no-op; gains clamp to 0..255; alpha untouched', () => {
  const d = new Uint8ClampedArray([100, 150, 200, 77, 250, 10, 0, 255]);
  assert.deepEqual([...applyTone(d.slice(), {})], [...d]);
  const out = applyTone(d.slice(), { gain: 1.2, wb: [1, 1, 1.1] });
  assert.deepEqual([...out], [120, 180, 255, 77, 255, 12, 0, 255]);
});

test('percentile: 99th percentile of a mostly dark picture with a white strip', () => {
  const w = 100, h = 100, d = img(w, h, (x, y) => (y < 2 ? [250, 250, 250] : [60, 60, 60]));
  assert.equal(percentile(d, w, h, 0.5), 60);
  assert.equal(percentile(d, w, h, 0.99), 250);
});

test('maskToAlpha: smooth edge between lo and hi; orientMask flips a mask that is low on the face', () => {
  const a = maskToAlpha(new Float32Array([0, 0.35, 0.5, 0.65, 1]), 5, 1);
  assert.deepEqual([a[3], a[7], a[11], a[15], a[19]], [0, 0, 128, 255, 255]);
  assert.throws(() => maskToAlpha(new Float32Array(3), 2, 2), RangeError);
  const inverted = new Float32Array([1, 1, 1, 0, 0, 1, 1, 1, 1]);
  const o = orientMask(inverted, 3, 3, { x: 1, y: 1 });
  assert.equal(o[4], 1); assert.equal(o[0], 0);
  const right = new Float32Array([0, 1, 0]); assert.equal(orientMask(right, 3, 1, { x: 1, y: 0 }), right);
});

test('crownFromMask: first row with hair across the face columns; stray pixels ignored; none = null', () => {
  const w = 20, h = 20, c = new Float32Array(w * h);
  c[2 * w + 3] = 1; // stray pixel outside the face columns
  for (let y = 6; y < h; y++) for (let x = 6; x < 14; x++) c[y * w + x] = 0.9;
  assert.equal(crownFromMask(c, w, h, 5, 15, 12), 6);
  assert.equal(crownFromMask(new Float32Array(w * h), w, h, 5, 15, 12), null);
});

test('sharpness: a checkerboard is much sharper than a flat patch', () => {
  const w = 32, h = 32;
  const flat = sharpness(img(w, h, () => [128, 128, 128]), w, h, { x: 0, y: 0, w, h });
  const sharp = sharpness(img(w, h, (x, y) => ((x + y) % 2 ? [255, 255, 255] : [0, 0, 0])), w, h, { x: 0, y: 0, w, h });
  close(flat, 0); assert.ok(sharp > 1000);
});

test('resampleMask: same size is returned as is; 2x2 to 4x4 repeats each value in a 2x2 block', () => {
  const m = new Float32Array([0, 1, 0.5, 0.25]);
  assert.equal(resampleMask(m, 2, 2, 2, 2), m);
  assert.deepEqual([...resampleMask(m, 2, 2, 4, 4)], [0, 0, 1, 1, 0, 0, 1, 1, 0.5, 0.5, 0.25, 0.25, 0.5, 0.5, 0.25, 0.25]);
});
