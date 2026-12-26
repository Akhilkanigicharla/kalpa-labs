// Designer at 390 px (24 Dec 2026): every dot shape x corner style, with and without a logo (a busy photo, the worst case),
// in brand colours with a caption. Each time: the page's own scan check must say it scans, and both the picture on screen
// and the downloaded PNG must read in every camera view (jsQR), the PNG with ZXing as well. Bad colours are refused. Telugu labels. No CSP or console errors.
const test = require("node:test");
const assert = require("node:assert");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".png": "image/png", ".woff": "font/woff", ".webmanifest": "application/manifest+json" };
const CSP = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; form-action 'none'; object-src 'none'";
function serve() {
  return new Promise((res) => {
    const s = http.createServer((q, r) => {
      const p = path.join(ROOT, decodeURIComponent(q.url.split("?")[0]).replace(/^\/$/, "/index.html"));
      if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
      r.writeHead(200, { "content-type": TYPES[path.extname(p)] || "application/octet-stream", "content-security-policy": CSP }); fs.createReadStream(p).pipe(r);
    }).listen(0, () => res(s));
  });
}
// Two decoders, the way a phone camera sees a printed code: the page's own views (KalpaDesign.VIEWS: big, small print,
// blur, a 7 degree tilt, faded ink) are read in the page with jsQR, and the same views of the downloaded PNG are
// read again here with ZXing (@zxing/library, the decoder family behind most Android scanners). Every view must read.
const { QRCodeReader, RGBLuminanceSource, BinaryBitmap, HybridBinarizer, DecodeHintType } = require("@zxing/library");
const views = (page, src) => page.evaluate(async (s) => {
  const mods = window.KalpaDesign.mods;
  // drawn at least 1,000 px wide first (an SVG is vector, so it stays sharp), then each view is made from that
  const i = new Image(); i.src = s; await i.decode(); const k = Math.max(1, 1000 / i.naturalWidth), c = document.createElement("canvas");
  c.width = Math.round(i.naturalWidth * k); c.height = Math.round(i.naturalHeight * k);
  c.getContext("2d").drawImage(i, 0, 0, c.width, c.height); const R = window.jsQR.default || window.jsQR;
  return window.KalpaDesign.VIEWS.map((v) => {
    const im = window.KalpaDesign.view(c, v, mods), got = R(im.data, im.width, im.height), lum = new Uint8Array(im.width * im.height);
    for (let p = 0; p < lum.length; p++) lum[p] = (im.data[p * 4] * 77 + im.data[p * 4 + 1] * 150 + im.data[p * 4 + 2] * 29) >> 8;
    let bin = ""; for (let k = 0; k < lum.length; k += 8192) bin += String.fromCharCode.apply(null, lum.subarray(k, k + 8192));
    return { name: JSON.stringify(v), jsqr: got ? got.data : null, w: im.width, h: im.height, lum: btoa(bin) };
  });
}, src);
function zxing(v) {
  const lum = new Uint8ClampedArray(Buffer.from(v.lum, "base64"));
  const hints = new Map([[DecodeHintType.TRY_HARDER, true]]);
  try { return new QRCodeReader().decode(new BinaryBitmap(new HybridBinarizer(new RGBLuminanceSource(lum, v.w, v.h))), hints).getText(); } catch (e) { return null; }
}
// Third reader: OpenCV (test/opencv_read.py), both its readers (classic and ArUco). OpenCV misses some plain black-and-white
// codes too (blurred, or at some sizes), so the rule is: OpenCV must read a design wherever it reads the plain code of the
// same size (with either of its readers; each one alone wobbles on resampled pictures).
// The count of views each OpenCV reader takes is also kept, so a design can't pass by OpenCV reading nothing.
const os = require("node:os");
const { execFileSync } = require("node:child_process");
const PY = process.env.QR_PYTHON || "python3";
function opencv(vs) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "kq-cv-")), files = vs.map((v, i) => {
    const f = path.join(dir, `v${i}.pgm`); fs.writeFileSync(f, Buffer.concat([Buffer.from(`P5 ${v.w} ${v.h} 255\n`), Buffer.from(v.lum, "base64")])); return f; });
  return JSON.parse(execFileSync(PY, [path.join(__dirname, "opencv_read.py"), WANT, ...files], { encoding: "utf8" }));
}
const plainSrc = (page) => page.evaluate(() => {
  const logo = !document.querySelector("#dLogoOff").classList.contains("hidden");
  return window.KalpaStyle.canvas(window.KalpaRender.matrix(document.querySelector("#payload").textContent, logo ? "H" : "M"), {}, 24, null).toDataURL("image/png");
});
const CV = { design: 0, plain: 0, views: 0 };
const readAll = async (page, src, both) => {
  const vs = await views(page, src);
  for (const v of vs) {
    if (v.jsqr !== WANT) return `jsQR missed ${v.name}`;
    if (both && zxing(v) !== WANT) return `ZXing missed ${v.name}`;
  }
  if (both) {
    const got = opencv(vs), base = opencv(await views(page, await plainSrc(page)));
    CV.design += got.filter((g) => g[0] || g[1]).length; CV.plain += base.filter((g) => g[0] || g[1]).length; CV.views += vs.length;
    for (const [i, v] of vs.entries()) {
      if ((base[i][0] || base[i][1]) && !(got[i][0] || got[i][1])) return `OpenCV missed ${v.name}, though it reads the plain code there`;
    }
  }
  return WANT;
};
const WANT = "https://kalpalabs.dpdns.org/menu?table=12";

test("designer: every style scans, on screen and in the PNG; bad colours refused", async () => {
  const srv = await serve(), base = `http://127.0.0.1:${srv.address().port}/`, browser = await chromium.launch();
  try {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, acceptDownloads: true, hasTouch: true, isMobile: true });
    const page = await ctx.newPage(), problems = []; page.setDefaultTimeout(15000);
    page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
    page.on("pageerror", (e) => problems.push(String(e)));
    await page.goto(base);
    await page.tap("[data-kind=url]"); await page.fill("[name=url]", WANT); await page.tap("button[type=submit]");
    await page.waitForSelector("#out:not(.hidden)");
    await page.tap("#design > summary");
    const settle = async () => { await page.waitForFunction(() => /good|warn/.test(document.querySelector("#dOk").className) && !/…/.test(document.querySelector("#dOk").textContent)); await page.waitForTimeout(150); };
    await page.tap('[data-swatch="#7A1F3D"]'); await page.fill("#dCap", "Scan for our menu");
    let n = 0;
    for (const logo of [null, path.join(ROOT, "og.png"), path.join(ROOT, "icon.svg")]) {
      if (logo) await page.setInputFiles("#dLogo", logo); else if (await page.isVisible("#dLogoOff")) await page.tap("#dLogoOff");
      for (const dots of ["square", "rounded", "dots"]) for (const eyes of ["square", "rounded"]) {
        await page.tap(`[data-dots=${dots}]`); await page.tap(`[data-eyes=${eyes}]`); await settle();
        const tag = `${dots}/${eyes}/${logo ? path.basename(logo) : "no logo"}`;
        if (tag === "rounded/rounded/icon.svg") { await page.waitForTimeout(300); await page.locator("#out").screenshot({ path: path.join(ROOT, "design", "shot-designed-code.png") }); }
        assert.match(await page.getAttribute("#dOk", "class"), /good/, `${tag}: the page's own check says it scans (missed ${await page.evaluate(() => JSON.stringify(window.KalpaDesign.miss))})`);
        const scr = await page.getAttribute("#qr", "src"); if (process.env.DUMP) fs.writeFileSync("/tmp/scr.txt", scr);
        assert.strictEqual(await readAll(page, scr), WANT, `${tag}: picture on screen`);
        await page.waitForFunction(() => document.querySelector("#png").href.startsWith("blob:"));
        const [dl] = await Promise.all([page.waitForEvent("download"), page.tap("#png")]);
        assert.strictEqual(await readAll(page, "data:image/png;base64," + fs.readFileSync(await dl.path()).toString("base64"), true), WANT, `${tag}: downloaded PNG`);
        const [sv] = await Promise.all([page.waitForEvent("download"), page.tap("#svg")]);
        const svg = fs.readFileSync(await sv.path(), "utf8");
        assert.ok(svg.startsWith("<svg") && svg.includes("Scan for our menu"), `${tag}: SVG has the caption`);
        if (logo) assert.ok(/<image href="data:image\/png;base64,/.test(svg) && svg.length < 400000, `${tag}: logo inside the SVG, redrawn small`);
        n++;
      }

    }
    assert.strictEqual(n, 18);
    console.log(`OpenCV read ${CV.design} of ${CV.views} design views (the plain code: ${CV.plain})`);
    assert.ok(CV.design >= CV.views * 0.8, `OpenCV reads at least 80% of the design views (${CV.design}/${CV.views})`);

    // Colours that phones can't read are refused with a reason, never drawn.
    await page.fill("#dBg", "#111111"); await page.fill("#dFg", "#ffffff"); await page.waitForTimeout(300);
    assert.match(await page.textContent("#dMsg"), /darker than the background/);
    await page.fill("#dBg", "#ffffff"); await page.fill("#dFg", "#999999"); await page.waitForTimeout(300);
    assert.match(await page.textContent("#dMsg"), /too close/);
    await page.tap("#dReset"); await settle();
    assert.strictEqual(await page.textContent("#dMsg"), "");

    await page.tap("[data-lang=te]");
    assert.match(await page.textContent("#design > summary"), /డిజైన్/);
    await page.tap("[data-lang=en]");

    await page.waitForTimeout(400);
    const small = await page.evaluate(() => Array.from(document.querySelectorAll("#design a, #design button, #design input")).filter((e) => {
      const r = e.getBoundingClientRect(); if (!r.width || e.classList.contains("vh")) return false; return e.offsetHeight < 44 || r.left < 0 || r.right > 390; }).map((e) => e.outerHTML.slice(0, 70)));
    assert.deepStrictEqual(small, [], "small or off-screen controls in the designer");
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= 390), "page wider than 390 px");
    // From the Pro dashboard's "Add colours…" link: the free maker opens with that short link made and the designer open.
    await page.goto(`${base}?design=${encodeURIComponent("https://kalpa-qr.workers.dev/menu12x")}`);
    await page.waitForSelector("#out:not(.hidden)");
    assert.strictEqual(await page.textContent("#payload"), "https://kalpa-qr.workers.dev/menu12x");
    assert.ok(await page.evaluate(() => document.querySelector("#design").open), "designer opens by itself");
    await page.goto(`${base}?design=${encodeURIComponent("javascript:alert(1)")}`);
    assert.ok(await page.isHidden("#out"), "a link that isn't https is ignored");
    assert.deepStrictEqual(problems, [], "console or CSP errors");
    await ctx.close();
  } finally { await browser.close(); srv.close(); }
});
