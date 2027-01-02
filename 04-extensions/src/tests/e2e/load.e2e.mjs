// v0.5.1 worst-case load: a real user with years of tabs. 150 sessions (one with 2,000 tabs), emoji, Telugu and
// 1,000-character names, 300 auto snapshots. The popup must stay fast and correct, and history must not balloon.
// Run: npm run build && node tests/e2e/load.e2e.mjs
import { chromium } from "playwright";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-load-"));
const ctx = await chromium.launchPersistentContext(profile, { headless: true, channel: "chromium",
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false;
const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
  const id = new URL(sw.url()).host;
  const pg = await ctx.newPage(); await pg.setViewportSize({ width: 390, height: 900 });
  await pg.goto(`chrome-extension://${id}/popup.html`);
  // v2.3: a fresh install opens the welcome tab (checked in v2.e2e); close it so timing is measured on the page in front
  await pg.waitForTimeout(500); for (const p of ctx.pages()) if (p.url().endsWith("/welcome.html")) await p.close();
  await pg.bringToFront();
  const msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
  const now = Date.now(); const day = 864e5;
  const tab = (i, s) => ({ url: `https://site${i % 97}.example.org/${s}/${i}?q=${"x".repeat(i % 40)}`, title: `${i % 7 ? "Page" : "పేజీ 🚀 <b>bold</b>"} ${i} ${"long ".repeat(i % 3 ? 1 : 60)}` });
  const sessions = [];
  sessions.push({ id: "huge", name: "Research for thesis 📚 ".repeat(40), kind: "manual", createdAt: now - 3 * day, windows: [{ groups: [{ key: "g", title: "Chapter 1 ✍️", color: "purple", collapsed: false }], tabs: Array.from({ length: 2000 }, (_, i) => ({ ...tab(i, "huge"), groupKey: i < 300 ? "g" : null })) }] });
  for (let k = 0; k < 149; k++) sessions.push({ id: `s${k}`, name: k % 5 ? `Session ${k}` : `తెలుగు సెషన్ ${k} 🎉`, kind: k % 3 ? "manual" : "import", createdAt: now - k * 3600e3, windows: [{ groups: [], tabs: Array.from({ length: 5 + (k % 40) }, (_, i) => tab(i + k, `s${k}`)) }] });
  for (let k = 0; k < 300; k++) sessions.push({ id: `a${k}`, name: `Auto snapshot ${k}`, kind: "auto", createdAt: now - k * 5 * 60e3, windows: [{ groups: [], tabs: Array.from({ length: 30 }, (_, i) => tab(i, "auto")) }] });
  const t0 = Date.now();
  const r = await msg({ type: "restore-backup", text: JSON.stringify({ format: "tab-lifeboat-backup", version: 1, exportedAt: "", sessions }) });
  check(r.ok && r.sessions === 450, `450 sessions / ${r.tabs} tabs loaded from a backup file in ${Date.now() - t0} ms`);
  // v2.8.1 (fourth check): copies restored from a file are kept for good, so the thinning check below needs the 300
  // snapshots as the browser's own history. They are written straight into the database in place of the restored ones.
  const own = sessions.filter((x) => x.kind === "auto");
  await sw.evaluate((rows) => new Promise((res, rej) => { const q = indexedDB.open("tab-lifeboat"); q.onerror = () => rej(q.error);
    q.onsuccess = () => { const tx = q.result.transaction("sessions", "readwrite"); for (const x of rows) tx.objectStore("sessions").put(x); tx.oncomplete = () => { q.result.close(); res(); }; tx.onerror = () => rej(tx.error); }; }), own);

  // popup speed with a big library
  const t1 = Date.now(); await pg.reload(); await pg.waitForSelector("#list:not([aria-busy]) .sess");
  const listMs = Date.now() - t1;
  check(listMs < 2500, `popup shows the list in ${listMs} ms with 450 sessions`);
  const rowsShown = await pg.locator("#list > li.sess").count();
  check(rowsShown <= 152, `auto snapshots are folded: ${rowsShown} rows drawn, not 450`);
  const r2 = await pg.evaluate(() => ({ w: document.documentElement.scrollWidth, vw: document.documentElement.clientWidth }));
  check(r2.w <= r2.vw, `no sideways scroll with 1,000-character names (${r2.w}/${r2.vw})`);
  // opening the 2,000-tab session draws a page, not everything
  const showAll = pg.locator("#list .more-row button", { hasText: /Show all \d+ sessions/ });   // v2.9: the popup draws 12, then Show all
  if (await showAll.count()) await showAll.click();
  const huge = pg.locator(".sess", { hasText: "Research for thesis" }).first();
  const t2 = Date.now(); await huge.locator(".sess-toggle").click(); await huge.locator(".tabs .tab").first().waitFor();
  const openMs = Date.now() - t2; const drawn = await huge.locator(".tabs .tab").count();
  check(openMs < 1500 && drawn <= 60, `2,000-tab session opens in ${openMs} ms, ${drawn} tabs drawn + Show all`);
  check((await huge.locator(".tabs").innerHTML()).includes("&lt;b&gt;bold"), "a page title with HTML is shown as text, never run");
  // search across everything
  const t3 = Date.now(); const hits = await msg({ type: "search", text: "పేజీ 1400" }); const searchMs = Date.now() - t3;
  check(hits.ok && hits.hits.length >= 1 && searchMs < 1500, `search over ${r.tabs} tabs: ${hits.hits?.length} hits in ${searchMs} ms`);
  // history thinning: a trial user with 300 five-minute snapshots keeps only what the rules say
  await msg({ type: "snapshot" });
  const autos = (await msg({ type: "list" })).sessions.filter((s) => s.kind === "auto").length;
  check(autos <= 60, `history thinned: ${autos} automatic snapshots kept of 301 (last 2 h all, then hourly, then daily)`);
  // no change, no new copy
  const before = (await msg({ type: "list" })).sessions.length;
  await msg({ type: "snapshot" }); await msg({ type: "snapshot" });
  check((await msg({ type: "list" })).sessions.length === before, "two snapshots with nothing changed store no extra copies");
  // export of everything stays one valid file
  const ex = await msg({ type: "export" });
  check(ex.ok && JSON.parse(ex.json).sessions.length === before, `backup file of everything: ${(ex.json.length / 1e6).toFixed(1)} MB, valid JSON`);
} finally { await ctx.close(); }
console.log(failed ? "LOAD FAILED" : "LOAD PASSED"); process.exit(failed ? 1 : 0);
