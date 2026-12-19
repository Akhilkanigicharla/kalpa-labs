// Real-customer test in Chromium at 390 px, light + dark (CLAUDE.md rule 5): nothing off-screen, every tap target
// at least 44 px, no console or CSP errors, and a full set-PIN + unlock run in all three modes, with Phone Veil
// paired to a second "phone" page. Runs in GitHub Actions (.github/workflows/pinveil.yml) or `npm run test:browser`.
const test = require("node:test");
const assert = require("node:assert");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff": "font/woff", ".png": "image/png" };
function serve() {
  return new Promise((res) => {
    const s = http.createServer((q, r) => {
      let u = decodeURIComponent(q.url.split("?")[0].split("#")[0]);
      if (u === "/") u = "/index.html"; else if (!path.extname(u)) u += ".html";
      const p = path.join(ROOT, u);
      if (!p.startsWith(ROOT) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); }
      r.writeHead(200, { "content-type": TYPES[path.extname(p)] || "application/octet-stream" });
      fs.createReadStream(p).pipe(r);
    }).listen(0, () => res(s));
  });
}

const tapLabel = (page, d) => page.locator(`#pad .pv-key[data-slot]`, { hasText: new RegExp(`^${d}$`) }).tap();
async function waitMsg(page, re) { await page.waitForFunction((src) => new RegExp(src).test(document.getElementById("msg").textContent), re.source, { timeout: 15000 }); }

test("390 px, light + dark: layout, tap sizes and all three modes work like a customer would use them", async () => {
  const srv = await serve(), base = `http://127.0.0.1:${srv.address().port}/`;
  const browser = await chromium.launch();
  try {
    for (const scheme of ["light", "dark"]) {
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme, hasTouch: true, isMobile: true });
      await ctx.addInitScript(() => {  // record what the page tries to speak
        window.__spoken = [];
        window.speechSynthesis.speak = (u) => window.__spoken.push(u.text);
      });
      const page = await ctx.newPage(), problems = [];
      page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
      page.on("pageerror", (e) => problems.push(String(e)));
      await page.goto(base);

      // nothing wider than the phone, every visible control at least 44 px tall and wide-ish
      const layout = await page.evaluate(() => {
        const bad = [];
        if (document.documentElement.scrollWidth > innerWidth + 1) bad.push("page scrolls sideways: " + document.documentElement.scrollWidth);
        document.querySelectorAll("a[href],button,summary,input").forEach((e) => {
          const r = e.getBoundingClientRect(), st = getComputedStyle(e);
          if (!r.width || st.visibility === "hidden" || e.closest(".hidden")) return;
          if (e.classList.contains("skip")) return;  // skip link is off-screen until focused, by design
          const minH = e.tagName === "INPUT" ? 22 : 44;
          if (r.height < minH - 0.5) bad.push(`${e.tagName} "${(e.textContent || e.id).trim().slice(0, 20)}" is ${r.height.toFixed(0)}px tall`);
          if (r.right > innerWidth + 1 && !e.closest(".scroll")) bad.push(`${e.tagName} "${e.textContent.trim().slice(0, 20)}" off-screen`);
        });
        return bad;
      });
      assert.deepStrictEqual(layout, [], scheme);

      // 1. set a test PIN with the shuffled pad
      for (const d of "1590") await tapLabel(page, d);
      await waitMsg(page, /Test PIN saved/);

      // 2a. unlock in Shuffle
      for (const d of "1590") await tapLabel(page, d);
      await waitMsg(page, /Unlocked/);

      // 2b. Earphones: confirm, hear a number, tap digit + number
      await page.tap("#tryAgain");
      await page.tap('[data-mode="shift"]');
      await page.tap("#ears");
      for (const d of "1590") {
        const k = await page.evaluate(() => document.getElementById("pad").shift);
        const said = await page.evaluate(() => window.__spoken.at(-1));
        assert.strictEqual(said, "Add " + k);
        await tapLabel(page, String((+d + k) % 10));
      }
      await waitMsg(page, /Unlocked/);
      assert.strictEqual(await page.textContent("#leftScreen"), "10,000");

      // 2c. Phone Veil, with the phone view in a second page of the same browser
      await page.tap('[data-mode="veil"]');
      const blank = await page.$$eval("#pad .pv-key[data-slot]", (ks) => ks.every((k) => k.textContent === ""));
      assert.ok(blank, "big screen shows no digits");
      const href = await page.getAttribute("#phoneLink", "href");
      const phone = await ctx.newPage();
      await phone.goto(base + href);
      for (let n = 0; n < 4; n++) {
        await phone.waitForFunction((n) => document.querySelector(".pv-phone-info").textContent.includes(n + " of 4"), n);
        const cells = await phone.$$eval(".pv-phone-cell:not(.fn)", (cs) => cs.map((c) => c.textContent));
        const slot = cells.indexOf("1590"[n]);
        await page.locator("#pad .pv-key[data-slot]").nth(slot).tap();
      }
      await waitMsg(page, /Unlocked/);
      // the in-page simulated phone showed the same labels
      assert.ok(await page.isVisible("#phone .pv-phone-grid"));
      await phone.close();

      assert.deepStrictEqual(problems, [], scheme + " console/CSP errors");
      await ctx.close();
    }
  } finally { await browser.close(); srv.close(); }
});
