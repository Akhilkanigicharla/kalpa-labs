// Designed codes (src/style.js): every style must still scan. Each design is painted from the same geometry the SVG
// and PNG use, at 6 px per module, the logo area is filled with random noise (the worst logo), and jsQR reads it back.
const test = require("node:test");
const assert = require("node:assert");
const R = require("../src/render.js");
const S = require("../src/style.js");
const jsQR = require("jsqr");

// point inside a box whose corners each have their own radius [tl, tr, br, bl]
function inBox(px, py, x, y, w, h, rc) {
  if (px < x || py < y || px > x + w || py > y + h) return false;
  const right = px > x + w / 2, low = py > y + h / 2, r = rc[low ? (right ? 2 : 3) : (right ? 1 : 0)];
  if (!r) return true;
  const cx = right ? x + w - r : x + r, cy = low ? y + h - r : y + r;
  if ((right ? px < cx : px > cx) || (low ? py < cy : py > cy)) return true;
  return (px - cx) ** 2 + (py - cy) ** 2 <= r * r + 1e-9;
}
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.substr(i, 2), 16));
function paint(rows, opts, s = 6) {
  const o = S.check(opts), g = S.shapes(rows, o), w = g.size * s, px = new Uint8ClampedArray(w * w * 4);
  const bg = rgb(o.bg), seed = { v: 7 };
  const rnd = () => (seed.v = (seed.v * 1103515245 + 12345) % 2147483648) / 2147483648;
  for (let i = 0; i < w * w; i++) { px[i * 4] = bg[0]; px[i * 4 + 1] = bg[1]; px[i * 4 + 2] = bg[2]; px[i * 4 + 3] = 255; }
  const put = (X, Y, c) => { const i = (Y * w + X) * 4; px[i] = c[0]; px[i + 1] = c[1]; px[i + 2] = c[2]; };
  for (let Y = 0; Y < w; Y++) for (let X = 0; X < w; X++) {
    const mx = (X + 0.5) / s, my = (Y + 0.5) / s;
    for (const it of g.items) {
      let on = false;
      if (it.t === "c") on = (mx - it.x) ** 2 + (my - it.y) ** 2 <= it.r * it.r;
      else if (it.t === "ring") { const o = it.r, i = it.r / 2; on = inBox(mx, my, it.x, it.y, 7, 7, [o, o, o, o]) && !inBox(mx, my, it.x + 1, it.y + 1, 5, 5, [i, i, i, i]); }
      else on = inBox(mx, my, it.x, it.y, it.w, it.h, it.rc);
      if (on) { put(X, Y, rgb(it.fill)); break; }
    }
    if (g.logo && mx >= g.logo.x && mx < g.logo.x + g.logo.s && my >= g.logo.y && my < g.logo.y + g.logo.s) { const v = rnd() < 0.5 ? 0 : 255; put(X, Y, [v, v, v]); }
  }
  const got = jsQR(px, w, w);
  return got && got.data;
}
const LOGO = "data:image/png;base64,iVBORw0KGgo=";
const TEXTS = ["https://kalpalabs.dpdns.org/menu?table=12", "upi://pay?pa=ravi%40ybl&pn=Ravi%20Kirana&cu=INR", "నమస్కారం, మా దుకాణానికి స్వాగతం"];

test("every dot and corner style scans, with and without a logo, in brand colours", () => {
  for (const text of TEXTS) for (const dots of S.DOTS) for (const eyes of S.EYES) for (const logo of ["", LOGO]) {
    const rows = R.matrix(text, logo ? "H" : "M");
    const opts = { fg: "#4A1D3F", bg: "#FFFFFF", eye: "#111111", dots, eyes, logo, caption: "Scan me" };
    assert.strictEqual(paint(rows, opts), text, `${dots}/${eyes}/${logo ? "logo" : "plain"}: ${text}`);
  }
});

test("a logo clears under 5% of the modules, centred, and never touches the corner eyes", () => {
  for (const text of TEXTS) {
    const n = R.matrix(text, "H").length, b = S.logoBox(n);
    assert.ok((b.s * b.s) / (n * n) < 0.05, `logo too big for ${n}`);
    assert.ok(b.a > 7 && b.a + b.s < n - 7, "logo overlaps an eye");
    assert.strictEqual(b.s % 2, 1);
  }
});

test("designs that would not scan are refused with a reason, never drawn", () => {
  assert.strictEqual(S.check({ fg: "#FFFFFF", bg: "#111111" }).error, "inverted");
  assert.strictEqual(S.check({ fg: "#A0A0A0", bg: "#FFFFFF" }).error, "lowContrast");
  assert.strictEqual(S.check({ fg: "#111111", bg: "#FFFFFF", eye: "#C0C0C0" }).error, "lowContrast");
  assert.throws(() => S.svg(R.matrix("x", "M"), { fg: "#EEEEEE" }), /inverted|lowContrast/);
  assert.ok(S.contrast("#111111", "#FFFFFF") > 18);
});

test("the SVG holds only what was asked: escaped caption, safe logo types, cleaned colours", () => {
  const rows = R.matrix("https://a.in/", "H");
  const svg = S.svg(rows, { fg: "#123456", caption: '<script>alert(1)</script> Scan   me', logo: "javascript:alert(1)" }, "QR");
  assert.doesNotMatch(svg, /<script/); assert.match(svg, /&#60;script&#62;/);
  assert.doesNotMatch(svg, /<image/, "a non-image logo is dropped");
  assert.strictEqual(S.check({ caption: "x".repeat(80) }).caption.length, 40);
  assert.strictEqual(S.check({ fg: "red" }).fg, "#111111", "only #RRGGBB colours are used");
  assert.match(S.svg(rows, { logo: LOGO }), /<image href="data:image\/png;base64,/);
});

test("alignment squares sit where ISO/IEC 18004 puts them, and stay solid in the dot style", () => {
  const rows = (v) => Array.from({ length: 17 + 4 * v }, () => []);
  const centres = (v) => [...new Set(S.aligns(17 + 4 * v).map((p) => p[0]))];
  assert.deepStrictEqual(centres(1), []);
  assert.deepStrictEqual(centres(7), [6, 22, 38]);
  assert.deepStrictEqual(centres(14), [6, 26, 46, 66]);
  assert.deepStrictEqual(centres(32), [6, 34, 60, 86, 112, 138]);
  assert.deepStrictEqual(centres(40), [6, 30, 58, 86, 114, 142, 170]);
  assert.strictEqual(rows(1).length, 21);
  const m = R.matrix("https://kalpalabs.dpdns.org/menu?table=12", "M"), g = S.shapes(m, S.check({ dots: "dots" }));
  const [ar, ac] = S.aligns(m.length)[0];
  assert.ok(g.items.some((it) => it.t === "r" && it.x === ac + S.QUIET && it.y === ar + S.QUIET), "the alignment centre is a solid square");
});

test("the dot style reads at every size from small print to a poster", () => {
  for (const text of TEXTS) for (const s of [4, 8, 12, 18]) {
    const rows = R.matrix(text, "M");
    assert.strictEqual(paint(rows, { dots: "dots", eyes: "rounded" }, s), text, `${s}px per module: ${text}`);
  }
});
