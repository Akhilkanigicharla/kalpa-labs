// v2.8 in real Chrome: restore points (tab limit, Keep now, the popup line, Check all finding a damaged copy), the
// locked backup file (download, wrong passphrase, right passphrase, preview) and the Someday card.
// Run: npm run build && node tests/e2e/v28.e2e.mjs   Screenshots → design/screens/v28-*.png
import { chromium } from "playwright";
import http from "node:http"; import os from "node:os"; import path from "node:path"; import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const out = path.resolve(import.meta.dirname, "../../../design/screens"); fs.mkdirSync(out, { recursive: true });
const server = http.createServer((req, res) => { res.setHeader("content-type", "text/html"); res.end(`<title>Page ${req.url}</title><h1>${req.url}</h1>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-v28-"));
const ctx = await chromium.launchPersistentContext(path.join(tmp, "profile"), {
  headless: true, acceptDownloads: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const until = async (f, ms = 10000) => { const end = Date.now() + ms; for (;;) { const v = await f(); if (v || Date.now() > end) return v; await wait(200); } };
await ctx.route("https://eu.i.posthog.com/**", (r) => r.fulfill({ status: 200, body: "{}" }));
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); const id = new URL(sw.url()).host;
  const ctl = await ctx.newPage(); await ctl.goto(`chrome-extension://${id}/options.html`);
  const viaPage = (m) => ctl.evaluate((x) => chrome.runtime.sendMessage(x), m);
  for (const p of ctx.pages()) if (p.url().includes("/welcome.html")) await p.close();

  console.log("restore points");
  const set = await viaPage({ type: "points-set", text: JSON.stringify({ start: true, limit: 10, keep: 5 }) });
  check(set.ok && set.cfg.limit === 10, "settings saved: limit 10, keep 5");
  for (let i = 0; i < 11; i++) await (await ctx.newPage()).goto(`${base}/t${i}`);
  const limit = await until(async () => (await viaPage({ type: "points-status" })).points?.find((p) => p.why === "limit"), 15000);
  check(!!limit && /Tab limit passed/.test(limit.name), "passing the tab limit keeps one restore point");
  const now = await viaPage({ type: "points-now" });
  check(now.ok && now.tabs >= 11, "Keep a restore point now keeps every open web page");
  const chk = await viaPage({ type: "points-check" });
  check(chk.ok && chk.total >= 2 && chk.good === chk.total && chk.damaged.length === 0, "Check all: every restore point is sealed and test-restores");

  const pop = await ctx.newPage(); await pop.setViewportSize({ width: 380, height: 600 }); await pop.goto(`chrome-extension://${id}/popup.html`);
  await pop.waitForSelector("#list:not([aria-busy])");
  check(await until(() => pop.isVisible("#point")), "the popup shows the last restore point next to Save & close");
  check((await pop.textContent("#point-state")) === "Checked", "…marked Checked");
  const box = await pop.locator("#point-restore").boundingBox(); check(!!box && box.height >= 44, "its Restore button is at least 44 px tall");
  await pop.screenshot({ path: path.join(out, "v28-popup-point.png") });

  // damage one stored copy behind the extension's back (as a disk fault would): the check must say so, never hide it
  await ctl.evaluate(async (pid) => {
    const db = await new Promise((ok, no) => { const r = indexedDB.open("tab-lifeboat"); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
    const tx = db.transaction("sessions", "readwrite"); const st = tx.objectStore("sessions");
    const s = await new Promise((ok) => { const r = st.get(pid); r.onsuccess = () => ok(r.result); });
    s.windows[0].tabs[0].url = "https://changed.example/"; st.put(s);
    await new Promise((ok) => { tx.oncomplete = ok; }); db.close();
  }, now.id);
  const chk2 = await viaPage({ type: "points-check" });
  check(chk2.damaged.length === 1 && chk2.damaged[0] === now.id, "a changed restore point is reported as damaged");
  await ctl.reload(); await ctl.waitForSelector("#pt-list li");
  check(await ctl.locator("#pt-list .pt-bad").count() === 1, "the settings page marks it Needs a look");
  check(/Needs a look/.test(await ctl.textContent("#pt-msg")), "…and says so above the list");
  await ctl.locator("#points-a").screenshot({ path: path.join(out, "v28-options-points.png") });

  console.log("locked backup file");
  await ctl.fill("#lf-pass", "short");
  await ctl.click("#lf-go"); await ctl.waitForFunction(() => /at least 10/.test(document.getElementById("lf-msg")?.textContent ?? ""), null, { timeout: 5000 }).catch(() => {});   // the click handler asks the plan first
  check(/at least 10/.test(await ctl.textContent("#lf-msg")), "a short passphrase is refused with a reason");
  const pass = "correct horse battery staple ✓";
  await ctl.fill("#lf-pass", pass); await ctl.fill("#lf-pass2", pass); await ctl.check("#lf-ack");
  const [dl] = await Promise.all([ctl.waitForEvent("download", { timeout: 30000 }), ctl.click("#lf-go")]);
  const file = path.join(tmp, dl.suggestedFilename()); await dl.saveAs(file);
  const bytes = fs.readFileSync(file);
  check(dl.suggestedFilename().endsWith(".tlbe") && bytes.subarray(0, 4).toString() === "TLBE", "the file is a locked .tlbe file");
  check(!bytes.includes(Buffer.from("127.0.0.1")), "no address is readable inside it");
  await ctl.setInputFiles("#restore-file", file);
  check(await until(() => ctl.isVisible("#restore-lock")), "choosing it asks for the passphrase");
  await ctl.fill("#restore-pass", "wrong passphrase here"); await ctl.click("#restore-open");
  check(await until(async () => /doesn't open this backup/.test(await ctl.textContent("#restore-preview")), 20000), "a wrong passphrase says so");
  await ctl.fill("#restore-pass", pass); await ctl.click("#restore-open");
  check(await until(async () => /session/.test(await ctl.textContent("#restore-preview")), 20000), "the right passphrase opens it and shows the preview");
  check(await ctl.isVisible("#restore-go"), "…with the Add these sessions button");

  console.log("someday card");
  const old = Date.now() - 30 * 864e5;
  const backup = { format: "tab-lifeboat-backup", version: 1, exportedAt: new Date().toISOString(), sessions: [{ id: "old-1", name: "Reading list", createdAt: old, kind: "manual", windows: [{ tabs: [{ url: `${base}/someday-article`, title: "An article saved a month ago" }], groups: [] }] }] };
  check((await viaPage({ type: "restore-backup", text: JSON.stringify(backup) })).ok, "an old saved session is in place");
  const pop2 = await ctx.newPage(); await pop2.setViewportSize({ width: 380, height: 600 }); await pop2.goto(`chrome-extension://${id}/popup.html`);
  check(await until(() => pop2.isVisible("#someday"), 5000), "the popup shows one old saved tab");
  check((await pop2.textContent("#someday-title")) === "An article saved a month ago", "…with its title");
  await pop2.screenshot({ path: path.join(out, "v28-popup-someday.png") });
  await pop2.click("#someday-done"); check(await until(() => pop2.isHidden("#someday"), 5000), "Done with it hides it");   // it hides once the background has saved it
  await pop2.reload(); await wait(1200); check(await pop2.isHidden("#someday"), "…and it does not come back");
} catch (e) { console.error(e); failed = true; }
await ctx.close(); server.close();
console.log(failed ? "v2.8 e2e: FAILED" : "v2.8 e2e: all passed"); process.exit(failed ? 1 : 0);
