// Real-customer run in Chromium at 390 px, light + dark (Kalpa rule 5), against the in-memory fake API
// (test/fake-api.js) served on the same origin, like the company site serves /pinveil/api/v1:
// - landing: no sideways scroll, 44 px controls, the live sandbox unlocks in Shuffle, and Phone Veil with a second
//   "phone" page that reads the layout and taps it on the big screen;
// - dashboard empty state, docs and status pages render without sideways scroll or console/CSP errors.
// Screenshots go to test-results/ (uploaded as a CI artifact). Runs in GitHub Actions (.github/workflows/pinveil.yml)
// or locally with `npm run test:browser` after `npm i --no-save playwright && npx playwright install chromium`.
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const { createFake } = require("./fake-api.js");

const ROOT = path.resolve(__dirname, "..");
const SHOTS = path.join(ROOT, "test-results");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff": "font/woff", ".woff2": "font/woff2", ".png": "image/png", ".txt": "text/plain", ".xml": "application/xml" };

function serve(fake) {
  return new Promise((res) => {
    const s = http.createServer(async (q, r) => {
      if (q.url.startsWith("/pinveil/api/v1/") || q.url.startsWith("/__test/")) {
        let body = ""; for await (const ch of q) body += ch;
        const a = fake.handle(q.method, q.url, q.headers, body);
        r.writeHead(a.status, a.headers); return void r.end(a.body);
      }
      let u = decodeURIComponent(q.url.split("?")[0].split("#")[0]);
      if (u.endsWith("/")) u += "index.html"; else if (!path.extname(u)) u += ".html";
      const p = path.join(ROOT, u);
      if (!p.startsWith(ROOT) || !fs.existsSync(p)) { r.writeHead(404, { "content-type": "text/html" }); return void fs.createReadStream(path.join(ROOT, "404.html")).pipe(r); }
      r.writeHead(200, { "content-type": TYPES[path.extname(p)] || "application/octet-stream" });
      fs.createReadStream(p).pipe(r);
    }).listen(0, "127.0.0.1", () => res(s));
  });
}

async function check(page, name, problems) {
  const bad = await page.evaluate(() => {
    const out = [];
    if (document.documentElement.scrollWidth > innerWidth + 1) out.push("page scrolls sideways: " + document.documentElement.scrollWidth + " px");
    document.querySelectorAll("button, summary, .btn, .nav a, .menu a, .foot a, .tabbar a, input:not([type=checkbox]):not([type=radio]), select").forEach((e) => {
      const r = e.getBoundingClientRect(), st = getComputedStyle(e);
      if (!r.width || st.visibility === "hidden" || e.closest("[hidden], .hidden, dialog:not([open])")) return;
      if (r.height < 43.5) out.push(`${e.tagName.toLowerCase()}.${e.className} "${(e.textContent || e.getAttribute("aria-label") || "").trim().slice(0, 30)}" is ${Math.round(r.height)} px tall`);
    });
    return out;
  });
  assert.deepStrictEqual(bad, [], name);
  assert.deepStrictEqual(problems.splice(0), [], name + ": console or CSP errors");
}

async function tapPin(page, base, pin, fromPhone) {
  for (let i = 0; i < pin.length; i++) {
    let slot;
    if (fromPhone) {   // read the layout the way a customer does: from their own phone's big grid
      await fromPhone.waitForFunction((n) => document.getElementById("progress").getAttribute("aria-label").startsWith(n + " of"), i);
      const cells = await fromPhone.$$eval("#grid .bigcell:not(.fn)", (cs) => cs.map((c) => c.textContent));
      slot = cells.indexOf(pin[i]);
    } else {
      await page.waitForFunction(() => { const f = document.querySelector("#device .face"); const im = f && f.querySelector("img.digits"); return f && !f.classList.contains("loading") && im && im.complete; });
      const lay = await (await fetch(base + "__test/layout?s=" + (await (await fetch(base + "__test/last")).json()).session)).json();
      slot = lay.layout.indexOf(String((Number(pin[i]) + (lay.k || 0)) % 10));
    }
    await page.locator(`#device .key[data-slot="${slot}"]`).tap();
  }
}

test("390 px, light + dark: landing sandbox (Shuffle and Phone Veil), dashboard empty state, docs and status", { timeout: 300000 }, async () => {
  fs.mkdirSync(SHOTS, { recursive: true });
  const browser = await chromium.launch();
  const servers = [];
  try {
    for (const scheme of ["light", "dark"]) {
      const fake = createFake({ merchant: "Corner Gym" });
      const srv = await serve(fake), base = `http://127.0.0.1:${srv.address().port}/`;
      servers.push(srv);
      console.log("# " + scheme + ": landing");
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme, hasTouch: true, isMobile: true });
      const page = await ctx.newPage(), problems = [];
      page.setDefaultTimeout(20000);
      page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
      page.on("pageerror", (e) => problems.push(String(e)));

      // landing
      await page.goto(base);
      await page.screenshot({ path: path.join(SHOTS, `landing-top-${scheme}.png`) });
      await check(page, `landing ${scheme}`, problems);
      await page.fill("#sbPin", "4071");
      await page.locator("#sbSet").tap();
      await tapPin(page, base, "4071");
      await page.waitForFunction(() => document.getElementById("sbVerdict").textContent === "Unlocked", null, { timeout: 15000 });
      assert.strictEqual(await page.locator("#camHand").textContent(), "10,000");
      await page.locator("#try").scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(SHOTS, `sandbox-shuffle-${scheme}.png`) });
      await page.screenshot({ path: path.join(SHOTS, `landing-full-${scheme}.png`), fullPage: true });

      console.log("# " + scheme + ": Phone Veil");
      // Phone Veil with a second "phone"
      await page.locator('#sbModes [data-mode="veil"]').tap();
      await page.waitForSelector("#device .qr svg");
      const last = await (await fetch(base + "__test/last")).json();
      const phoneCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme, hasTouch: true, isMobile: true });
      const phone = await phoneCtx.newPage(), phoneProblems = [];
      phone.setDefaultTimeout(20000);
      phone.on("pageerror", (e) => phoneProblems.push(String(e)));
      await phone.goto(`${base}phone#s=${last.session}&p=${last.p}`);
      assert.strictEqual(new URL(phone.url()).hash, "", "pair code wiped from the phone's address bar");
      await phone.waitForSelector("#vMatch:not(.hidden)");
      assert.strictEqual(await phone.locator("#merchant").textContent(), "Corner Gym");
      const sas = await phone.locator("#sas").textContent();
      await page.waitForSelector("#device .sas");
      assert.strictEqual(await page.locator("#device .sas").textContent(), sas, "same match code on both screens");
      await phone.screenshot({ path: path.join(SHOTS, `phone-match-${scheme}.png`) });
      await page.getByRole("button", { name: "Codes match" }).tap();
      await phone.waitForSelector("#vKeys:not(.hidden)");
      await phone.screenshot({ path: path.join(SHOTS, `phone-keys-${scheme}.png`) });
      await tapPin(page, base, "4071", phone);
      await page.waitForFunction(() => document.getElementById("sbVerdict").textContent === "Unlocked", null, { timeout: 15000 });
      await phone.waitForSelector("#vEnd:not(.hidden)");
      await check(phone, `phone ${scheme}`, phoneProblems);
      await phoneCtx.close();
      await check(page, `landing after Phone Veil ${scheme}`, problems);

      console.log("# " + scheme + ": dashboard, docs, status");
      // dashboard: signed in, no projects yet
      fake.state.signedIn = true;
      await page.goto(base + "dashboard/");
      await page.waitForSelector("#empty:not(.hidden)");
      await page.screenshot({ path: path.join(SHOTS, `dashboard-empty-${scheme}.png`), fullPage: true });
      await check(page, `dashboard ${scheme}`, problems);
      await page.fill("#projName0", "Front desk");
      await page.locator("#emptyBtn").tap();
      await page.waitForSelector("#v-keys:not([hidden])");
      await page.getByRole("button", { name: "Create test keys" }).tap();
      await page.waitForSelector("#dlgSecret[open]");
      await page.screenshot({ path: path.join(SHOTS, `dashboard-secret-${scheme}.png`) });
      fake.state.signedIn = false;

      // docs and status
      for (const [p, shot] of [["docs/", "docs-quickstart"], ["docs/api", "docs-api"], ["docs/security", "docs-security"], ["status/", "status"]]) {
        await page.goto(base + p);
        if (p === "status/") await page.waitForFunction(() => document.getElementById("statusTitle").textContent !== "Checking…");
        await page.screenshot({ path: path.join(SHOTS, `${shot}-${scheme}.png`), fullPage: p !== "docs/api" });
        await check(page, `${p} ${scheme}`, problems);
      }
      await ctx.close();
    }
  } finally {
    await browser.close();
    for (const s of servers) { s.closeAllConnections(); s.close(); }
  }
});
