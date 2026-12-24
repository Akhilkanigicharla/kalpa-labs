// v2.9 harsh review (24 Dec 2026): a first-time user at 5, 50 and 300 tabs in real Chromium.
// Measures what a person feels (popup open, save, list, restore) and takes the pictures the review is judged on.
// Run after `npm run build`: node tests/review/scale.review.mjs   Output: design/review/ (pictures + metrics.json)
import { chromium } from "playwright";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const out = path.resolve(import.meta.dirname, "../../design/review"); fs.mkdirSync(out, { recursive: true });
const SITES = ["Inbox", "Pull request #412", "Quarterly plan", "Flight to Delhi", "Recipe: dal makhani", "Python docs", "Bank statement", "YouTube: tabla lesson", "Jira board", "Figma file", "Stack Overflow answer", "News: markets", "Amazon cart", "Wikipedia: Monsoon", "Google Sheet: budget"];
const server = http.createServer((req, res) => {
  if (req.url === "/favicon.ico") { res.statusCode = 404; return res.end(); }
  const n = Number(req.url.slice(2)) || 0; res.setHeader("content-type", "text/html");
  res.end(`<title>${SITES[n % SITES.length]} ${n}</title><h1>${req.url}</h1>`);
}).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const metrics = {};
const ms = (t0) => Math.round(performance.now() - t0);

async function run(n) {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), `tlb-${n}-`));
  const ctx = await chromium.launchPersistentContext(profile, { headless: true, channel: "chromium", viewport: { width: 1280, height: 800 },
    args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
  const m = { tabs: n };
  try {
    let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
    const id = new URL(sw.url()).host;
    await new Promise((r) => setTimeout(r, 1500));
    m.openedOnInstall = ctx.pages().map((p) => p.url()).filter((u) => !u.startsWith("about:"));
    if (n === 5 && m.openedOnInstall.length) await ctx.pages().find((p) => !p.url().startsWith("about:"))?.screenshot({ path: `${out}/first-${n}-welcome.png` });
    // open n tabs in one window, the way people collect them
    const t0 = performance.now();
    await sw.evaluate(async ({ base, n }) => { for (let i = 0; i < n; i++) await chrome.tabs.create({ url: `${base}/p${i}`, active: false }); }, { base, n });
    m.openTabsMs = ms(t0);
    await new Promise((r) => setTimeout(r, Math.min(15000, 500 + n * 30)));
    const popup = await ctx.newPage(); await popup.setViewportSize({ width: 400, height: 600 });
    let t = performance.now(); await popup.goto(`chrome-extension://${id}/popup.html`); await popup.locator("#save").waitFor(); m.popupOpenMs = ms(t);
    await popup.waitForTimeout(500); await popup.screenshot({ path: `${out}/popup-${n}-first.png` });
    m.saveLabel = (await popup.locator("#save").textContent())?.trim();
    const hint = await popup.locator("#save-msg").textContent();
    t = performance.now(); await popup.locator("#save").click();
    await popup.waitForFunction((h) => document.getElementById("save-msg")?.textContent !== h || !document.getElementById("toast")?.hidden, hint, { timeout: 10000 }).catch(() => {}); m.saveMs = ms(t);
    m.toast = (await popup.locator("#toast:not([hidden])").textContent().catch(() => null))?.trim() ?? null;
    m.saveMsg = (await popup.locator("#save-msg").textContent())?.trim();
    await popup.waitForTimeout(400); await popup.screenshot({ path: `${out}/popup-${n}-saved.png` });
    // search a word that is in some titles
    await popup.locator("#find").fill("budget"); await popup.waitForTimeout(600);
    m.searchHits = await popup.locator("#hits [role=option]").count(); await popup.screenshot({ path: `${out}/popup-${n}-search.png` });
    await popup.locator("#find").fill("");
    // the saved list on the settings page
    const opt = await ctx.newPage();
    t = performance.now(); await opt.goto(`chrome-extension://${id}/options.html`); await opt.locator("#sessions li").first().waitFor({ timeout: 30000 }).catch(() => {}); m.optionsListMs = ms(t);
    await opt.waitForTimeout(400); await opt.screenshot({ path: `${out}/options-${n}.png` });
    if (n === 50) { await opt.screenshot({ path: `${out}/options-${n}-full.png`, fullPage: true }); await opt.locator("#pro").screenshot({ path: `${out}/options-${n}-pro.png` }); }
    m.optionsHeightPx = await opt.evaluate(() => document.documentElement.scrollHeight);
    m.optionsSections = await opt.locator("section.card:visible").count();
    m.optionsButtons = await opt.locator("button:visible").count();
    m.optionsCheckboxes = await opt.locator("input[type=checkbox]:visible").count();
    // close everything, then restore from the popup the way a person would
    await sw.evaluate(async (base) => { const t = await chrome.tabs.query({}); await chrome.tabs.remove(t.filter((x) => x.url?.startsWith(base)).map((x) => x.id)); }, base);
    await popup.reload(); await popup.locator("#list li").first().waitFor({ timeout: 15000 }).catch(() => {});
    await popup.screenshot({ path: `${out}/popup-${n}-list.png` });
    const restore = popup.locator("#list li").first().getByRole("button", { name: /restore/i });
    t = performance.now(); await restore.click().catch((e) => { m.restoreError = String(e).slice(0, 200); });
    if (n > 100) { const ask = popup.locator("#list li").first().getByRole("button", { name: /^open \d+ tabs\?$/i }); m.restoreAsks = (await ask.textContent())?.trim(); await popup.screenshot({ path: `${out}/popup-${n}-ask.png` }); await ask.click(); }
    let back = 0;
    for (let i = 0; i < 120; i++) { back = await sw.evaluate((base) => chrome.tabs.query({}).then((t) => t.filter((x) => (x.pendingUrl ?? x.url)?.startsWith(base)).length), base); if (back >= n) break; await new Promise((r) => setTimeout(r, 250)); }
    m.restoreMs = ms(t); m.restoredTabs = back;
    m.loadedAfterRestore = await sw.evaluate((base) => chrome.tabs.query({}).then((t) => t.filter((x) => x.url?.startsWith(base) && !x.discarded).length), base);
    const mem = await sw.evaluate(() => (performance).memory?.usedJSHeapSize ?? null).catch(() => null); m.workerHeapMB = mem ? +(mem / 1e6).toFixed(1) : null;
    const stored = await sw.evaluate(() => chrome.storage.local.getBytesInUse(null)).catch(() => null); m.storageKB = stored ? Math.round(stored / 1024) : null;
  } catch (e) { m.error = String(e).slice(0, 300); }
  await ctx.close(); metrics[n] = m; console.log(JSON.stringify(m));
}
for (const n of (process.env.TLB_SIZES ?? "5,50,300").split(",").map(Number)) await run(n);
fs.writeFileSync(`${out}/metrics.json`, JSON.stringify(metrics, null, 2));
server.close();
