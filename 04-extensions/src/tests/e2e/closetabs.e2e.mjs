// v2.8.1 fourth check (31 Dec 2026), in a real Chromium with the unpacked package: a window's tabs closed one by one
// (as Ctrl+W held does), then the window. The "Closed window" copy must hold all 10, at every speed. Tabs closed
// earlier, with a pause before the window goes, must stay closed. A page whose title keeps changing still gets its copy.
// Run: PKG=/path/to/unzipped/chrome-package node tests/e2e/closetabs.e2e.mjs
import { chromium } from "playwright";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";
import http from "node:http";

const PKG = process.env.PKG; if (!PKG || !fs.existsSync(path.join(PKG, "manifest.json"))) { console.log("set PKG to the unzipped package"); process.exit(2); }
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "tlb-close-"));
const server = http.createServer((q, r) => {
  r.setHeader("content-type", "text/html");
  r.end(q.url.startsWith("/tick") ? `<title>0</title><script>let i=0;setInterval(()=>{document.title=String(++i)},500)</script>` : `<title>Page ${q.url}</title><p>${q.url}</p>`);
}).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const ctx = await chromium.launchPersistentContext(profile, { headless: true, channel: "chromium", args: ["--headless=new", `--disable-extensions-except=${PKG}`, `--load-extension=${PKG}`, "--no-sandbox"] });
let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const closedCopies = () => sw.evaluate(() => new Promise((res, rej) => { const q = indexedDB.open("tab-lifeboat"); q.onerror = () => rej(q.error);
  q.onsuccess = () => { const g = q.result.transaction("sessions").objectStore("sessions").getAll(); g.onsuccess = () => { q.result.close(); res(g.result.filter((s) => s.closed)); }; }; }));
const open = (urls) => sw.evaluate(async (u) => { const w = await chrome.windows.create({ url: u, focused: false }); return { id: w.id, tabs: w.tabs.map((t) => t.id) }; }, urls);
const removeTab = (id) => sw.evaluate((t) => chrome.tabs.remove(t), id);
const removeWin = (id) => sw.evaluate((w) => chrome.windows.remove(w), id);
/** Waits (up to 15 s) until the live record holds this window with `n` tabs: the state a close would save. */
const recorded = async (win, n) => { for (let i = 0; i < 60; i++) { const l = await sw.evaluate(() => chrome.storage.session.get("liveWins").then((x) => x.liveWins ?? {})); if (l[win]?.tabs.length === n) return true; await wait(250); } return false; };
async function newCopy(before) { for (let i = 0; i < 20; i++) { const c = await closedCopies(); if (c.length > before) return c.sort((a, b) => b.createdAt - a.createdAt)[0]; await wait(250); } return null; }

console.log("tabs closed one by one, then the window (Chromium " + ctx.browser()?.version?.() + ")");
for (const pace of [200, 400, 1000, 1400, 3000]) {
  const w = await open(Array.from({ length: 10 }, (_, i) => `${base}/p${pace}-${i}`)); await recorded(w.id, 10);
  const n0 = (await closedCopies()).length;
  for (const t of w.tabs.slice(1).reverse()) { await removeTab(t); await wait(pace); }
  await removeWin(w.id); const c = await newCopy(n0);
  check(c?.windows[0].tabs.length === 10, `${pace} ms between closes: the closed-window copy holds ${c?.windows[0].tabs.length ?? 0} of 10`);
}
{ // the last tab closing the window itself
  const w = await open(Array.from({ length: 10 }, (_, i) => `${base}/last-${i}`)); await recorded(w.id, 10); const n0 = (await closedCopies()).length;
  for (const t of [...w.tabs].reverse()) { await removeTab(t); await wait(400); }
  const c = await newCopy(n0); check(c?.windows[0].tabs.length === 10, `every tab closed, the last one closing the window: ${c?.windows[0].tabs.length ?? 0} of 10`);
}
{ // closed earlier, with a pause: they stay closed
  const w = await open(Array.from({ length: 10 }, (_, i) => `${base}/early-${i}`)); await recorded(w.id, 10); const n0 = (await closedCopies()).length;
  for (const t of w.tabs.slice(7)) { await removeTab(t); await wait(300); }
  // the pause is what is tested: past the 5 s run of closes (lib/closed.ts CLOSE_STREAK), once the record shows the 7
  const t = Date.now(); await recorded(w.id, 7); while (Date.now() - t < 6500) await wait(500);
  await removeWin(w.id); const c = await newCopy(n0);
  check(c?.windows[0].tabs.length === 7, `3 tabs closed, 8 s pause, then the window: the copy holds ${c?.windows[0].tabs.length ?? 0} (7: the 3 stay closed)`);
}
{ // fault 5: a title that changes every half second must not keep the record from being written
  const w = await open([`${base}/tick`, `${base}/a`, `${base}/b`]); const n0 = (await closedCopies()).length;
  const rec = await recorded(w.id, 3);   // the record is written while the title keeps changing
  await removeWin(w.id); const c = await newCopy(n0);
  check(rec && c?.windows[0].tabs.length === 3, `a page whose title changes every 0.5 s: the closed-window copy holds ${c?.windows[0].tabs.length ?? 0} of 3`);
}
await ctx.close(); server.close(); fs.rmSync(profile, { recursive: true, force: true });
console.log(failed ? "CLOSE TABS CHECK FAILED" : "CLOSE TABS CHECK PASSED"); process.exit(failed ? 1 : 0);
