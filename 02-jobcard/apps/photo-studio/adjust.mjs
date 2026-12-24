// Kalpa Photo Studio: the only changes the app ever makes to a photo, as pure functions on RGBA pixels.
// Allowed: crop (core.mjs), rotate to level, exposure, white balance, background. Never: smoothing, reshaping,
// slimming, eye or skin edits (anti-morphing: passport photos must show the real face; Venkatesh et al. 2020).
// No DOM, no network: runs in the browser and in `node --test`.

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
export const luma = (r, g, b) => 0.299 * r + 0.587 * g + 0.114 * b; // BT.601

// ---------- straighten (rotation only; a level horizon is not a change to the face) ----------
export const MAX_LEVEL_DEG = 15;

// Degrees to rotate the photo so the line between the eye centres is level. Positive = rotate clockwise.
export function levelAngle(eyeA, eyeB) {
  const [l, r] = eyeA.x <= eyeB.x ? [eyeA, eyeB] : [eyeB, eyeA];
  const deg = (Math.atan2(r.y - l.y, r.x - l.x) * 180) / Math.PI;
  return clamp(-deg, -MAX_LEVEL_DEG, MAX_LEVEL_DEG);
}

// Size of the canvas that holds a w x h picture rotated by deg without cutting corners.
export function rotatedSize(w, h, deg) {
  const a = (Math.abs(deg) * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a);
  return { w: Math.ceil(w * c + h * s), h: Math.ceil(w * s + h * c) };
}

// Where point p of the original picture lands after rotating by deg about the centre into rotatedSize(w, h, deg).
// Same maths as the canvas transform: translate(outW/2, outH/2) · rotate(deg) · translate(-w/2, -h/2).
export function rotPoint(p, w, h, deg) {
  const out = rotatedSize(w, h, deg), a = (deg * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a);
  const x = p.x - w / 2, y = p.y - h / 2;
  return { x: x * c - y * s + out.w / 2, y: x * s + y * c + out.h / 2 };
}

// ---------- light and colour (whole-photo gains only, the same for every pixel) ----------
export const GAIN = { min: 0.8, max: 1.35 };
export const WB = { min: 0.88, max: 1.12 };

// Brightness and colour stats of a region: mean luma, spread, share of crushed and blown pixels, mean RGB.
// rect is in pixels; mask (optional, 0..1 per pixel) picks which pixels count (keep = m => m < 0.2 for background).
export function regionStats(data, w, h, rect = { x: 0, y: 0, w, h }, { mask = null, keep = null } = {}) {
  const x0 = clamp(Math.floor(rect.x), 0, w), y0 = clamp(Math.floor(rect.y), 0, h);
  const x1 = clamp(Math.ceil(rect.x + rect.w), 0, w), y1 = clamp(Math.ceil(rect.y + rect.h), 0, h);
  let n = 0, sum = 0, sum2 = 0, low = 0, high = 0, R = 0, G = 0, B = 0;
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
    const p = y * w + x;
    if (mask && keep && !keep(mask[p])) continue;
    const i = p * 4, r = data[i], g = data[i + 1], b = data[i + 2], v = luma(r, g, b);
    n++; sum += v; sum2 += v * v; R += r; G += g; B += b;
    if (v < 16) low++; else if (v > 245) high++;
  }
  if (!n) return null;
  const mean = sum / n;
  return { n, mean, std: Math.sqrt(Math.max(0, sum2 / n - mean * mean)), clipLow: low / n, clipHigh: high / n, rgb: [R / n, G / n, B / n] };
}

// Luma value that `share` of the pixels are at or below (0..1). Histogram, so it is fast on a phone.
export function percentile(data, w, h, share) {
  const hist = new Uint32Array(256);
  for (let i = 0; i < w * h * 4; i += 4) hist[Math.round(luma(data[i], data[i + 1], data[i + 2]))]++;
  const target = share * w * h;
  let acc = 0;
  for (let v = 0; v < 256; v++) { acc += hist[v]; if (acc >= target) return v; }
  return 255;
}

// Auto light and colour from the BRIGHT end of the photo and the background, never from the face:
// a dark-skinned face is not "under-exposed" and must not be lightened (fairness plan, research note).
// bgRgb: mean colour of the background (should be neutral and light); null = whole-photo grey world.
export function autoTone({ p99, bgRgb = null, allRgb }) {
  const gain = clamp(p99 > 0 ? 240 / p99 : 1, GAIN.min, GAIN.max);
  const ref = bgRgb || allRgb;
  let wb = [1, 1, 1];
  if (ref && ref.every(v => v > 8)) {
    const avg = (ref[0] + ref[1] + ref[2]) / 3;
    wb = ref.map(v => clamp(avg / v, WB.min, WB.max));
    const k = luma(...ref) / luma(...ref.map((v, i) => v * wb[i])); // keep brightness; colour only
    wb = wb.map(v => clamp(v * k, WB.min, WB.max));
  }
  return { gain: round3(gain), wb: wb.map(round3) };
}
const round3 = v => Math.round(v * 1000) / 1000;

// Apply one gain and one white-balance triple to every pixel (in place). Identity when gain 1 and wb [1,1,1].
export function applyTone(data, { gain = 1, wb = [1, 1, 1] } = {}) {
  const k = [gain * wb[0], gain * wb[1], gain * wb[2]];
  if (k.every(v => v === 1)) return data;
  for (let i = 0; i < data.length; i += 4) {
    data[i] = clamp(Math.round(data[i] * k[0]), 0, 255);
    data[i + 1] = clamp(Math.round(data[i + 1] * k[1]), 0, 255);
    data[i + 2] = clamp(Math.round(data[i + 2] * k[2]), 0, 255);
  }
  return data;
}

// ---------- background (person mask from the on-device segmenter) ----------
// Confidence (0..1 per pixel) to an RGBA alpha image: below lo = background, above hi = person, smooth in between.
export function maskToAlpha(conf, w, h, { lo = 0.35, hi = 0.65 } = {}) {
  if (conf.length !== w * h) throw new RangeError('mask length must be w*h');
  const out = new Uint8ClampedArray(w * h * 4);
  for (let p = 0; p < w * h; p++) {
    const t = clamp((conf[p] - lo) / (hi - lo), 0, 1);
    out[p * 4 + 3] = Math.round(t * t * (3 - 2 * t) * 255);
  }
  return out;
}

// Nearest-neighbour resize of a w x h mask to W x H (the segmenter may return a mask at its own size).
export function resampleMask(conf, w, h, W, H) {
  if (w === W && h === H) return conf;
  const out = new Float32Array(W * H);
  for (let y = 0; y < H; y++) { const sy = Math.min(h - 1, Math.floor(((y + 0.5) * h) / H)); for (let x = 0; x < W; x++) out[y * W + x] = conf[sy * w + Math.min(w - 1, Math.floor(((x + 0.5) * w) / W))]; }
  return out;
}

// The segmenter's single mask should be high on the person; if it is low at the face centre, flip it.
export function orientMask(conf, w, h, face) {
  const x = clamp(Math.round(face.x), 0, w - 1), y = clamp(Math.round(face.y), 0, h - 1);
  if (conf[y * w + x] >= 0.5) return conf;
  const out = new Float32Array(conf.length);
  for (let i = 0; i < conf.length; i++) out[i] = 1 - conf[i];
  return out;
}

// Top of the hair: first row (from the top, down to yMax) where the mask says "person" across columns x0..x1.
export function crownFromMask(conf, w, h, x0, x1, yMax, thr = 0.5) {
  const a = clamp(Math.floor(x0), 0, w - 1), b = clamp(Math.ceil(x1), 0, w - 1), end = clamp(Math.floor(yMax), 0, h);
  const need = Math.max(1, Math.round((b - a + 1) * 0.08)); // a few stray pixels are not hair
  for (let y = 0; y < end; y++) {
    let n = 0;
    for (let x = a; x <= b; x++) if (conf[y * w + x] > thr) n++;
    if (n >= need) return y;
  }
  return null;
}

// ---------- sharpness ----------
// Variance of the Laplacian of luma inside rect: low = blurry. Only ever a warning (thresholds are not proven on phones).
export function sharpness(data, w, h, rect) {
  const x0 = clamp(Math.floor(rect.x) + 1, 1, w - 1), y0 = clamp(Math.floor(rect.y) + 1, 1, h - 1);
  const x1 = clamp(Math.ceil(rect.x + rect.w) - 1, 1, w - 1), y1 = clamp(Math.ceil(rect.y + rect.h) - 1, 1, h - 1);
  const L = (x, y) => { const i = (y * w + x) * 4; return luma(data[i], data[i + 1], data[i + 2]); };
  let n = 0, s = 0, s2 = 0;
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
    const v = L(x - 1, y) + L(x + 1, y) + L(x, y - 1) + L(x, y + 1) - 4 * L(x, y);
    n++; s += v; s2 += v * v;
  }
  if (!n) return null;
  const m = s / n;
  return s2 / n - m * m;
}
