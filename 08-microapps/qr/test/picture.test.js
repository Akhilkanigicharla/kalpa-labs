// Picture codes (src/picture.js): a real product photo becomes the code, and two independent readers must read it.
// Photo: test/fixtures/coffee-150x100.rgb, scikit-image's coffee picture, CC0 (Rachel Michetti, courtesy of Pikolo
// Espresso Bar, per scikit-image's own notes). Readers: jsQR (what the page itself uses) and ZXing (the decoder family
// behind most Android scanners), at several print sizes and with camera blur.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const R = require("../src/render.js");
const S = require("../src/style.js");
const P = require("../src/picture.js");
const jsQR = require("jsqr");
const { QRCodeReader, RGBLuminanceSource, BinaryBitmap, HybridBinarizer, DecodeHintType } = require("@zxing/library");

const raw = fs.readFileSync(path.join(__dirname, "fixtures/coffee-150x100.rgb"));
const img = { w: 150, h: 100, data: new Uint8ClampedArray(150 * 100 * 4) };
for (let i = 0; i < 15000; i++) img.data.set([raw[i * 3], raw[i * 3 + 1], raw[i * 3 + 2], 255], i * 4);

// nearest-neighbour scale to px pixels per module, then an optional box blur of radius b (a soft camera)
function view(b, px, blur) {
  const W = Math.round(b.size * px / b.sub), o = new Uint8ClampedArray(W * W * 4);
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    const i = (Math.min(b.size - 1, Math.floor(y * b.sub / px)) * b.size + Math.min(b.size - 1, Math.floor(x * b.sub / px))) * 4;
    o.set([b.data[i], b.data[i + 1], b.data[i + 2], 255], (y * W + x) * 4);
  }
  if (!blur) return { w: W, data: o };
  const q = new Uint8ClampedArray(o.length);
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) for (let ch = 0; ch < 4; ch++) {
    let s = 0, k = 0;
    for (let dy = -blur; dy <= blur; dy++) for (let dx = -blur; dx <= blur; dx++) { const X = x + dx, Y = y + dy; if (X >= 0 && Y >= 0 && X < W && Y < W) { s += o[(Y * W + X) * 4 + ch]; k++; } }
    q[(y * W + x) * 4 + ch] = s / k;
  }
  return { w: W, data: q };
}
const J = (v) => { const r = jsQR(v.data, v.w, v.w); return r && r.data; };
function Z(v) {
  const L = new Uint8ClampedArray(v.w * v.w);
  for (let i = 0; i < L.length; i++) L[i] = (v.data[i * 4] * 299 + v.data[i * 4 + 1] * 587 + v.data[i * 4 + 2] * 114) / 1000;
  try { return new QRCodeReader().decode(new BinaryBitmap(new HybridBinarizer(new RGBLuminanceSource(L, v.w, v.w))), new Map([[DecodeHintType.TRY_HARDER, true]])).getText(); } catch (e) { return null; }
}
function make(text, mode) { const m = P.modeFor(text, mode), rows = R.matrix(text, "H", P.MODES[m].minType); return { rows, m, b: P.build(rows, img, m, { aligns: S.aligns(rows.length) }) }; }

const MENU = "https://kalpalabs.dpdns.org/menu";
const UPI = "upi://pay?pa=ravi%40ybl&pn=Ravi%20Kirana&cu=INR";
const LONG = "https://example.com/shop/coffee?utm=qr&id=12345";

test("clear mode: jsQR and ZXing both read the coffee code at 8, 5, 4 and 3 px per module and through camera blur", () => {
  for (const text of [MENU, UPI, LONG]) {
    const { b } = make(text, "clear");
    for (const [px, blur] of [[8, 0], [5, 0], [4, 0], [3, 0], [6, 1]]) {
      const v = view(b, px, blur);
      assert.strictEqual(J(v), text, `jsQR missed ${text} at ${px}px blur ${blur}`);
      assert.strictEqual(Z(v), text, `ZXing missed ${text} at ${px}px blur ${blur}`);
    }
  }
});

test("picture mode: a short link reads with both readers at 8, 5 and 4 px per module", () => {
  const { b, m } = make(MENU, "picture");
  assert.strictEqual(m, "picture");
  for (const px of [8, 5, 4]) { const v = view(b, px, 0); assert.strictEqual(J(v), MENU, `jsQR ${px}`); assert.strictEqual(Z(v), MENU, `ZXing ${px}`); }
});

test("UPI links are always made in the clear mode, whatever was asked", () => {
  assert.strictEqual(P.modeFor(UPI, "picture"), "clear");
  assert.strictEqual(P.modeFor("UPI://PAY?pa=x%40y", "picture"), "clear");
  assert.strictEqual(P.modeFor(MENU, "picture"), "picture");
});

test("the code's fixed parts (corner squares, timing, alignment) are drawn whole in plain ink and white", () => {
  const { rows, b } = make(MENU, "picture"), n = rows.length, q = P.QUIET * b.sub, fixed = P.fixedMask(n, S.aligns(n));
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
    if (!fixed[r][c]) continue;
    for (let dy = 0; dy < b.sub; dy++) for (let dx = 0; dx < b.sub; dx++) {
      const i = ((q + r * b.sub + dy) * b.size + q + c * b.sub + dx) * 4, l = (b.data[i] * 2126 + b.data[i + 1] * 7152 + b.data[i + 2] * 722) / 2550000;
      if (rows[r][c]) assert.ok(l < 0.1, `fixed dark module ${r},${c} is dark`); else assert.ok(l > 0.85, `fixed light module ${r},${c} is light`);
    }
  }
  // quiet zone stays white
  for (let i = 0; i < q * b.size; i++) assert.strictEqual(b.data[i * 4], 255);
});

// 25 Dec 2026 review: a code that reads but shows nobody's picture is a failure too. Shrink the finished code (quiet
// zone off) and the photo (centre square, as the code crops it) to 16 x 16 grey and compare them (Pearson r).
function grey16(px, size, x0, y0, side) {
  const out = [];
  for (let gy = 0; gy < 16; gy++) for (let gx = 0; gx < 16; gx++) {
    let s = 0, k = 0;
    for (let y = Math.floor(y0 + gy * side / 16); y < Math.floor(y0 + (gy + 1) * side / 16); y++)
      for (let x = Math.floor(x0 + gx * side / 16); x < Math.floor(x0 + (gx + 1) * side / 16); x++) { const i = (y * size + x) * 4; s += px[i] * 0.2126 + px[i + 1] * 0.7152 + px[i + 2] * 0.0722; k++; }
    out.push(s / k);
  }
  return out;
}
function pearson(a, b) {
  const ma = a.reduce((x, y) => x + y) / a.length, mb = b.reduce((x, y) => x + y) / b.length;
  let n = 0, da = 0, db = 0;
  for (let i = 0; i < a.length; i++) { n += (a[i] - ma) * (b[i] - mb); da += (a[i] - ma) ** 2; db += (b[i] - mb) ** 2; }
  return n / Math.sqrt(da * db);
}
function likeness(mode) {
  const { b } = make(MENU, mode), q = P.QUIET * b.sub, inner = b.size - 2 * q;
  const side = Math.min(img.w, img.h), src = [];
  for (let gy = 0; gy < 16; gy++) for (let gx = 0; gx < 16; gx++) {
    let s = 0, k = 0;
    for (let y = Math.floor(gy * side / 16); y < Math.floor((gy + 1) * side / 16); y++)
      for (let x = Math.floor((img.w - side) / 2 + gx * side / 16); x < Math.floor((img.w - side) / 2 + (gx + 1) * side / 16); x++) { const i = (y * img.w + x) * 4; s += img.data[i] * 0.2126 + img.data[i + 1] * 0.7152 + img.data[i + 2] * 0.0722; k++; }
    src.push(s / k);
  }
  return pearson(grey16(b.data, b.size, q, q, inner), src);
}

test("the finished code still looks like its photo when shrunk (picture mode r >= 0.6; clear mode keeps some of it, r >= 0.1)", () => {
  const p = likeness("picture"), c = likeness("clear");
  assert.ok(p >= 0.6, `picture mode looks like the photo only r=${p.toFixed(2)}`);
  assert.ok(c >= 0.1, `clear mode looks like the photo only r=${c.toFixed(2)}`);
  assert.ok(p > c, "More picture must show more of the picture than Clearer");
});
