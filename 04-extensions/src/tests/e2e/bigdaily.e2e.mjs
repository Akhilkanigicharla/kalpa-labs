// One-off check (31 Dec 2026, on a check/ branch only): a large history restored from a file, then the daily backup file,
// in a real Chromium. The package is a copy whose manifest already holds "downloads" (it is asked for in settings).
import { chromium } from "playwright";
import fs from "node:fs"; import os from "node:os"; import path from "node:path";
const PKG = process.env.PKG, tmp = fs.mkdtempSync(path.join(os.tmpdir(), "tlb-big-")), copy = path.join(tmp, "pkg");
fs.cpSync(PKG, copy, { recursive: true });
const m = JSON.parse(fs.readFileSync(path.join(copy, "manifest.json"), "utf8")); m.permissions.push("downloads"); m.optional_permissions = (m.optional_permissions ?? []).filter((p) => p !== "downloads"); fs.writeFileSync(path.join(copy, "manifest.json"), JSON.stringify(m));
const wait = (ms) => new Promise((r) => setTimeout(r, ms)), H = 3600e3, now = Date.now();
for (const [n, tabs] of [[10, 40], [150, 40], [400, 30]]) {
  const ctx = await chromium.launchPersistentContext(path.join(tmp, "p" + n), { headless: true, channel: "chromium", acceptDownloads: true, args: ["--headless=new", `--disable-extensions-except=${copy}`, `--load-extension=${copy}`, "--no-sandbox"] });
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); await wait(3000);
  const id = new URL(sw.url()).host, page = await ctx.newPage(); await page.goto(`chrome-extension://${id}/options.html`);
  const sessions = Array.from({ length: n }, (_, i) => ({ id: "oa" + i, name: "Auto " + i, kind: "auto", createdAt: now - 72 * H - i * H, windows: [{ groups: [], tabs: Array.from({ length: tabs }, (_, k) => ({ url: `https://www.example-site-${k}.com/articles/2026/12/some-long-page-title-${i}-${k}`, title: `Some page ${k}` })) }] }));
  const head = JSON.parse((await page.evaluate(() => chrome.runtime.sendMessage({ type: "export" }))).json);
  const r = await page.evaluate((t) => chrome.runtime.sendMessage({ type: "restore-backup", text: t }), JSON.stringify({ ...head, sessions }));
  await page.evaluate(() => chrome.storage.local.set({ dailyBackupOn: true })); await page.evaluate(() => chrome.storage.local.remove("lastBackupAt"));
  await page.evaluate(() => chrome.alarms.create("daily-backup", { when: Date.now() + 1000 })); await wait(15000);
  const s = await page.evaluate(() => chrome.storage.local.get(["lastBackupAt", "dailyBackupFailedAt", "spare"])); const d = await page.evaluate(() => chrome.downloads.search({}));
  console.log(`${n} restored snapshots of ${tabs} tabs: restore said ${JSON.stringify(r).slice(0, 80)}; daily file written: ${!!s.lastBackupAt}; failed mark: ${!!s.dailyBackupFailedAt}; downloads ${JSON.stringify(d.map((x) => [x.state, x.error ?? "", x.fileSize]))}; spare ${((s.spare ?? "").length / 1048576).toFixed(2)} MB`);
  await ctx.close();
}
