// Shared by the Chromium tests (app.browser.js, flows.browser.js): a tiny static server for the PinVeil pages with the
// in-memory fake API on the same origin (as the company site serves /pinveil/api/v1), and the 390 px page check:
// no sideways scroll, every visible control at least 44 px tall, no console or CSP errors.
"use strict";
const assert = require("node:assert");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.resolve(__dirname, "..");
const SHOTS = path.join(ROOT, "test-results");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff": "font/woff", ".woff2": "font/woff2", ".png": "image/png", ".txt": "text/plain", ".xml": "application/xml" };

function serve(fake) {
  return new Promise((res) => {
    const s = http.createServer(async (q, r) => {
      if (q.url.startsWith("/pinveil/api/v1/") || q.url.startsWith("/__test/") || q.url.startsWith("/api/region")) {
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
  // Let finite animations settle first: right after a tap the Kalpa press-in (tap.js) still scales the tapped control
  // to 0.96 for ~110 ms, so a 44 px button measured mid-press reads 42 px. The resting size is what a thumb gets; looping
  // animations are left alone, and a permanent CSS transform still counts because it is part of the resting size.
  await page.evaluate(() => Promise.race([
    Promise.allSettled(document.getAnimations()
      .filter((a) => a.playState === "running" && a.effect && Number.isFinite(a.effect.getComputedTiming().endTime))
      .map((a) => a.finished)),
    new Promise((r) => setTimeout(r, 3000)),
  ]));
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

module.exports = { ROOT, SHOTS, TYPES, serve, check, tapPin };
