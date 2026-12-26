// PinVeil customer flows in Chromium at 390 px, light + dark, against the in-memory fake API (test/fake-api.js) on the
// same origin. Added in the 23-24 Dec 2026 rebuild for the real-time pieces and the UI detailing:
// - landing: tap ripple answers a touch; the sandbox's live session timeline and the Phone Veil pairing badge update as the
//   session moves; the pad works from the keyboard (one tab stop, arrow keys); the "resting" error recovers with Try again;
//   reduced motion switches the animations off;
// - docs: every page, the Copy button confirms with "Copied";
// - dashboard (mocked API): events and webhook deliveries arrive live without a reload, "Send again" and "Send test event"
//   answer, rolling a live key needs the project name typed, billing offers point at the shared Kalpa checkout and a paid
//   unlock starts the plan live;
// - owner admin: token gate, customers, read-only view (mocked API);
// - status: live checks and the incident history.
// Every page also passes check(): no sideways scroll, 44 px controls, no console or CSP errors. Screenshots: test-results/flows-*.
// Runs in CI (.github/workflows/quality.yml and pinveil.yml); Chromium can't be downloaded in the build sandbox.
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const { createFake } = require("./fake-api.js");
const { SHOTS, serve, check, tapPin } = require("./browser-kit.js");

const CSRF = { "x-pinveil-csrf": "1" };
const ev = (n, type = "pin.verified") => ({ id: "evt_" + String(n).padStart(9, "0") + "AAAAAAAAAAAAAAAA", type, created: new Date(Date.UTC(2026, 11, 23, 10, n)).toISOString(),
  data: { session: "ses_x", user: "cust_" + n, mode: "shuffle", attempts_left: 9 } });

function dashFake() {
  const fake = createFake({ signedIn: true, events: [ev(1)], deliveries: [
    { id: "dlv_00000000aAAAAAAAAAAAA", event: ev(1).id, type: "pin.verified", attempt: 2, ok: false, status: 503, at: "2026-12-23T10:02:00.000Z", ms: 120, next_retry_at: "2026-12-23T11:02:00.000Z", gave_up: false, how: "auto" }] });
  fake.state.plan = "starter";
  fake.handle("POST", "/pinveil/api/v1/dash/projects", CSRF, '{"name":"Shop"}');
  const pid = fake.state.projects[0].id;
  fake.handle("PUT", `/pinveil/api/v1/dash/projects/${pid}/webhook`, CSRF, JSON.stringify({ mode: "live", url: "https://hooks.example.com/pv" }));
  for (const mode of ["test", "live"]) fake.handle("POST", `/pinveil/api/v1/dash/projects/${pid}/keys`, CSRF, JSON.stringify({ mode }));
  return fake;
}

async function newPage(browser, scheme, extra = {}) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme, hasTouch: true, isMobile: true, ...extra });
  const page = await ctx.newPage(), problems = [];
  page.setDefaultTimeout(20000);
  page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
  page.on("pageerror", (e) => problems.push(String(e)));
  return { ctx, page, problems };
}

test("flows at 390 px, light + dark: landing sandbox live, docs, dashboard live (mocked API), status", { timeout: 420000 }, async () => {
  fs.mkdirSync(SHOTS, { recursive: true });
  const browser = await chromium.launch();
  const servers = [];
  const shot = (page, name, full = false) => page.screenshot({ path: path.join(SHOTS, `flows-${name}.png`), fullPage: full });
  try {
    for (const scheme of ["light", "dark"]) {
      // ---------------- landing + sandbox ----------------
      const fake = createFake({ merchant: "Corner Gym" });
      const srv = await serve(fake), base = `http://127.0.0.1:${srv.address().port}/`;
      servers.push(srv);
      const { ctx, page, problems } = await newPage(browser, scheme);
      await page.goto(base);
      await check(page, `landing ${scheme}`, problems);

      // tap ripple: a touch on a control draws the Kalpa ripple layer
      await page.evaluate(() => { window.__sawTap = false; new MutationObserver((ms) => { if (ms.some((m) => [...m.addedNodes].some((n) => n.classList && n.classList.contains("kl-tap")))) window.__sawTap = true; }).observe(document.body, { childList: true, subtree: true }); });
      await page.locator('#sbModes [data-mode="shift"]').tap();
      await page.waitForFunction(() => window.__sawTap === true, null, { timeout: 3000 });
      await page.locator('#sbModes [data-mode="shuffle"]').tap();

      // sandbox: live timeline in Shuffle
      assert.match(await page.locator("#sbTimeline").textContent(), /Nothing yet/);
      await page.fill("#sbPin", "4071");
      await page.locator("#sbSet").tap();
      await tapPin(page, base, "4071");
      await page.waitForFunction(() => /POST \/verify: match/.test(document.getElementById("sbTimeline").textContent));
      const lines = await page.$$eval("#sbTimeline li", (ls) => ls.map((l) => l.textContent));
      assert.strictEqual(lines.filter((l) => /key position row \d, col \d sent/.test(l)).length, 4, lines.join("\n"));
      assert.ok(!/\b4071\b/.test(lines.join(" ")), "the PIN never shows in the timeline");
      await page.locator("#sbLive").scrollIntoViewIfNeeded();
      await shot(page, `sandbox-timeline-${scheme}`);

      // the pad from the keyboard: one tab stop, arrow keys move between keys
      await page.locator("#sbStart").tap();
      await page.waitForSelector('#device .key[data-slot="0"]:not([disabled])');
      await page.focus('#device .key[data-slot="0"]');
      await page.keyboard.press("ArrowRight");
      assert.strictEqual(await page.evaluate(() => document.activeElement.dataset.slot), "1");
      await page.keyboard.press("ArrowDown");
      assert.strictEqual(await page.evaluate(() => document.activeElement.dataset.slot), "4");
      assert.strictEqual(await page.$$eval("#device .key[data-slot]", (ks) => ks.filter((k) => k.tabIndex === 0).length), 1, "one tab stop for the whole pad");

      // Phone Veil: the pairing badge follows the phone live
      await page.locator('#sbModes [data-mode="veil"]').tap();
      await page.waitForSelector("#device .qr svg");
      await page.waitForFunction(() => document.getElementById("sbPair").dataset.pairing === "waiting");
      const last = await (await fetch(base + "__test/last")).json();
      await fetch(base + "pinveil/api/v1/pair", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ s: last.session, p: last.p }) });
      await page.waitForFunction(() => document.getElementById("sbPair").dataset.pairing === "claimed", null, { timeout: 8000 });
      await page.getByRole("button", { name: "Codes match" }).tap();
      await page.waitForFunction(() => document.getElementById("sbPair").dataset.pairing === "confirmed");
      await shot(page, `sandbox-veil-paired-${scheme}`);
      await check(page, `landing after the sandbox ${scheme}`, problems);

      // error with recovery: the sandbox rests calmly when server checking is off, and Try again recovers
      fake.state.demoDown = true;
      await page.locator("#sbChange").tap();
      await page.fill("#sbPin", "4071");
      await page.locator("#sbSet").tap();
      await page.waitForSelector("#sbResting:not(.hidden)");
      await shot(page, `sandbox-resting-${scheme}`);
      fake.state.demoDown = false;
      await page.locator("#sbRetryRest").tap();
      await page.waitForSelector("#sbResting.hidden", { state: "attached" });
      await ctx.close();

      // reduced motion: the timeline and badge animations are off
      const rm = await newPage(browser, scheme, { reducedMotion: "reduce" });
      await rm.page.goto(base);
      const anim = await rm.page.evaluate(() => {
        const li = document.createElement("li"); li.className = "fresh"; document.getElementById("sbTimeline").appendChild(li);
        return getComputedStyle(li).animationName;
      });
      assert.strictEqual(anim, "none", "reduced motion turns the row animation off");
      await rm.ctx.close();

      // ---------------- docs ----------------
      const docs = await newPage(browser, scheme);
      for (const p of ["docs/", "docs/concepts", "docs/api", "docs/security", "docs/accessibility", "docs/ai", "docs/changelog"]) {
        await docs.page.goto(base + p);
        await check(docs.page, `${p} ${scheme}`, docs.problems);
      }
      await docs.page.goto(base + "docs/");
      await docs.ctx.grantPermissions(["clipboard-read", "clipboard-write"], { origin: base.slice(0, -1) });
      const copy = docs.page.locator("button.copy").first();
      await copy.tap();
      await docs.page.waitForFunction(() => [...document.querySelectorAll("button.copy")].some((b) => b.textContent === "Copied"));
      await shot(docs.page, `docs-${scheme}`, true);
      await docs.ctx.close();

      // ---------------- dashboard, mocked API ----------------
      const df = dashFake();
      const dsrv = await serve(df), dbase = `http://127.0.0.1:${dsrv.address().port}/`;
      servers.push(dsrv);
      const dash = await newPage(browser, scheme);
      await dash.ctx.addInitScript(() => { window.PV_POLL_MS = 400; });
      await dash.page.goto(dbase + "dashboard/#events");
      await dash.page.waitForFunction(() => document.querySelectorAll("#evRows tr:not(.skel-row)").length === 1);
      df.state.events.unshift(ev(2, "pin.failed"));
      await dash.page.waitForFunction(() => document.querySelectorAll("#evRows tr").length === 2 && document.querySelector("#evRows tr.fresh"), null, { timeout: 8000 });
      assert.match(await dash.page.locator("#evNews").textContent(), /1 new event/);
      await shot(dash.page, `dash-events-live-${scheme}`);
      await check(dash.page, `dashboard events ${scheme}`, dash.problems);
      await dash.page.locator('#evTab [data-tab="deliveries"]').tap();
      await dash.page.waitForFunction(() => document.querySelectorAll("#dlvRows tr:not(.skel-row)").length === 1);
      await dash.page.getByRole("button", { name: "Send again" }).first().tap();
      await dash.page.waitForFunction(() => document.querySelectorAll("#dlvRows tr").length === 2, null, { timeout: 8000 });
      await shot(dash.page, `dash-deliveries-${scheme}`);
      await check(dash.page, `dashboard deliveries ${scheme}`, dash.problems);

      // settings: send a test event
      await dash.page.goto(dbase + "dashboard/#settings");
      await dash.page.getByRole("button", { name: "Send test event" }).first().tap();
      await dash.page.waitForFunction(() => /Delivered: your endpoint answered HTTP 200/.test(document.body.textContent));
      await check(dash.page, `dashboard settings ${scheme}`, dash.problems);

      // keys: rolling the live secret key needs the project name typed
      await dash.page.goto(dbase + "dashboard/#keys");
      await dash.page.getByRole("button", { name: "Roll secret key" }).nth(1).tap();
      await dash.page.waitForSelector("#dlgConfirm[open]");
      assert.ok(await dash.page.locator("#cfGo").isDisabled(), "confirm stays off until the name is typed");
      await dash.page.fill("#cfType", "Shop");
      assert.ok(await dash.page.locator("#cfGo").isEnabled());
      await shot(dash.page, `dash-roll-confirm-${scheme}`);
      await dash.page.locator("#cfNo").tap();
      await check(dash.page, `dashboard keys ${scheme}`, dash.problems);
      await dash.ctx.close();

      // billing: offers point at the shared checkout; a paid unlock starts the plan live
      const bf = createFake({ signedIn: true });
      bf.handle("POST", "/pinveil/api/v1/dash/projects", CSRF, '{"name":"Shop"}');
      const bsrv = await serve(bf), bbase = `http://127.0.0.1:${bsrv.address().port}/`;
      servers.push(bsrv);
      const bill = await newPage(browser, scheme);
      await bill.page.goto(bbase + "dashboard/#billing");
      await bill.page.waitForFunction(() => document.querySelectorAll("#billOffers a").length === 2);
      const hrefs = await bill.page.$$eval("#billOffers a", (as) => as.map((a) => a.getAttribute("href")));
      assert.ok(hrefs.every((h) => /^\/apps\/pay\/pinveil-(starter|pro)-(in|intl|year-intl)\/$/.test(h)), hrefs.join());
      await check(bill.page, `dashboard billing ${scheme}`, bill.problems);
      await bill.page.evaluate(() => localStorage.setItem("kalpa-unlock:pinveil-pro", JSON.stringify({ item: "pinveil-pro", pid: "pay_ABCDEF123456", exp: Date.UTC(2027, 0, 23), sig: "good" })));
      await bill.page.locator("#billActivate").tap();
      await bill.page.waitForFunction(() => document.getElementById("planName").textContent === "Pro");
      await shot(bill.page, `dash-billing-pro-${scheme}`);
      await bill.ctx.close();

      // ---------------- owner admin (mocked API) ----------------
      const af = createFake({ adminToken: "a".repeat(40) });
      const asrv = await serve(af), abase = `http://127.0.0.1:${asrv.address().port}/`;
      servers.push(asrv);
      const ad = await newPage(browser, scheme);
      await ad.page.goto(abase + "admin/");
      await check(ad.page, `admin locked ${scheme}`, ad.problems);
      await ad.page.fill("#tokenIn", "a".repeat(40));
      await ad.page.locator("#tokenBtn").tap();
      await ad.page.waitForFunction(() => document.querySelectorAll("#custRows tr:not(.skel-row)").length === 2);
      await ad.page.getByRole("button", { name: "View" }).first().tap();
      await ad.page.waitForSelector("#detail:not(.hidden)");
      await shot(ad.page, `admin-${scheme}`, true);
      await check(ad.page, `admin ${scheme}`, ad.problems);
      await ad.ctx.close();

      // ---------------- status ----------------
      const st = await newPage(browser, scheme);
      await st.page.goto(base + "status/");
      await st.page.waitForFunction(() => document.getElementById("statusTitle").textContent !== "Checking…");
      await check(st.page, `status ${scheme}`, st.problems);
      await shot(st.page, `status-${scheme}`, true);
      await st.ctx.close();
    }
  } finally {
    await browser.close();
    for (const s of servers) { s.closeAllConnections(); s.close(); }
  }
});
