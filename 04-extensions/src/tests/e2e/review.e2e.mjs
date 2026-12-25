// v0.7 review fixes in a real browser: "Save & close" never closes a tab it cannot bring back, and "Open N anyway"
// opens only the pages the first restore skipped. Run: npm run test:review
import { chromium } from "playwright";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const server = http.createServer((req, res) => { res.setHeader("content-type", "text/html"); res.end(`<title>Page ${req.url}</title><h1>${req.url}</h1>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-review-"));
const ctx = await chromium.launchPersistentContext(profile, {
  headless: true,
  ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"],
});
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false;
const check = (ok, msg) => { console.log(`  ${ok ? "✓" : "✗"} ${msg}`); if (!ok) failed = true; };
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
  const id = new URL(sw.url()).host;
  const urls = () => sw.evaluate(async () => (await chrome.tabs.query({})).map((t) => t.url));
  const count = async (re) => (await urls()).filter((u) => re.test(u)).length;
  for (const p of ["/a", "/b", "/pinned"]) await (await ctx.newPage()).goto(base + p);
  await sw.evaluate(async () => {
    await chrome.tabs.create({ url: "chrome://version/", active: false });
    const [p] = await chrome.tabs.query({ url: "*://*/pinned" }); await chrome.tabs.update(p.id, { pinned: true });
  });
  const own = await ctx.newPage(); await own.goto(`chrome-extension://${id}/feedback.html`);
  const msg = (m) => own.evaluate((m) => chrome.runtime.sendMessage(m), m);
  const sc = await msg({ type: "save-close", scope: "all" });
  await own.waitForTimeout(600);
  const after = await urls();
  check(sc.ok && sc.closed === 2, `Save & close closed exactly the 2 web pages (${sc.closed})`);
  check(after.some((u) => u.startsWith("chrome://version")), "the chrome:// page (cannot be reopened by an extension) stays open");
  check(after.some((u) => u.endsWith("/pinned")), "the pinned tab stays open");
  check(after.some((u) => u.endsWith("/feedback.html")), "our own page stays open");
  check(!after.some((u) => /\/(a|b)$/.test(u)), "the saved web pages are closed");

  // restore while /a is already open: /a is skipped, /b opens; "anyway" then opens /a only
  await (await ctx.newPage()).goto(`${base}/a`);
  const r1 = await msg({ type: "restore", id: sc.id }); await own.waitForTimeout(1200);
  check(r1.ok && (await count(/\/a$/)) === 1 && (await count(/\/b$/)) === 1, `first restore skips the page that is already open (a=${await count(/\/a$/)}, b=${await count(/\/b$/)})`);
  const r2 = await msg({ type: "restore", id: sc.id, name: "dupes" }); await own.waitForTimeout(1200);
  check(r2.ok && (await count(/\/a$/)) === 2 && (await count(/\/b$/)) === 1, `"Open anyway" opens only the skipped page (a=${await count(/\/a$/)}, b=${await count(/\/b$/)})`);

  // nothing is recorded before the person answers the insights question
  const st = await sw.evaluate(() => chrome.storage.local.get(["tq", "tid", "insights"]));
  check(!st.insights && !(st.tq ?? []).length && !st.tid, "no usage counts and no id exist before a yes");
} catch (e) { console.error(e); failed = true; }
finally { await ctx.close(); server.close(); fs.rmSync(profile, { recursive: true, force: true }); }
console.log(failed ? "REVIEW FIXES FAILED" : "REVIEW FIXES PASSED"); process.exit(failed ? 1 : 0);
