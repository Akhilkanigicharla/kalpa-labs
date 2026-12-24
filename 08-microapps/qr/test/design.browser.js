// Designer at 390 px (24 Dec 2026): every dot shape x corner style, with and without a logo (a busy photo, the worst case),
// in brand colours with a caption. Each time: the page's own scan check must say it scans, and jsQR here must read both
// the picture on screen and the downloaded PNG. Bad colours are refused. Telugu labels. No CSP or console errors.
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
// Decoded inside the page with the same jsQR build the page ships (vendor/jsqr.min.js), near and far: 320, 500 and 760 px wide.
// Every size must read, not just one lucky one.
const readAll = (page, src) => page.evaluate(async (s) => {
  const i = new Image(); i.src = s; await i.decode(); const R = window.jsQR.default || window.jsQR;
  for (const w of [320, 500, 760]) {
    const h = Math.round(w * i.height / i.width), c = document.createElement("canvas"); c.width = w; c.height = h;
    const x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, w, h); x.drawImage(i, 0, 0, w, h);
    const got = R(x.getImageData(0, 0, w, h).data, w, h); if (!got) return `nothing at ${w}px`; if (got.data !== WANT_IN_PAGE) return `${got.data} at ${w}px`;
  }
  return WANT_IN_PAGE;
}, src);
const WANT = "https://kalpalabs.dpdns.org/menu?table=12";

test("designer: every style scans, on screen and in the PNG; bad colours refused", async () => {
  const srv = await serve(), base = `http://127.0.0.1:${srv.address().port}/`, browser = await chromium.launch();
  try {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, acceptDownloads: true, hasTouch: true, isMobile: true });
    const page = await ctx.newPage(), problems = []; page.setDefaultTimeout(15000);
    page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
    page.on("pageerror", (e) => problems.push(String(e)));
    await page.goto(base); await page.evaluate((w) => { window.WANT_IN_PAGE = w; }, WANT);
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
        assert.match(await page.getAttribute("#dOk", "class"), /good/, `${tag}: the page's own check says it scans`);
        const scr = await page.getAttribute("#qr", "src"); if (process.env.DUMP) fs.writeFileSync("/tmp/scr.txt", scr);
        assert.strictEqual(await readAll(page, scr), WANT, `${tag}: picture on screen`);
        await page.waitForFunction(() => document.querySelector("#png").href.startsWith("blob:"));
        const [dl] = await Promise.all([page.waitForEvent("download"), page.tap("#png")]);
        assert.strictEqual(await readAll(page, "data:image/png;base64," + fs.readFileSync(await dl.path()).toString("base64")), WANT, `${tag}: downloaded PNG`);
        const [sv] = await Promise.all([page.waitForEvent("download"), page.tap("#svg")]);
        const svg = fs.readFileSync(await sv.path(), "utf8");
        assert.ok(svg.startsWith("<svg") && svg.includes("Scan for our menu"), `${tag}: SVG has the caption`);
        if (logo) assert.ok(/<image href="data:image\/png;base64,/.test(svg) && svg.length < 400000, `${tag}: logo inside the SVG, redrawn small`);
        n++;
      }
      if (logo && logo.endsWith("og.png")) { await page.locator("#out").screenshot({ path: path.join(ROOT, "design", "shot-designed-code.png") }); }
    }
    assert.strictEqual(n, 18);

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
      const r = e.getBoundingClientRect(); if (!r.width) return false; return e.offsetHeight < 44 || r.left < 0 || r.right > 390; }).map((e) => e.outerHTML.slice(0, 70)));
    assert.deepStrictEqual(small, [], "small or off-screen controls in the designer");
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= 390), "page wider than 390 px");
    assert.deepStrictEqual(problems, [], "console or CSP errors");
    await ctx.close();
  } finally { await browser.close(); srv.close(); }
});
