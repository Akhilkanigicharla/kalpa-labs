// Real-customer test at 390 px, light + dark: tap every type, make a code, decode the shown image AND the
// downloaded PNG with jsQR, check errors show for bad input, Wi-Fi password never shown, no CSP errors.
const test = require("node:test");
const assert = require("node:assert");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const jsQR = require("jsqr");

const ROOT = path.resolve(__dirname, "..");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff": "font/woff", ".webmanifest": "application/manifest+json" };

function serve() {
  return new Promise((res) => {
    const s = http.createServer((q, r) => {
      const p = path.join(ROOT, decodeURIComponent(q.url.split("?")[0]).replace(/^\/$/, "/index.html"));
      if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
      r.writeHead(200, { "content-type": TYPES[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r);
    }).listen(0, () => res(s));
  });
}

// Decode the <img id=qr> the customer sees, by painting it onto a canvas inside the page.
const READ_IMG = async () => { const i = document.querySelector('#qr'); await i.decode();
  const c = document.createElement('canvas'); c.width = c.height = 400; const x = c.getContext('2d');
  x.imageSmoothingEnabled = false; x.drawImage(i, 0, 0, 400, 400);
  return Array.from(x.getImageData(0, 0, 400, 400).data); };
const decode = (arr, w) => { if (arr.length !== w * w * 4) throw new Error("len " + arr.length + " w " + w); const d = jsQR(new Uint8ClampedArray(arr), w, w); return d && d.data; };

test("390 px phone, light + dark: every type makes a code that scans", async () => {
  const srv = await serve(), base = `http://127.0.0.1:${srv.address().port}/`;
  const browser = await chromium.launch();
  try {
    for (const scheme of ["light", "dark"]) {
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme, acceptDownloads: true, hasTouch: true, isMobile: true });
      const page = await ctx.newPage(), problems = [];
      page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
      page.on("pageerror", (e) => problems.push(String(e)));
      await page.goto(base);

      // No sideways scroll on a phone.
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= 390), `${scheme}: page wider than 390 px`);

      const cases = [
        ["url", async () => page.fill("[name=url]", "kalpalabs.in/menu"), "https://kalpalabs.in/menu"],
        ["upi", async () => { await page.fill("[name=vpa]", "ravi.kirana@okaxis"); await page.fill("[name=name]", "Ravi Kirana"); await page.fill("[name=amount]", "120"); },
          "upi://pay?pa=ravi.kirana%40okaxis&pn=Ravi%20Kirana&am=120.00&cu=INR"],
        ["wifi", async () => { await page.fill("[name=ssid]", "Cafe Guest"); await page.fill("[name=pass]", "chai12345"); }, "WIFI:T:WPA;S:Cafe Guest;P:chai12345;;"],
        ["text", async () => page.fill("[name=text]", "నమస్కారం 🙏 स्वागत"), "నమస్కారం 🙏 स्वागत"],
        ["phone", async () => page.fill("[name=phone]", "98480 22338"), "tel:+919848022338"],
      ];
      for (const [kind, fill, want] of cases) {
        await page.tap(`[data-kind=${kind}]`);
        await fill();
        await page.tap("button[type=submit]");
        await page.waitForSelector("#out:not(.hidden)");
        assert.strictEqual(decode(await page.evaluate(READ_IMG), 400), want, `${scheme} ${kind}: shown image`);
        const shown = await page.textContent("#payload");
        if (kind === "wifi") assert.ok(!shown.includes("chai12345"), "Wi-Fi password shown on screen");
        await page.waitForFunction(() => document.querySelector("#png").href.startsWith("blob:"));
        const [dl] = await Promise.all([page.waitForEvent("download"), page.tap("#png")]);
        const png = fs.readFileSync(await dl.path());
        const px = await page.evaluate(async (b64) => { const i = new Image(); i.src = "data:image/png;base64," + b64; await i.decode();
          const c = document.createElement("canvas"); c.width = i.width; c.height = i.height; const x = c.getContext("2d"); x.drawImage(i, 0, 0);
          return { w: i.width, d: Array.from(x.getImageData(0, 0, i.width, i.height).data) }; }, png.toString("base64"));
        assert.strictEqual(decode(px.d, px.w), want, `${scheme} ${kind}: downloaded PNG`);
        const [sv] = await Promise.all([page.waitForEvent("download"), page.tap("#svg")]);
        assert.ok(fs.readFileSync(await sv.path(), "utf8").startsWith("<svg"), "SVG download");
      }

      // Bad input shows a plain error, no code.
      await page.tap("[data-kind=upi]");
      await page.fill("[name=vpa]", "not-an-id");
      await page.tap("button[type=submit]");
      assert.match(await page.textContent("#err"), /UPI ID/);
      assert.ok(await page.isHidden("#out"));

      // A127 (gstack /review): text that passes the form check but overflows the QR must not leave the
      // previous code on screen (a customer would print the old code). 900 Telugu letters = 2,700 bytes > max.
      await page.tap("[data-kind=url]");
      await page.fill("[name=url]", "kalpalabs.in");
      await page.tap("button[type=submit]");
      await page.waitForSelector("#out:not(.hidden)");
      await page.tap("[data-kind=text]");
      await page.fill("[name=text]", "న".repeat(900));
      await page.tap("button[type=submit]");
      assert.match(await page.textContent("#err"), /QR/);
      assert.ok(await page.isHidden("#out"), "old code still shown after overflow");

      // Telugu and Hindi switch every label.
      await page.tap("[data-lang=te]");
      assert.strictEqual(await page.getAttribute("html", "lang"), "te");
      assert.match(await page.textContent("button[type=submit]"), /QR కోడ్/);
      await page.tap("[data-lang=hi]");
      assert.match(await page.textContent("button[type=submit]"), /QR कोड/);

      // Every visible control is at least 44 px tall and inside the screen.
      // offsetHeight = the laid-out size: tap.js briefly scales a just-tapped button to 97 %, which getBoundingClientRect would see.
      await page.waitForTimeout(400);
      const small = await page.evaluate(() => Array.from(document.querySelectorAll("a,button,input,select,textarea")).filter((e) => {
        const r = e.getBoundingClientRect(); if (!r.width || getComputedStyle(e).visibility === "hidden") return false;
        if (e.type === "checkbox") return e.closest("label").offsetHeight < 44;
        return e.offsetHeight < 44 || r.left < 0 || r.right > 390; }).map((e) => e.outerHTML.slice(0, 60)));
      assert.deepStrictEqual(small, [], `${scheme}: small or off-screen controls`);
      assert.deepStrictEqual(problems, [], `${scheme}: console errors`);
      await ctx.close();
    }
  } finally { await browser.close(); srv.close(); }
});
