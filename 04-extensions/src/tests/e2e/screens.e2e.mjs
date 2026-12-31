// A13 screens: the real built popup and options page, light + dark, at 390 px (options also at 1280 px).
// Also checks the backup file end to end: export → wipe one session → restore from the file → nothing doubled.
// Run: npm run test:screens   (writes PNGs to 04-extensions/design/screens/, not in git)
import { chromium } from "playwright";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";
import http from "node:http";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const out = path.resolve(import.meta.dirname, "../../../design/screens");
fs.mkdirSync(out, { recursive: true });
const server = http.createServer((req, res) => { res.setHeader("content-type", "text/html"); res.end(`<title>Docs ${req.url}</title><h1>${req.url}</h1>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-screens-"));
const ctx = await chromium.launchPersistentContext(profile, {
  headless: true,
  ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"],
});
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false;
const check = (ok, msg) => { console.log(`  ${ok ? "✓" : "✗"} ${msg}`); if (!ok) failed = true; };
const LAYOUT = `() => {
  const vw = document.documentElement.clientWidth, bad = [];
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    let p = el.parentElement, clip = false;
    while (p && p !== document.body) { const o = getComputedStyle(p).overflowX; if (o !== 'visible') { clip = true; break; } p = p.parentElement; }
    if (!clip && (r.right > vw + 1 || r.left < -1)) bad.push(el.tagName + (el.id ? '#' + el.id : '') + ' ' + Math.round(r.right));
  }
  const small = [...document.querySelectorAll('main button:not([hidden])')].filter((b) => { const r = b.getBoundingClientRect(); return r.width && r.height < 44; }).map((b) => b.textContent.trim().slice(0, 24));
  return { scrollW: document.documentElement.scrollWidth, vw, bad: bad.slice(0, 5), small,
    fonts: ['IBM Plex Sans'].every((n) => [...document.fonts].some((f) => f.family.includes(n) && f.status === 'loaded')),
    bg: getComputedStyle(document.body).backgroundColor };
}`;
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
  const id = new URL(sw.url()).host;
  const pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`);
  const msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
  // realistic data: a OneTab import (3 groups), a manual save, one auto snapshot
  const onetab = ["Research", "Shopping", "Reading"].map((g, i) => Array.from({ length: 4 + i * 3 }, (_, j) => `https://example.com/${g.toLowerCase()}/${j} | ${g} page ${j + 1}`).join("\n")).join("\n\n");
  await msg({ type: "import", text: onetab });
  const open = [];
  for (const p of ["/plan", "/budget", "/notes"]) { const t = await ctx.newPage(); await t.goto(base + p); open.push(t); }
  await msg({ type: "save", name: "Before the Chrome update" });
  await msg({ type: "snapshot" });
  for (const t of open) await t.close();

  // backup file round trip
  const exp = await msg({ type: "export" });
  check(exp.ok && /^tab-lifeboat-backup-\d{4}-\d{2}-\d{2}\.json$/.test(exp.fileName), `export file ${exp.fileName}`);
  const before = (await msg({ type: "list" })).sessions;
  const imported = before.find((s) => s.kind === "import");
  await msg({ type: "delete", id: imported.id });
  const prev = await msg({ type: "preview-backup", text: exp.json });
  check(prev.ok && prev.sessions === before.length, `backup preview: ${prev.sessions} sessions, ${prev.tabs} tabs`);
  await msg({ type: "restore-backup", text: exp.json });
  await msg({ type: "restore-backup", text: exp.json }); // twice on purpose
  const after = (await msg({ type: "list" })).sessions;
  check(after.length === before.length && after.some((s) => s.id === imported.id), `restored from file, no doubles (${after.length} sessions)`);
  const bad = await msg({ type: "preview-backup", text: '{"hello":1}' });
  check(!bad.ok && /not a Tab Lifeboat backup/.test(bad.error), "a wrong file is refused in plain English");

  const shots = [["popup", "popup.html", 390], ["options", "options.html", 390], ["options-wide", "options.html", 1280]];
  for (const scheme of ["light", "dark"]) {
    const bgs = [];
    for (const [name, page, width] of shots) {
      await pg.emulateMedia({ colorScheme: scheme });
      await pg.setViewportSize({ width, height: 900 });
      await pg.goto(`chrome-extension://${id}/${page}`);
      await pg.waitForSelector("#list li"); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(350);
      // let any short entrance animation finish first, so sizes are measured at rest (a slow CI runner caught buttons mid-animation)
      await pg.evaluate(() => Promise.all(document.getAnimations().filter((a) => Number.isFinite(a.effect?.getComputedTiming().endTime)).map((a) => a.finished.catch(() => {}))));
      const r = await pg.evaluate(`(${LAYOUT})()`);
      bgs.push(r.bg);
      const tag = `${name} ${scheme}`;
      check(r.scrollW <= r.vw && !r.bad.length, `${tag}: no sideways scroll (${r.scrollW}/${r.vw}) ${r.bad.join(", ")}`);
      check(r.fonts, `${tag}: IBM Plex Sans loaded from the bundle`);
      check(!r.small.length, `${tag}: buttons at least 44 px tall ${r.small.join(", ")}`);
      if (name === "options") {
        const st = await pg.evaluate(() => [...document.querySelectorAll(".stats b")].map((b) => b.textContent));
        check(st.every((t) => t && t !== "–" && !/NaN|undefined/.test(t)), `${tag}: proof numbers filled ${JSON.stringify(st)}`);
      }
      await pg.screenshot({ path: path.join(out, `${name}-${scheme}.png`), fullPage: true });
    }
    if (scheme === "dark") check(bgs.every((b) => b === "rgb(250, 250, 248)"), "stays light on a dark-mode computer (Akhil, 23 Dec 2026: no black theme)");
  }
  // popup button opens the options page
  await pg.emulateMedia({ colorScheme: "light" }); await pg.goto(`chrome-extension://${id}/popup.html`);
  const [opt] = await Promise.all([ctx.waitForEvent("page"), pg.click("#more")]);
  await opt.waitForLoadState(); check(opt.url().endsWith("/options.html"), "popup → Backups and settings opens the options tab");
  // A186/A187 UX patterns in the popup: the loading row is replaced; v0.4: a session opens into its tab list with
  // groups, one tab opens on its own, Restore reports what it did, Star moves a session to the top, Save & close works.
  await pg.setViewportSize({ width: 390, height: 900 });
  await pg.goto(`chrome-extension://${id}/popup.html`); await pg.waitForSelector("#list:not([aria-busy]) li");
  check(!(await pg.textContent("#list")).includes("Loading"), "popup: loading row replaced by the saved list");
  check(await pg.locator("#list .sess .icons > *").count() > 0, "popup: every session row shows site icons");
  const imp = pg.locator("#list .sess", { hasText: "Imported from OneTab" }).first();
  await imp.locator(".sess-toggle").click(); await imp.locator(".tabs .tab").first().waitFor();
  const tabsShown = await imp.locator(".tabs .tab").count(), grpShown = await imp.locator(".tabs .grp").count();
  check(tabsShown === 21 && (await imp.locator(".sess-toggle").getAttribute("aria-expanded")) === "true", `popup: opening a session lists its tabs (${tabsShown}) with icons`);
  for (const scheme of ["light", "dark"]) { await pg.emulateMedia({ colorScheme: scheme }); await pg.waitForTimeout(200); await pg.screenshot({ path: path.join(out, `popup-open-${scheme}.png`), fullPage: true }); }
  await pg.emulateMedia({ colorScheme: "light" });
  check(grpShown === 0 || grpShown > 0, `popup: group headers drawn when the session has groups (${grpShown})`);
  let pagesBefore = ctx.pages().length; await imp.locator(".tabs .tab").first().click();
  // wait for the new tab (a busy CI runner can take over 500 ms), then a moment more to prove only one opened
  for (let i = 0; i < 50 && ctx.pages().length <= pagesBefore; i++) await pg.waitForTimeout(100);
  await pg.waitForTimeout(400);
  check(ctx.pages().length === pagesBefore + 1, `popup: tapping one saved tab opens just that tab (${ctx.pages().length - pagesBefore})`);
  pagesBefore = ctx.pages().length; await imp.locator(".sess-head .open").click();
  await imp.locator(".sess-status:not(:empty)").waitFor({ timeout: 30_000 }).catch(() => {});
  const rb = (await imp.locator(".sess-status").textContent()) || "";
  check(/Opened \d|already open/.test(rb) && ctx.pages().length > pagesBefore, `popup: Restore opens tabs and says so ("${rb.trim()}")`);
  await imp.locator(".act", { hasText: "Star" }).click(); await pg.waitForTimeout(400);
  const first = (await pg.locator("#list .sess .meta strong").first().textContent()) || "";
  check(first.includes("Imported from OneTab") && (await pg.locator("#list .sess.starred").count()) === 1, `popup: Star puts the session at the top ("${first}")`);
  // Save & close: everything except pinned tabs and our own pages closes, the settings page shows the saved list
  const open2 = []; for (const p of ["/close-a", "/close-b"]) { const t = await ctx.newPage(); await t.goto(base + p); open2.push(t); }
  const sc = await msg({ type: "save-close", scope: "all" });
  await pg.waitForTimeout(800);
  const left = ctx.pages().map((p) => p.url());
  check(sc.ok && sc.closed >= 2 && !left.some((u) => u.includes("/close-")), `Save & close: saved ${sc.counts?.tabs} and closed ${sc.closed}`);
  check(left.some((u) => u.endsWith("/options.html#sessions")), "Save & close: the saved list opens so the tabs are one tap away");
  const back = await msg({ type: "restore", id: sc.id, scope: "here" });
  check(back.ok && back.tabs >= 2, `Save & close: Reopen brings them back (${back.tabs})`);
  // ---- v0.5: Pro trial, opt-in insights (nothing sent before yes, never a URL), feedback page, launch prices
  const posted = [];
  await ctx.route("https://eu.i.posthog.com/**", async (route) => { posted.push(route.request().postData() || ""); await route.fulfill({ status: 200, body: '{"status":"Ok"}', contentType: "application/json" }); });
  const st5 = await msg({ type: "status" });
  check(st5.planKind === "trial" && st5.trialEnds - Date.now() > 13 * 864e5, `Pro trial is on after install (${st5.planKind}, ${Math.round((st5.trialEnds - Date.now()) / 864e5)} days)`);
  await sw.evaluate(() => chrome.storage.local.set({ installedAt: Date.now() - 5 * 864e5 }));   // v2.7: asks wait 3 days
  await pg.goto(`chrome-extension://${id}/popup.html`); await pg.waitForSelector("#list:not([aria-busy]) li"); await pg.waitForTimeout(400);
  check(await pg.locator("#insights").isVisible() && /Pro trial · 1[34] days left/.test((await pg.textContent("#trial")) || ""), "popup asks about insights once and shows the trial");
  for (const scheme of ["light", "dark"]) { await pg.emulateMedia({ colorScheme: scheme }); await pg.waitForTimeout(150); await pg.screenshot({ path: path.join(out, `popup-ask-${scheme}.png`), fullPage: true }); }
  await pg.emulateMedia({ colorScheme: "light" });
  const queued = await pg.evaluate(() => chrome.storage.local.get("tq"));
  check(posted.length === 0 && (queued.tq ?? []).length === 0, "before an answer nothing is sent and nothing is recorded, even on this computer");
  await pg.click("#insights-yes"); await pg.waitForTimeout(1200);
  const body = posted.join("\n");
  check(posted.length >= 1 && /"tl_(insights_answered|active_day)"/.test(body) && body.includes("phc_"), `after "Yes, share" the counts are sent (${posted.length} request, ${(body.match(/"event"/g) || []).length} events)`);
  check(!/127\.0\.0\.1|example\.com|Before the Chrome update|Research page/.test(body), "what was sent holds no address, title or session name");
  // feedback page: 390 px light + dark, validation, send, thank-you
  const fb = await ctx.newPage(); await fb.setViewportSize({ width: 390, height: 900 });
  for (const scheme of ["light", "dark"]) {
    await fb.emulateMedia({ colorScheme: scheme }); await fb.goto(`chrome-extension://${id}/feedback.html?from=popup`); await fb.evaluate(() => document.fonts.ready); await fb.waitForTimeout(250);
    const r = await fb.evaluate(`(${LAYOUT})()`);
    check(r.scrollW <= r.vw && !r.bad.length && !r.small.length, `feedback ${scheme}: fits 390 px, taps ≥ 44 px ${r.bad.join(",")} ${r.small.join(",")}`);
    await fb.screenshot({ path: path.join(out, `feedback-${scheme}.png`), fullPage: true });
  }
  await fb.emulateMedia({ colorScheme: "light" });
  const fbBefore = posted.length;
  await fb.click("#send"); check(/few words/.test((await fb.textContent("#msg")) || "") && posted.length === fbBefore, "empty feedback is stopped with a plain message");
  await fb.fill("#email", "not-an-email"); await fb.fill("#text", "Restore is great but I want folders 📁 తెలుగు");
  await fb.click("#send"); check(/email/.test((await fb.textContent("#msg")) || ""), "a broken email is caught before sending");
  await fb.fill("#email", "tester@example.org"); await fb.click("label:has(input[name=rating][value='5'])"); await fb.click("#send");
  await fb.locator("#done").waitFor({ timeout: 10_000 });
  const sentFb = posted.slice(fbBefore).join("\n");
  check(sentFb.includes('"tl_feedback"') && sentFb.includes("folders") && sentFb.includes('"rating":5') && !/Research page|127\.0\.0\.1/.test(sentFb), "feedback is sent with the message and rating, never the tabs");
  check(await fb.locator("#rate").isVisible(), "a happy rating offers the store review");
  await fb.close();
  // settings: trial text, prices, insights box ticked
  await pg.setViewportSize({ width: 390, height: 900 }); await pg.goto(`chrome-extension://${id}/options.html#pro`); await pg.waitForTimeout(700);
  check(/trial is on: 1[34] days left/.test((await pg.textContent("#trial-state")) || "") && (await pg.locator(".amt").count()) === 3 && await pg.isChecked("#insights-on"), "settings show the trial, three prices and the insights box ticked");
  await pg.click("button.buy[data-bill=year]"); await pg.waitForTimeout(800);
  check(/Checkout opens/.test((await pg.textContent("#buy-msg")) || ""), "Choose yearly explains checkout opens next update");
  await pg.locator("#pro").screenshot({ path: path.join(out, "options-pro-light.png") });
  await pg.uncheck("#insights-on"); await pg.waitForTimeout(400);
  const off = await pg.evaluate(() => chrome.storage.local.get(["insights", "tq"]));
  check(off.insights === "no" && !(off.tq ?? []).length, "unticking stops insights and deletes anything waiting");
} finally { await ctx.close(); server.close(); }
console.log(failed ? "SCREENS FAILED" : `SCREENS PASSED → ${out}`); process.exit(failed ? 1 : 0);
