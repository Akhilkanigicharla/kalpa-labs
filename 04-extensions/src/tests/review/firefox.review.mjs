// v2.9 (24 Dec 2026): Tab Lifeboat in real Firefox (desktop, headless) through geckodriver.
// Saves 5 tabs with a tab group, closes them, restores, and checks what is different on Firefox (no Drive, no
// favicon cache, no site-to-extension key handoff). Takes the 1280x800 pictures addons.mozilla.org asks for.
// Run after `npm run zip:firefox`: node tests/review/firefox.review.mjs   (needs firefox + geckodriver on PATH)
import { Builder } from "selenium-webdriver";
import firefox from "selenium-webdriver/firefox.js";
import http from "node:http";
import path from "node:path";
import fs from "node:fs";

const root = path.resolve(import.meta.dirname, "../..");
const zip = fs.readdirSync(path.join(root, ".output")).find((f) => /firefox\.zip$/.test(f) && !/sources/.test(f));
const out = path.join(root, "design/review/firefox"); fs.mkdirSync(out, { recursive: true });
const UUID = "6f1c0d7e-2b4a-4c8e-9d3f-5a7b8c9d0e1f";
const server = http.createServer((req, res) => { res.setHeader("content-type", "text/html"); res.end(`<title>Page ${req.url}</title><h1>${req.url}</h1>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
let failed = false; const results = [];
const check = (ok, msg) => { console.log(`  ${ok ? "✓" : "✗"} ${msg}`); results.push({ ok: !!ok, msg }); if (!ok) failed = true; };

// Firefox 138+ refuses WebDriver navigation to moz-extension:// pages, so pages are opened from the browser's own
// (chrome) side, which geckodriver allows with --allow-system-access (0.36+).
const opts = new firefox.Options().addArguments("-headless").windowSize({ width: 1280, height: 800 })
  .setPreference("extensions.webextensions.uuids", JSON.stringify({ "tab-lifeboat@kalpalabs.dpdns.org": UUID }));
const driver = await new Builder().forBrowser("firefox").setFirefoxOptions(opts)
  .setFirefoxService(new firefox.ServiceBuilder().addArguments("--allow-system-access")).build();
const ext = (p) => `moz-extension://${UUID}/${p}`;
async function open(p) {
  await driver.setContext(firefox.Context.CHROME);
  await driver.executeScript(`const w = Services.wm.getMostRecentWindow("navigator:browser");
    w.gBrowser.selectedTab = w.gBrowser.addTab(arguments[0], { triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal() });`, ext(p));
  await driver.setContext(firefox.Context.CONTENT);
  await driver.sleep(1000);
  for (const h of (await driver.getAllWindowHandles()).reverse()) { await driver.switchTo().window(h); if ((await driver.getCurrentUrl()) === ext(p)) return; }
  throw new Error(`no tab shows ${p}`);
}
const api = (fn, arg) => driver.executeAsyncScript(`const done = arguments[arguments.length - 1]; (${fn})(arguments[0]).then((v) => done({ v }), (e) => done({ e: String(e) }));`, arg ?? null).then((r) => { if (r?.e) throw new Error(r.e); return r?.v; });
try {
  check(!!zip, `built package ${zip}`);
  await driver.installAddon(path.join(root, ".output", zip), true);
  const caps = await driver.getCapabilities(); check(true, `Firefox ${caps.get("browserVersion")}`);
  await open("popup.html");
  const man = await api(async () => browser.runtime.getManifest());
  check(man.manifest_version === 3 && man.browser_specific_settings?.gecko?.id, `manifest v${man.manifest_version}, id ${man.browser_specific_settings?.gecko?.id}`);
  await api(async (base) => { for (const p of ["/a", "/b", "/c", "/d", "/e"]) await browser.tabs.create({ url: base + p, active: false }); await new Promise((r) => setTimeout(r, 1500)); }, base);
  const grouped = await api(async () => {
    if (!browser.tabs.group) return "no tabs.group";
    const tabs = await browser.tabs.query({}); const ids = tabs.filter((t) => /\/(b|c)$/.test(t.url)).map((t) => t.id);
    const g = await browser.tabs.group({ tabIds: ids }); await browser.tabGroups.update(g, { title: "Research", color: "purple" }); return "ok";
  });
  check(grouped === "ok", `Firefox tab groups: ${grouped}`);
  await driver.navigate().refresh(); await driver.sleep(800);
  await driver.takeScreenshot().then((b) => fs.writeFileSync(`${out}/popup-raw.png`, b, "base64"));
  const saved = await api(async () => browser.runtime.sendMessage({ type: "save", name: "Firefox test" }));
  check(saved?.ok && saved.counts.tabs >= 5, `saved ${saved?.counts?.tabs} tabs, ${saved?.counts?.groups} group`);
  await api(async (base) => { const t = await browser.tabs.query({}); await browser.tabs.remove(t.filter((x) => x.url.startsWith(base)).map((x) => x.id)); }, base);
  const res = await api(async (id) => browser.runtime.sendMessage({ type: "restore", id }), saved?.session?.id);
  check(res?.ok && res.tabs >= 5, `restore reopened ${res?.tabs} tabs`);
  await driver.sleep(1200);
  const after = await api(async () => {
    const tabs = await browser.tabs.query({}); const groups = browser.tabGroups ? await browser.tabGroups.query({}) : [];
    return { urls: tabs.map((t) => t.url), groups: groups.map((g) => ({ title: g.title, color: g.color, n: tabs.filter((t) => t.groupId === g.id).length })) };
  });
  check(["/a", "/b", "/c", "/d", "/e"].every((p) => after.urls.includes(base + p)), "all 5 pages are back");
  const g = after.groups.find((x) => x.title === "Research"); check(g && g.color === "purple" && g.n === 2, `group back: ${JSON.stringify(g)}`);
  const again = await api(async (id) => browser.runtime.sendMessage({ type: "restore", id }), saved?.session?.id);
  check(again?.ok && again.tabs === 0, `second restore opens nothing twice (${again?.alreadyOpen} already open)`);
  const drive = await api(async () => browser.runtime.sendMessage({ type: "drive-status" }));
  check(drive?.ok && drive.ready === false, "Google Drive backup says 'not yet' on Firefox instead of failing");
  const ins = await api(async () => browser.runtime.sendMessage({ type: "insights-set", name: "yes" }));
  check(ins?.ok === false, `insights stay off without Firefox's own yes: "${ins?.error}"`);
  const fb = await api(async () => browser.runtime.sendMessage({ type: "feedback-send", text: JSON.stringify({ text: "hello from the test" }) }));
  check(fb?.ok === false && /Firefox/.test(fb?.error ?? ""), "feedback is not sent without Firefox's own yes");
  const perms = await api(async () => browser.permissions.getAll());
  check(!(perms.permissions ?? []).includes("identity"), `permissions: ${(perms.permissions ?? []).join(", ")}`);
  // pictures for the listing: popup (shown in a tab, 1280x800) and the settings page
  await open("popup.html"); await driver.manage().window().setRect({ width: 440, height: 720 }); await driver.sleep(600);
  fs.writeFileSync(`${out}/amo-popup.png`, await driver.takeScreenshot(), "base64");
  await driver.manage().window().setRect({ width: 1280, height: 800 });
  await open("options.html"); await driver.sleep(500);
  fs.writeFileSync(`${out}/amo-options.png`, await driver.takeScreenshot(), "base64");
  const warns = await driver.executeScript("return [...document.querySelectorAll('.warn:not(:empty)')].filter((e) => e.offsetParent).map((e) => e.textContent.trim())");
  check(!warns.some((w) => /couldn't|failed|error|wrong/i.test(w)), `settings page notes: ${JSON.stringify(warns)}`);
  const chrome = await driver.executeScript("return (document.body.innerText.match(/Chrome/g) || []).length");
  console.log(`  i  the settings page says "Chrome" ${chrome} times on Firefox`);
} catch (e) { check(false, `crashed: ${String(e).slice(0, 300)}`); }
fs.writeFileSync(`${out}/results.json`, JSON.stringify(results, null, 2));
await driver.quit(); server.close();
process.exit(failed ? 1 : 0);
