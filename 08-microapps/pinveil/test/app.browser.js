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

const { ROOT, SHOTS, serve, check, tapPin } = require("./browser-kit.js");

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
