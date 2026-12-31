// Kalpa QR Pro dashboard as a customer uses it, on a 390 px phone in light and dark. The page talks to the REAL
// Worker (worker/src) running in this process on the test SQLite database: page.route hands every API call to it.
// Covers: make key, show once, continue, make a code, QR that scans (screen + PNG), edit, scans, history, free limit,
// network failure + retry, pages of 20, Pro unlock, export, delete, sign out/in, wrong key, delete account, taps >= 44 px.
const test = require("node:test");
const assert = require("node:assert");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const jsQR = require("jsqr");

const ROOT = path.resolve(__dirname, "..");
const API = require("../src/dyn/config.js").API;
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff": "font/woff", ".webmanifest": "application/manifest+json" };
const PHONE = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36";

function serve() {
  return new Promise((res) => {
    const s = http.createServer((q, r) => {
      const p = path.join(ROOT, decodeURIComponent(q.url.split("?")[0]).replace(/^\/$/, "/index.html"));   // "/" is the free maker, as on the live site
      if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
      r.writeHead(200, { "content-type": TYPES[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r);
    }).listen(0, "127.0.0.1", () => res(s));
  });
}

async function worker(origin) {
  const { setup } = await import("../worker/test/helpers.js");
  const w = setup({ APP_ORIGIN: origin, SHORT_ORIGIN: API, UNLOCK_URL: "https://pay.test/apps/api/unlock" });
  const realFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => (String(url).startsWith("https://pay.test/") ? new Response(JSON.stringify({ ok: true, item: "qr-pro", exp: JSON.parse(init.body).unlock.exp })) : realFetch(url, init));
  w.fail = new Map(); // path+method -> how many more times it answers "network lost"
  w.route = async (route) => {
    const r = route.request(), u = new URL(r.url());
    const k = u.pathname + r.method();
    if (w.fail.get(k) > 0) { w.fail.set(k, w.fail.get(k) - 1); return route.abort("internetdisconnected"); }
    const headers = { ...r.headers(), "cf-connecting-ip": "203.0.113.5" };
    const body = ["GET", "HEAD", "OPTIONS"].includes(r.method()) ? undefined : r.postDataBuffer();
    const res = await w.worker.fetch(new Request(r.url(), { method: r.method(), headers, body }), w.env, { waitUntil() {} });
    return route.fulfill({ status: res.status, headers: Object.fromEntries(res.headers), body: Buffer.from(await res.arrayBuffer()) });
  };
  return w;
}

const decodeImg = async (page, sel) => page.evaluate(async (s) => {
  const i = document.querySelector(s); await i.decode();
  const c = document.createElement("canvas"); c.width = c.height = 400; const x = c.getContext("2d");
  x.imageSmoothingEnabled = false; x.drawImage(i, 0, 0, 400, 400);
  return Array.from(x.getImageData(0, 0, 400, 400).data);
}, sel);
const decode = (arr, w) => { const d = jsQR(new Uint8ClampedArray(arr), w, w); return d && d.data; };

// offsetHeight = the laid-out size: tap.js briefly scales a just-tapped button to 97 %, which getBoundingClientRect would see.
async function smallTaps(page) {
  await page.waitForTimeout(400);
  return page.evaluate(() => Array.from(document.querySelectorAll("a,button,input,select,textarea,summary")).filter((e) => {
    const r = e.getBoundingClientRect(); if (!r.width || getComputedStyle(e).visibility === "hidden" || e.closest("[hidden],.hidden,dialog:not([open])")) return false;
    if (e.type === "checkbox" || e.type === "file") return e.closest("label").offsetHeight < 44;
    return e.offsetHeight < 44 || r.left < -1 || r.right > 391;
  }).map((e) => e.outerHTML.slice(0, 80)));
}

test("390 px phone, light + dark: the whole Kalpa QR Pro dashboard works like a customer expects", { timeout: 240_000 }, async () => {
  const srv = await serve(), base = `http://127.0.0.1:${srv.address().port}`;
  const browser = await chromium.launch();
  try {
    for (const scheme of ["light", "dark"]) {
      const w = await worker(base);
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme, acceptDownloads: true, hasTouch: true, isMobile: true });
      await ctx.route(`${API}/**`, w.route);
      const page = await ctx.newPage(), problems = [];
      page.on("console", (m) => { if (m.type() === "error" && !/ERR_INTERNET_DISCONNECTED|Failed to load resource/.test(m.text())) problems.push(m.text()); });
      page.on("pageerror", (e) => problems.push(String(e)));
      await page.goto(`${base}/dynamic.html`);
      if (scheme === "dark") assert.strictEqual(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(255, 255, 255)", "a dark-mode phone still gets the white page");
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= 390), `${scheme}: wider than 390 px`);
      assert.deepStrictEqual(await smallTaps(page), [], `${scheme}: small taps on the sign-in screen`);

      // 1. Make a key: shown once, Continue waits for "I saved it".
      await page.tap("#newKey");
      await page.waitForSelector("#keyView:not(.hidden)");
      const key = await page.textContent("#keyText");
      assert.match(key, /^kq_[A-Za-z0-9]{32}$/);
      assert.ok(await page.isDisabled("#contKey"));
      const [kf] = await Promise.all([page.waitForEvent("download"), page.tap("#saveKey")]);
      assert.ok(fs.readFileSync(await kf.path(), "utf8").includes(key), "key file holds the key");
      await page.tap("#savedOk");
      await page.tap("#contKey");
      await page.waitForSelector("#inView:not(.hidden)");
      assert.strictEqual(await page.textContent("#keyText"), "", "the key is wiped from the page after Continue");
      await page.waitForSelector("#emptyMsg:not(.hidden)");
      assert.match(await page.textContent("#plan"), /Free plan: 0 of 3/);
      assert.ok(await page.isHidden("#getPro"), "Get Pro hidden while payments are off");
      assert.ok(await page.isDisabled("#createForm [name=slug]"), "own short name is Pro only");
      assert.ok(await page.isDisabled("#bulkFile"));

      // 2. Make a code; the QR shown and the PNG both scan to the short link.
      await page.fill("#createForm [name=target]", "example.com/menu");
      await page.fill("#createForm [name=label]", "మెనూ 🍛 O'Brien's");
      await page.tap("#createForm [type=submit]");
      await page.waitForSelector(".code .pan-qr img");
      const slug = (await w.db.row("SELECT slug FROM codes")).slug;
      const short = `${API}/${slug}`;
      assert.strictEqual(await page.textContent(".code-name"), "మెనూ 🍛 O'Brien's");
      assert.strictEqual(decode(await decodeImg(page, ".pan-qr img"), 400), short, `${scheme}: shown QR`);
      const [png] = await Promise.all([page.waitForEvent("download"), page.tap(".pan-qr [data-dl=png]")]);
      const px = await page.evaluate(async (b64) => { const i = new Image(); i.src = "data:image/png;base64," + b64; await i.decode();
        const c = document.createElement("canvas"); c.width = i.width; c.height = i.height; const x = c.getContext("2d"); x.drawImage(i, 0, 0);
        return { w: i.width, d: Array.from(x.getImageData(0, 0, i.width, i.height).data) }; }, fs.readFileSync(await png.path()).toString("base64"));
      assert.strictEqual(decode(px.d, px.w), short, `${scheme}: downloaded PNG`);
      const [svg] = await Promise.all([page.waitForEvent("download"), page.tap(".pan-qr [data-dl=svg]")]);
      assert.ok(fs.readFileSync(await svg.path(), "utf8").startsWith("<svg"));
      assert.match(await page.textContent(".pan-qr [data-act-design=edit]"), /colours/, "the panel offers the designer");
      assert.match(await page.getAttribute(".pan-qr [data-act-design=edit]", "href"), new RegExp(`^\\./\\?design=${encodeURIComponent(short).replace(/[.%]/g, "\\$&")}&code=qr_`));

      // 2b. Design this code (24 Dec 2026): the panel's link opens the free maker on this short link; the design made there
      // is saved with the code on the server, drawn in the panel, downloaded as PNG, and that PNG still scans.
      if (scheme === "light") {
        await page.tap(".pan-qr [data-act-design=edit]");
        await page.waitForSelector("#dFor:not(.hidden)");
        assert.match(await page.textContent("#dForName"), /O'Brien/);
        assert.strictEqual(await page.textContent("#payload"), short, "the designer works on the code's own short link");
        await page.tap('[data-swatch="#7A1F3D"]'); await page.tap("[data-dots=rounded]"); await page.tap("[data-eyes=rounded]");
        await page.setInputFiles("#dLogo", path.join(ROOT, "icon.svg")); await page.fill("#dCap", "Scan for our menu");
        await page.waitForFunction(() => /good/.test(document.querySelector("#dOk").className) && !/…/.test(document.querySelector("#dOk").textContent));
        await page.locator("#design").screenshot({ path: path.join(ROOT, "design", "shot-design-this-code.png") });
        await page.tap("#dSave");
        await page.waitForSelector("#inView:not(.hidden)");
        await page.waitForFunction(() => /Design saved to/.test(document.querySelector("#toast").textContent));
        const saved = JSON.parse(w.db.row("SELECT design FROM codes WHERE slug = ?", slug).design);
        assert.strictEqual(saved.fg, "#7A1F3D"); assert.strictEqual(saved.caption, "Scan for our menu"); assert.match(saved.logo, /^[0-9a-f]{64}$/);
        assert.strictEqual(w.db.row("SELECT COUNT(*) AS n FROM logos").n, 1);
        await page.tap(".code [data-act=qr]");
        await page.waitForFunction(() => { const i = document.querySelector(".pan-qr img"); return i && decodeURIComponent(i.src).includes("#7A1F3D") && decodeURIComponent(i.src).includes("<image"); });
        assert.match(await page.textContent(".pan-qr [data-act-design=edit]"), /Change the design/);
        const [dp] = await Promise.all([page.waitForEvent("download"), page.tap(".pan-qr [data-dl=png]")]);
        const got = await page.evaluate(async (b64) => {
          const i = new Image(); i.src = "data:image/png;base64," + b64; await i.decode(); const out = {};
          for (const w of [300, 600]) { const h = Math.round(w * i.height / i.width), c = document.createElement("canvas"); c.width = w; c.height = h;
            const x = c.getContext("2d"); x.drawImage(i, 0, 0, w, h); out[w] = Array.from(x.getImageData(0, 0, w, h).data); out["h" + w] = h; }
          const c = document.createElement("canvas"); c.width = i.width; c.height = i.height; const x = c.getContext("2d"); x.drawImage(i, 0, 0);
          const d = x.getImageData(0, 0, i.width, i.height).data; let maroon = 0;
          for (let p = 0; p < d.length; p += 4) if (d[p] === 0x7a && d[p + 1] === 0x1f && d[p + 2] === 0x3d) maroon++;
          return { out, maroon, tall: i.height > i.width };
        }, fs.readFileSync(await dp.path()).toString("base64"));
        assert.ok(got.maroon > 1000 && got.tall, `designed PNG has the colour and the caption band (${got.maroon})`);
        for (const w2 of [300, 600]) { const r = jsQR(new Uint8ClampedArray(got.out[w2]), w2, got.out["h" + w2]); assert.strictEqual(r && r.data, short, `designed PNG reads at ${w2} px`); }
        // the panel's Pro buttons answer a free account plainly
        await page.tap(".pan-qr [data-act-design=all]"); await page.waitForSelector("#ask[open]"); await page.tap("#askYes");
        await page.waitForFunction(() => /Pro/.test(document.querySelector("#toast").textContent));
        await page.tap(".code [data-act=qr]");
      }

      // 3. Bad link: a plain message, nothing made.
      await page.fill("#createForm [name=target]", "javascript:alert(1)");
      await page.tap("#createForm [type=submit]");
      await page.waitForFunction(() => document.querySelector("#createErr").textContent.length > 5);
      assert.strictEqual(await page.locator("li.code:not(.sk)").count(), 1);

      // 4. Edit: new link, the check page badge, history.
      await page.tap(".code [data-act=edit]");
      await page.fill(".pan-edit [name=target]", "example.com/new");
      await page.tap(".pan-edit [type=submit]");
      await page.waitForSelector(".badge.info");
      assert.strictEqual(await page.textContent(".code-target"), "https://example.com/new");
      await page.tap(".code [data-act=history]");
      await page.waitForSelector(".hist li");
      assert.match(await page.textContent(".hist"), /Link changed/);

      // 5. Scans: two phone scans of the real short link, then the numbers and bars.
      for (let i = 0; i < 2; i++) await w.call("GET", `/${slug}`, { ua: PHONE, cf: { country: "IN" } });
      await page.tap(".code [data-act=stats]");
      await page.waitForSelector(".pan-stats .total");
      await page.waitForFunction(() => /\b2 scans/.test(document.querySelector(".pan-stats .total").textContent)); // counts up (motion kit 2)
      assert.strictEqual(await page.locator(".pan-stats svg.bars").count(), 2);
      assert.match(await page.textContent(".pan-stats"), /India/);
      await page.tap(".seg2[data-days='7']");
      await page.waitForSelector(".seg2[data-days='7'][aria-pressed=true]");

      // 6. Free limit: the 4th code is refused with words that say the codes keep working.
      for (const t of ["example.com/2", "example.com/3", "example.com/4"]) { await page.fill("#createForm [name=target]", t); await page.tap("#createForm [type=submit]"); await page.waitForTimeout(150); }
      await page.waitForFunction(() => /free plan/i.test(document.querySelector("#createErr").textContent));
      assert.match(await page.textContent("#createErr"), /keep working/);
      assert.strictEqual(await page.locator("li.code:not(.sk)").count(), 3);

      // 7. Export, then delete with the confirm dialog.
      const [ex] = await Promise.all([page.waitForEvent("download"), page.tap("#exportBtn")]);
      assert.match(fs.readFileSync(await ex.path(), "utf8"), /^short_link,target,label/);
      await page.tap(".code:last-child [data-act=delete]");
      await page.waitForSelector("#ask[open]");
      await page.tap("#askYes");
      await page.waitForFunction(() => document.querySelectorAll("li.code:not(.sk)").length === 2);

      // 8. Lost connection while loading: an error with Try again, then it works.
      w.fail.set("/api/codesGET", 1);
      await page.reload();
      await page.waitForSelector("li.code:not(.sk)");
      assert.strictEqual(await page.locator("li.code:not(.sk)").count(), 2, "reads retry by themselves after one lost connection");
      w.fail.set("/api/codesGET", 3);
      await page.reload();
      await page.waitForSelector("#listErr:not(.hidden)");
      w.fail.clear();
      await page.tap("#retry");
      await page.waitForSelector("li.code:not(.sk)");

      // 9. Pro: a stored unlock from the checkout is claimed; 25 codes come in pages of 20.
      await page.evaluate(() => localStorage.setItem("kalpa-unlock:qr-pro", JSON.stringify({ item: "qr-pro", pid: "pay_TEST12345", exp: Date.now() + 30 * 86400000, sig: "a".repeat(64) })));
      await page.reload();
      await page.waitForFunction(() => /Pro until/.test(document.querySelector("#plan").textContent));
      assert.ok(await page.isEnabled("#createForm [name=slug]"));
      const id = await w.accountId(key);
      for (let i = 0; i < 23; i++) w.db.raw.prepare("INSERT INTO codes (id, slug, account_id, target, label, created_at, updated_at) VALUES (?, ?, ?, 'https://example.com/', ?, ?, ?)").run(`qr_t${i}`, `slug${i}x`, id, `Bulk ${i}`, i, i);
      await page.reload();
      await page.waitForSelector("#moreBtn:not(.hidden)");
      assert.strictEqual(await page.locator("li.code:not(.sk)").count(), 20);
      await page.tap("#moreBtn");
      await page.waitForFunction(() => document.querySelectorAll("li.code:not(.sk)").length === 25);
      assert.ok(await page.isHidden("#moreBtn"));

      // 10. Telugu switches the words; taps stay 44 px and inside the screen with a full list.
      await page.tap("[data-lang=te]");
      assert.match(await page.textContent("#inView h1"), /డైనమిక్/);
      await page.tap("[data-lang=en]");
      assert.deepStrictEqual(await smallTaps(page), [], `${scheme}: small or off-screen taps on the dashboard`);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= 390), `${scheme}: dashboard wider than 390 px`);

      // 11. Sign out clears this phone; a wrong key is refused; the right key signs in.
      await page.tap("#signOut");
      await page.waitForSelector("#outView:not(.hidden)");
      assert.strictEqual(await page.evaluate(() => localStorage.getItem("kq-acct")), null);
      await page.fill("#keyIn", "kq_" + "Z".repeat(32));
      await page.tap("#signForm [type=submit]");
      await page.waitForFunction(() => /isn't right/.test(document.querySelector("#signErr").textContent));
      await page.fill("#keyIn", key);
      await page.tap("#signForm [type=submit]");
      await page.waitForSelector("#inView:not(.hidden)");

      // 11b. Pro (light only): a code's design goes on every code and becomes the owner's own for new codes; picture for review.
      if (scheme === "light") {
        // the first code gets a shop-wide design (green, logo, "Scan me"), made through the API the designer's Save uses
        const first = await page.evaluate(() => window.KQ.call("GET", "/api/codes?limit=1").then((r) => r.items[0].id));
        await page.evaluate((id) => {
          const c = document.createElement("canvas"); c.width = c.height = 128; const x = c.getContext("2d");
          x.fillStyle = "#e4572e"; x.beginPath(); x.arc(64, 64, 64, 0, 7); x.fill(); x.fillStyle = "#fff"; x.font = "bold 84px sans-serif"; x.textAlign = "center"; x.fillText("K", 64, 94);
          return window.KQ.call("PATCH", `/api/codes/${id}/design`, { body: { design: { fg: "#14532D", eye: "#14532D", dots: "dots", eyes: "rounded", caption: "Scan me", logo: c.toDataURL("image/png") } } });
        }, first);
        await page.evaluate(() => window.KQList.load(true)); await page.waitForTimeout(400);
        const li = page.locator("li.code").first(); await li.locator("[data-act=qr]").tap();
        await page.waitForSelector(".pan-qr [data-act-design=default]");
        await page.tap(".pan-qr [data-act-design=default]");
        await page.waitForFunction(() => /New codes and CSV uploads will use this design/.test(document.querySelector("#toast").textContent));
        const acct = w.db.row("SELECT design FROM accounts");
        assert.strictEqual(JSON.parse(acct.design).caption, "Scan me", "the owner's own design is kept on the server");
        await page.tap(".pan-qr [data-act-design=all]"); await page.waitForSelector("#ask[open]"); await page.tap("#askYes");
        await page.waitForFunction(() => /Design used on \d+ codes/.test(document.querySelector("#toast").textContent));
        const plain = w.db.row("SELECT COUNT(*) AS n FROM codes WHERE design = ''").n;
        assert.strictEqual(plain, 0, "every code now has the design");
        // a new code takes the owner's own design
        await page.fill("#createForm [name=target]", "example.com/offers"); await page.fill("#createForm [name=label]", "Weekend offers");
        await page.tap("#createForm [type=submit]");
        await page.waitForFunction(() => Array.from(document.querySelectorAll(".pan-qr img")).some((i) => decodeURIComponent(i.src).includes("#14532D") && decodeURIComponent(i.src).includes("<image")));
        await page.waitForTimeout(500);
        await page.locator(".pan-qr").first().scrollIntoViewIfNeeded();
        await page.evaluate(() => window.scrollBy(0, -260));
        await page.waitForFunction(() => !document.querySelector("#toast.show"), null, { timeout: 12000 }).catch(() => {}); await page.waitForTimeout(400);
        await page.screenshot({ path: path.join(ROOT, "design", "shot-pro-dashboard.png") });
      }

      // 12. Delete the account: needs DELETE typed and the dialog; afterwards the key no longer works.
      await page.tap("#delAcct");
      await page.waitForSelector("#toast.show");
      await page.fill("#delType", "DELETE");
      await page.tap("#delAcct");
      await page.waitForSelector("#ask[open]");
      await page.tap("#askYes");
      await page.waitForSelector("#outView:not(.hidden)");
      assert.strictEqual(w.db.row("SELECT COUNT(*) AS n FROM codes").n, 0);
      assert.deepStrictEqual(problems, [], `${scheme}: console errors`);
      await ctx.close();
    }
  } finally { await browser.close(); srv.close(); }
});
