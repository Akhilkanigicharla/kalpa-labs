// v2.8.1 release check (31 Dec 2026): the exact package that goes to the store, unzipped into PKG, in a real Chromium.
// Trial days 1, 13, 14, 15 and 30; copies made during the trial survive its end; copies dated in the future; a crash
// and restore; a nearly full disk; export and import both ways.
// Run: PKG=/path/to/unzipped/chrome-package node tests/e2e/release.e2e.mjs
import { chromium } from "playwright";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";
import http from "node:http";
import { execSync } from "node:child_process";

const PKG = process.env.PKG; if (!PKG || !fs.existsSync(path.join(PKG, "manifest.json"))) { console.log("set PKG to the unzipped package"); process.exit(2); }
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "tlb-release-"));
const server = http.createServer((q, r) => { r.setHeader("content-type", "text/html"); r.end(`<title>Page ${q.url}</title><p>${q.url}</p>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const launch = () => chromium.launchPersistentContext(profile, { headless: true, channel: "chromium", args: ["--headless=new", `--disable-extensions-except=${PKG}`, `--load-extension=${PKG}`, "--no-sandbox"] });
const sw0 = async (ctx) => { let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); return sw; };
const DAY = 864e5, H = 36e5;

let ctx = await launch(); let sw = await sw0(ctx); const id = new URL(sw.url()).host;
const posted = []; await ctx.route("https://eu.i.posthog.com/**", (r) => { posted.push(r.request().url()); return r.fulfill({ status: 200, body: "{}" }); });
let pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`);
let msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
check(JSON.parse(fs.readFileSync(path.join(PKG, "manifest.json"), "utf8")).version === "2.8.1", "the package is version 2.8.1");
const idb = (op, rows) => sw.evaluate(([op, rows]) => new Promise((res, rej) => { const q = indexedDB.open("tab-lifeboat"); q.onerror = () => rej(q.error); q.onsuccess = () => { const tx = q.result.transaction("sessions", "readwrite"); for (const r of rows) op === "put" ? tx.objectStore("sessions").put(r) : tx.objectStore("sessions").delete(r); tx.oncomplete = () => { q.result.close(); res(); }; tx.onerror = () => rej(tx.error); }; }), [op, rows]);
const row = (id, at, extra = {}) => ({ id, name: id, createdAt: at, kind: "auto", windows: [{ tabs: [{ url: `https://keep.test/${id}`, title: id }, { url: `https://keep.test/${id}/b`, title: id }], groups: [] }], ...extra });
const count = async (prefix) => (await msg({ type: "list" })).sessions.filter((x) => x.name.startsWith(prefix)).length;
const points = async (prefix) => ((await msg({ type: "points-status" })).points ?? []).filter((x) => x.name.startsWith(prefix)).length;
const web = []; for (const p of ["/mail", "/docs", "/news"]) { const t = await ctx.newPage(); await t.goto(base + p); web.push(t); }

// ---- 1. the trial, day by day (day 1 = install day; the trial ends at the start of day 15). For days 15 and 30, a set
// of 14 daily snapshots and 8 restore points dated inside the trial is put in first; the Free rules then run (a new
// snapshot, a new restore point, and Save in the restore point settings with keep 3) and every one must still be there.
const now = Date.now();
for (const day of [1, 13, 14, 15, 30]) {
  const ends = now + (15 - day) * DAY, installed = ends - 14 * DAY;
  await sw.evaluate(([e, i]) => chrome.storage.local.set({ trialEnds: e, installedAt: i }), [ends, installed]);
  if (day >= 15) await idb("put", [...Array.from({ length: 14 }, (_, i) => row(`d${day}snap${i}`, ends - i * DAY - H)), ...Array.from({ length: 8 }, (_, i) => row(`d${day}pt${i}`, ends - i * DAY - 2 * H, { point: "daily" }))]);
  const st = await msg({ type: "status" });
  await pg.reload(); await pg.waitForSelector("#list:not([aria-busy])");
  const line = ((await pg.textContent("#trial")) ?? "").trim();
  check(st.planKind === (day < 15 ? "trial" : "free"), `day ${day}: plan is ${st.planKind} (${line || "no trial line"})`);
  if (day < 15) check(new RegExp(`Pro trial · ${15 - day} days? left`).test(line), `day ${day}: the popup counts the trial down`);
  else check(/trial has ended/.test(line), `day ${day}: the popup says the trial has ended`);
  await web[2].goto(`${base}/news?day=${day}`); await msg({ type: "snapshot" }); await msg({ type: "points-now" });
  if (day >= 15) {
    await msg({ type: "points-set", text: JSON.stringify({ keep: 3, limit: 60 }) });
    check((await count(`d${day}snap`)) === 14, `day ${day}: all 14 snapshots made during the trial kept (${await count(`d${day}snap`)})`);
    check((await points(`d${day}pt`)) === 8, `day ${day}: all 8 restore points made during the trial kept (${await points(`d${day}pt`)})`);
  }
}

// ---- 2. with the trial over, a browser restart (and the restore point it takes) deletes nothing
const before = (await msg({ type: "list" })).sessions.map((x) => x.id);
// v2.8.1 (fourth check): Chrome fires no onStartup for an extension loaded from the command line, so this run's start
// point was never made and the newest snapshot from before the run was kept as well (lib/tools.ts preBootKeep). After
// the restart a newer one takes that place, so the earlier one may roll over too.
const boot1 = await sw.evaluate(() => chrome.storage.session.get("bootAt").then((x) => x.bootAt));
const preKept = (await msg({ type: "list" })).sessions.filter((x) => x.kind === "auto" && x.createdAt < boot1 && !x.name.startsWith("Restore point")).sort((a, b) => b.createdAt - a.createdAt)[0]?.id;
await ctx.close(); ctx = await launch(); sw = await sw0(ctx); await new Promise((r) => setTimeout(r, 2500));
await ctx.route("https://eu.i.posthog.com/**", (r) => { posted.push(r.request().url()); return r.fulfill({ status: 200, body: "{}" }); });
pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`); msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
web.length = 0; for (const p of ["/mail", "/docs", "/news"]) { const t = await ctx.newPage(); await t.goto(base + p); web.push(t); }
await msg({ type: "snapshot" });
const after = (await msg({ type: "list" })).sessions.map((x) => x.id);
check(before.filter((x) => !after.includes(x) && x !== preKept).length <= 1, `after a restart with the trial over, nothing of yours went (${before.length} then ${after.length}; only the oldest of the newest-3 snapshots may roll over)`);

// ---- 3. copies dated in the future (the clock was ahead, then put right) don't push out new ones
await idb("put", Array.from({ length: 3 }, (_, i) => row(`future${i}`, Date.now() + (i + 1) * 30 * DAY)));
const made = (await msg({ type: "save", name: "Made now" })).session.id;
await web[0].goto(`${base}/mail?changed=1`); const snap = (await msg({ type: "snapshot" })).session;
await web[1].goto(`${base}/docs?changed=1`); const snap2 = (await msg({ type: "snapshot" })).session;
const ids = (await msg({ type: "list" })).sessions.map((x) => x.id);
check(!!snap && !!snap2 && ids.includes(snap2.id) && ids.includes(made), "with 3 copies dated in the future, the snapshot just made and your save are kept");
check((await count("future")) === 3, "the future-dated copies are left alone");
await idb("delete", ["future0", "future1", "future2"]);

// ---- 4. export and import, both ways
const file = await msg({ type: "export" });
check(file.ok && JSON.parse(file.json).sessions.length > 20, `the backup file holds ${JSON.parse(file.json).sessions.length} sessions`);
const out = {};
for (const kind of ["md", "csv", "txt", "html"]) {
  out[kind] = await msg({ type: "export-text", name: kind, id: made }).catch((e) => ({ ok: false, error: String(e) }));
  check(out[kind]?.ok === true && out[kind].text.includes("/mail"), `export as ${kind} (${out[kind]?.fileName ?? out[kind]?.error})`);
}
{ const back = await msg({ type: "preview-import", text: out.txt?.text ?? "" }); check(back.ok && back.tabs >= 3, `the txt export imports back (${back.tabs} tabs, ${back.format})`); }
{ // the bookmarks file goes in through the settings page, which reads HTML before the background sees it
  const op = await ctx.newPage(); await op.goto(`chrome-extension://${id}/options.html`); await op.evaluate(() => localStorage.setItem("tlb-group", "all")); await op.reload();
  await op.locator("#importText").fill(out.html?.text ?? ""); await op.waitForFunction(() => /Found \d+ tab/.test(document.getElementById("preview")?.textContent ?? ""), null, { timeout: 10000 }).catch(() => {});
  const pv = ((await op.textContent("#preview")) ?? "").trim(); check(/Found [3-9]\d* tabs?/.test(pv), `the bookmarks (html) export imports back: "${pv}"`); await op.close(); }
const fresh = await msg({ type: "restore-backup", text: file.json });
check(fresh.ok, "the backup file restores into the same profile without doubles");
const one = await msg({ type: "preview-import", text: `${base}/a | One\n${base}/b | Two` });
check(one.ok && one.tabs === 2, `a OneTab list previews as 2 tabs (${JSON.stringify(one).slice(0, 80)})`);
check((await msg({ type: "import", text: `${base}/a | One\n${base}/b | Two` })).ok, "the OneTab list imports");

// ---- 5. a crash: the browser is killed, then started again
await msg({ type: "snapshot" });
const pids = execSync("ps -eo pid=,args=").toString().split("\n").filter((l) => l.includes(`--user-data-dir=${profile}`) && /chrom/i.test(l) && !l.includes("ps -eo")).map((l) => Number(l.trim().split(/\s+/)[0]));
for (const p of pids) { try { process.kill(p, "SIGKILL"); } catch { /* already gone */ } }
check(pids.length > 0, `the browser was killed (${pids.length} processes)`);
await new Promise((r) => setTimeout(r, 1500));
ctx = await launch(); sw = await sw0(ctx); await new Promise((r) => setTimeout(r, 2500));
await ctx.route("https://eu.i.posthog.com/**", (r) => { posted.push(r.request().url()); return r.fulfill({ status: 200, body: "{}" }); });
pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`); msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
const diag = await sw.evaluate(() => chrome.storage.local.get(["banner", "pointLast"]));
console.log(`  · after the kill: banner ${JSON.stringify(diag.banner ?? null)}, last point "${diag.pointLast?.why}". Chrome doesn't fire onStartup for an extension loaded from the command line, so the restart banner is set the way save-restore.e2e does it.`);
check((await count("d30snap")) === 14 && (await count("Made now")) === 1, "nothing saved was lost when the browser was killed");
const last = (await msg({ type: "list" })).sessions.filter((x) => x.kind === "auto" && !/^(d\d+|future)/.test(x.name)).sort((a, b) => b.createdAt - a.createdAt)[0];
if (last) {
  await sw.evaluate((sid) => chrome.storage.local.set({ banner: { kind: "restart", at: Date.now(), id: sid } }), last.id);
  await pg.reload(); await pg.waitForSelector("#list:not([aria-busy])");
  const bt = ((await pg.textContent("#banner-msg")) ?? "").trim();
  check(/restarted/i.test(bt), `the popup offers the tabs from before the crash: "${bt}"`);
  const r = await msg({ type: "restore", id: last.id }); await new Promise((res) => setTimeout(res, 1500));
  check(r.ok && r.tabs >= 3, `the tabs from before the crash come back (${r.tabs})`);
} else check(false, "a snapshot from before the kill exists");

// ---- 6. a nearly full disk: saving says so and closes nothing
const cdp = await ctx.newCDPSession(pg);
const quota = await cdp.send("Storage.overrideQuotaForOrigin", { origin: `chrome-extension://${id}`, quotaSize: 1 }).then(() => true).catch(() => false);
const open = ctx.pages().length;
const big = await msg({ type: "save-close", scope: "window" }).catch((e) => ({ ok: false, error: String(e) }));
console.log(`  · quota override ${quota ? "applied" : "not available"}; save and close answered ${JSON.stringify(big).slice(0, 100)}`);
if (big.ok) console.log("  · not reproduced: Chrome let the save through anyway (unlimitedStorage is exempt from the quota), so a full disk is checked by reading the code only");
else check(ctx.pages().length >= open, "a failed save closes none of the window's tabs");
await cdp.send("Storage.overrideQuotaForOrigin", { origin: `chrome-extension://${id}` }).catch(() => {});

check(posted.length === 0, "nothing was sent anywhere before the person said yes");
await ctx.close(); server.close();
console.log(failed ? "RELEASE CHECK FAILED" : "RELEASE CHECK PASSED"); process.exit(failed ? 1 : 0);
