// v2.8.1 fourth check follow-up (31 Dec 2026), real Chromium with the unpacked package and the computer kept busy:
// 30 tabs open, the browser is killed, then started again. Chrome doesn't fire onStartup for an extension loaded from
// the command line, so the start is played the way the code does it: the snapshot runs first (as when its alarm wins),
// the start is noted as due in storage.session, and the worker is stopped before it can finish. The next wake must
// finish it: the restart banner and a start point with the 30 tabs, still there after 6 more snapshots (30 minutes).
// On Free, the snapshot from before the crash must also survive those 6 snapshots.
// Run: PKG=/path/to/unzipped/chrome-package node tests/e2e/crashstart.e2e.mjs
import { chromium } from "playwright";
import { execSync, spawn } from "node:child_process";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";
import http from "node:http";

const PKG = process.env.PKG; if (!PKG || !fs.existsSync(path.join(PKG, "manifest.json"))) { console.log("set PKG to the unzipped package"); process.exit(2); }
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "tlb-crash-"));
const server = http.createServer((q, r) => { r.setHeader("content-type", "text/html"); r.end(`<title>Page ${q.url}</title><p>${q.url}</p>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const launch = () => chromium.launchPersistentContext(profile, { headless: true, channel: "chromium", args: ["--headless=new", `--disable-extensions-except=${PKG}`, `--load-extension=${PKG}`, "--no-sandbox"] });
const sw0 = async (ctx) => { let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); return sw; };
const rows = (sw) => sw.evaluate(() => new Promise((res, rej) => { const q = indexedDB.open("tab-lifeboat"); q.onerror = () => rej(q.error);
  q.onsuccess = () => { const g = q.result.transaction("sessions").objectStore("sessions").getAll(); g.onsuccess = () => { q.result.close(); res(g.result); }; }; }));
const tabsOf = (s) => s.windows.reduce((n, w) => n + w.tabs.length, 0);
const busy = Array.from({ length: os.cpus().length }, () => spawn(process.execPath, ["-e", "for(;;){}"], { stdio: "ignore" }));   // every core busy, as after a crash
try {
  let ctx = await launch(); let sw = await sw0(ctx); const id = new URL(sw.url()).host;
  await sw.evaluate(() => chrome.storage.local.set({ trialEnds: Date.now() - 864e5, installedAt: Date.now() - 40 * 864e5 }));   // Free: keeps the newest 3 snapshots
  await sw.evaluate((u) => chrome.windows.create({ url: u }), Array.from({ length: 30 }, (_, i) => `${base}/w${i}`));
  for (let i = 0; i < 60 && (await sw.evaluate(() => chrome.tabs.query({ status: "complete" }).then((t) => t.filter((x) => x.url?.startsWith("http")).length))) < 30; i++) await wait(250);
  let pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`);
  let msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
  // the newest snapshot (this one, or an identical one the alarm already stored: "nothing changed" stores no copy)
  await msg({ type: "snapshot" }); const pre = (await rows(sw)).filter((x) => x.kind === "auto" && !x.point && !x.closed).sort((a, b) => b.createdAt - a.createdAt)[0];
  const preTabs = pre ? tabsOf(pre) : 0;
  check(preTabs >= 30, `a snapshot with the ${preTabs} open tabs exists before the crash`);
  const pids = execSync("ps -eo pid=,args=").toString().split("\n").filter((l) => l.includes(`--user-data-dir=${profile}`) && /chrom/i.test(l) && !l.includes("ps -eo")).map((l) => Number(l.trim().split(/\s+/)[0]));
  for (const p of pids) { try { process.kill(p, "SIGKILL"); } catch { /* already gone */ } }
  check(pids.length > 0, `the browser was killed (${pids.length} processes), every core kept busy`);
  await wait(1500);
  ctx = await launch(); sw = await sw0(ctx);
  pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`); msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
  // the snapshot alarm wins the race at start: it notes this run's start and saves what is open now (no web pages yet)
  await msg({ type: "snapshot" });
  const boot = await sw.evaluate(() => chrome.storage.session.get("bootAt").then((x) => x.bootAt));
  // onStartup's first step, then the worker is stopped before the banner and the start point are done
  const cdp = await ctx.newCDPSession(pg);
  await sw.evaluate((b) => chrome.storage.session.set({ startDue: b }), boot); await cdp.send("ServiceWorker.enable"); await cdp.send("ServiceWorker.stopAllWorkers");
  const before = await pg.evaluate(() => chrome.storage.local.get(["banner", "pointLast"]));
  check(!before.pointLast || before.pointLast.at < boot, "the worker was stopped before the start point was stored");
  // the next wake (any message or alarm) finishes it
  const t0 = Date.now(); let pt = null; let st = {};
  while (Date.now() - t0 < 30000) {
    await msg({ type: "status" }).catch(() => null); sw = await sw0(ctx);
    pt = (await rows(sw)).find((s) => s.point === "start" && tabsOf(s) === preTabs); st = await pg.evaluate(() => chrome.storage.local.get(["banner"]));
    if (pt && st.banner) break; await wait(250);
  }
  check(!!pt, `the next wake finished the start: a start point with the ${preTabs} tabs after ${Date.now() - t0} ms`);
  check(st.banner?.id === pre.id, "the restart banner points at the snapshot from before the crash");
  check(!(await pg.evaluate(() => chrome.storage.session.get("startDue"))).startDue, "nothing is left due");
  for (let i = 0; i < 6; i++) { const t = await ctx.newPage(); await t.goto(`${base}/after${i}`); await msg({ type: "snapshot" }); }
  const left = await rows(sw);
  check(left.some((s) => s.point === "start" && tabsOf(s) === preTabs), "30 minutes (6 snapshots) later the start point is still there");
  check(left.some((s) => s.id === pre.id), "on Free, the snapshot from before the crash is still there too");
  await ctx.close();
} finally { for (const b of busy) b.kill("SIGKILL"); server.close(); fs.rmSync(profile, { recursive: true, force: true }); }
console.log(failed ? "CRASH START CHECK FAILED" : "CRASH START CHECK PASSED"); process.exit(failed ? 1 : 0);
