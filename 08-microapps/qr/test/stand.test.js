const test = require("node:test");
const assert = require("node:assert");
const S = require("../src/stand.js");
const jsQR = require("jsqr");

// Rasterise one code group from the stand SVG (module grid from its <path d>) and decode it.
function decodeGroups(svg) {
  const out = [];
  for (const m of svg.matchAll(/<rect width="(\d+)" height="\d+" fill="#FFFFFF"\/><path fill="#111111" d="([^"]+)"\/>/g)) {
    const n = Number(m[1]), s = 4, w = n * s, px = new Uint8ClampedArray(w * w * 4).fill(255);
    for (const c of m[2].matchAll(/M(\d+) (\d+)h1v1h-1z/g)) {
      const x0 = Number(c[1]) * s, y0 = Number(c[2]) * s;
      for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) { const i = ((y0 + y) * w + x0 + x) * 4; px[i] = px[i + 1] = px[i + 2] = 0; }
    }
    const got = jsQR(px, w, w);
    out.push(got && got.data);
  }
  return out;
}

const shop = { shop: "Ravi Kirana & Sons", review: "https://g.page/r/CTest123/review", vpa: "ravi.kirana@okaxis", payee: "Ravi Kirana" };

test("stand: A6 card, two codes that scan back to the review link and a plain UPI link", () => {
  const r = S.build(shop);
  assert.ok(r.ok);
  assert.match(r.svg, /width="105mm" height="148mm"/);
  assert.deepStrictEqual(decodeGroups(r.svg), ["https://g.page/r/CTest123/review", "upi://pay?pa=ravi.kirana%40okaxis&pn=Ravi%20Kirana&cu=INR"]);
  assert.ok(S.CODE >= 38, "codes stay big enough to scan from a table");
  assert.match(r.svg, /Ravi Kirana &#38; Sons/, "shop name is escaped");
  assert.match(r.svg, /lang="te"/);
});

test("stand: no amount in the UPI code (any amount, any app); bad inputs are named", () => {
  assert.doesNotMatch(S.build(shop).texts.upi, /am=/);
  assert.equal(S.build({ ...shop, shop: " " }).field, "shop");
  assert.equal(S.build({ ...shop, review: "javascript:alert(1)" }).field, "review");
  assert.equal(S.build({ ...shop, vpa: "not-a-vpa" }).field, "vpa");
});
