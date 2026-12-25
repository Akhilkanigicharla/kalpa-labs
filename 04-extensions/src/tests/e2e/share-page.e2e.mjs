// 2.7 share flow, as a friend meets it (22 Dec 2026): the web share page and invite page at 390 px in 7 languages
// (the visitor's browser language picks it), a broken link, and the whole hand-off with Tab Lifeboat installed:
// share page → "Open all in Tab Lifeboat" → the extension's own preview → Open all → the tabs open in their groups.
// The site is served from 00-hq/site under its real address (kalpalabs.dpdns.org is routed to the files here), because
// Chrome lets only that origin talk to the extension (externally_connectable). Nothing leaves this machine.
// Run: npm run build && node tests/e2e/share-page.e2e.mjs        Screenshots → 04-extensions/design/screens/share-*.png
import { chromium } from "playwright";
import { deflateRawSync } from "node:zlib";
import os from "node:os"; import path from "node:path"; import fs from "node:fs"; import vm from "node:vm";

const site = path.resolve(import.meta.dirname, "../../../../00-hq/site");
const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const out = path.resolve(import.meta.dirname, "../../../design/screens"); fs.mkdirSync(out, { recursive: true });
const ORIGIN = "https://kalpalabs.dpdns.org";
const types = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon" };
// extId: an unpacked test build gets its own id, so the page's store id is swapped for it (test plumbing only)
const hits = [];
const serve = async (ctx, extId) => {
  await ctx.route(`${ORIGIN}/**`, (r) => {
    const p = decodeURIComponent(new URL(r.request().url()).pathname).replace(/\/$/, "/index.html");
    if (p.startsWith("/tab-lifeboat/api/hit")) { hits.push(r.request().postData() || ""); return r.fulfill({ status: 204 }); }  // visit counter (24 Dec 2026)
    const f = path.join(site, p);
    if (!f.startsWith(site) || !fs.existsSync(f)) return r.fulfill({ status: 404, body: "not here" });
    let body = fs.readFileSync(f);
    if (extId && p.endsWith("/tab-lifeboat/ext.js")) body = Buffer.from(body.toString("utf8").replace("kkdmhgljkdoclnifiegbiaklgjmnbfcc", extId));
    return r.fulfill({ status: 200, contentType: types[path.extname(f)] || "application/octet-stream", body });
  });
  await ctx.route("https://chromewebstore.google.com/**", (r) => r.fulfill({ status: 200, body: "store" }));
};
// the dictionaries, read the same way the pages read them
const box = { navigator: { languages: ["en"] } }; box.globalThis = box; vm.createContext(box);
for (const f of ["i18n-langs.js", "i18n.js"]) vm.runInContext(fs.readFileSync(path.join(site, "tab-lifeboat", f), "utf8"), box);
const EN = box.TLBT.EN, LANGS = box.TLB_LANGS;
const SHARE = { n: "Trip plan 🏖️", g: [["Flights", "blue", [["https://example.com/flights", "Flights"], ["https://example.org/hotels", "Hotels"]]],
  ["Things to do", "orange", [["https://example.net/a", "Beaches"]]], ["", "", [["https://example.com/map", "Map"], ["javascript:alert(1)", "bad"]]]], r: "K7M2QP9X" };
const LINK = `v1.${deflateRawSync(Buffer.from(JSON.stringify(SHARE))).toString("base64url")}`;

let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const leftEnglish = (l) => () => [...document.querySelectorAll("[data-i18n]:not([hidden])")].filter((e) => e.offsetParent !== null).map((e) => [e.dataset.i18n, e.textContent.trim()]);

const browser = await chromium.launch({ args: ["--no-sandbox"] });
try {
  for (const l of ["en", "ja", "ru", "de", "hi", "id", "pl"]) {
    const ctx = await browser.newContext({ locale: l, viewport: { width: 390, height: 844 }, colorScheme: l === "ru" ? "dark" : "light" });
    await serve(ctx); const pg = await ctx.newPage(); const errs = [];
    pg.on("pageerror", (e) => errs.push(e.message)); pg.on("console", (m) => m.type() === "error" && errs.push(m.text()));
    console.log(`share page, ${l}`);
    await pg.goto(`${ORIGIN}/tab-lifeboat/s/#${LINK}`); await pg.waitForSelector("#share:not([hidden])");
    await pg.waitForSelector("#no-ext:not([hidden])");   // no extension in this browser
    check((await pg.getAttribute("html", "lang")) === l, `page is marked lang=${l}`);
    check((await pg.textContent("#title")).trim() === SHARE.n, "the share's own name is the heading, as typed");
    check((await pg.locator(".group").count()) === 3 && (await pg.locator(".tabs a").count()) === 4, "3 groups and 4 links (the javascript: link is left out)");
    check(/K7M2QP9X/.test(await pg.textContent("#store")), "the store button carries the invite code");
    const D = l === "en" ? EN : LANGS[l];
    const same = (await pg.evaluate(leftEnglish(l))).filter(([id, txt]) => l !== "en" && txt === EN[id] && D[id] !== EN[id]);
    check(same.length === 0, `no English left${same.length ? `: ${same.map((x) => x[0]).join(", ")}` : ""}`);
    check((await pg.textContent("#meta")) !== "" && (l === "en" || l === "id" || !/\btabs?\b/.test(await pg.textContent("#meta"))), `count line: ${(await pg.textContent("#meta")).trim()}`);
    check(await pg.evaluate(() => document.documentElement.scrollWidth <= 390), "no sideways scroll at 390 px");
    await pg.screenshot({ path: path.join(out, `share-${l}.png`), fullPage: true });
    console.log(`invite page, ${l}`);
    await pg.goto(`${ORIGIN}/tab-lifeboat/invite/#K7M2QP9X`); await pg.waitForSelector("#no-ext:not([hidden])");
    check((await pg.textContent("#code")) === "K7M2QP9X" && (await pg.getAttribute("html", "lang")) === l, "invite code shown, page in the visitor's language");
    const same2 = (await pg.evaluate(leftEnglish(l))).filter(([id, txt]) => l !== "en" && txt === EN[id] && D[id] !== EN[id]);
    check(same2.length === 0, `no English left${same2.length ? `: ${same2.map((x) => x[0]).join(", ")}` : ""}`);
    check((await pg.textContent("#after b")).trim() === (D.useInvite || EN.useInvite), "the bold button name matches the button");
    await pg.waitForTimeout(100); check(hits.some((h) => /"e":"view","p":"invite"/.test(h)), "the invite visit was counted (page name only)");
    check(await pg.evaluate(() => document.documentElement.scrollWidth <= 390), "no sideways scroll at 390 px");
    await pg.screenshot({ path: path.join(out, `invite-${l}.png`), fullPage: true });
    if (l === "ru" || l === "en") {
      await pg.goto(`${ORIGIN}/tab-lifeboat/s/#v1.broken-link`); await pg.waitForSelector("#error:not([hidden])");
      check((await pg.textContent("#title")).trim() === (D.badT || EN.badT), "a broken link says so, in the visitor's language");
    }
    check(errs.length === 0, `no page errors${errs.length ? `: ${errs[0]}` : ""}`);
    await ctx.close();
  }
} finally { await browser.close(); }

// the hand-off, with Tab Lifeboat installed
console.log("share page → Tab Lifeboat");
const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-share-")), { headless: true, channel: "chromium",
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"], viewport: { width: 390, height: 844 } });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
  await serve(ctx, new URL(sw.url()).host); await ctx.route("https://example.*/**", (r) => r.fulfill({ status: 200, contentType: "text/html", body: "<title>x</title>ok" }));
  await ctx.route("https://eu.i.posthog.com/**", (r) => r.fulfill({ status: 200, body: "{}" }));
  const pg = await ctx.newPage(); await pg.goto(`${ORIGIN}/tab-lifeboat/s/#${LINK}`);
  await pg.waitForSelector("#has-ext:not([hidden])", { timeout: 5000 }).catch(() => {});
  check(await pg.isVisible("#has-ext"), "the page finds Tab Lifeboat and offers Open all");
  const preview = ctx.waitForEvent("page", { timeout: 5000 }).catch(() => null);
  await pg.click("#open-all");
  const pv = await preview; await pg.waitForSelector("#open-status:not([hidden])");
  check((await pg.getAttribute("#open-status", "class")).includes("ok"), "the page says to look in Tab Lifeboat");
  check(!!pv && pv.url().startsWith("chrome-extension://") && pv.url().includes("/share.html#v1."), "Tab Lifeboat opened its own preview (nothing opened without a tap)");
  if (pv) {
    await pv.waitForSelector("#open:not([disabled])");
    check((await pv.locator("#list li").count()) >= 4, "the preview lists the shared tabs");
    const before = ctx.pages().length; await pv.click("#open");
    for (let i = 0; i < 40 && ctx.pages().length < before + 4; i++) await pv.waitForTimeout(150);
    check(ctx.pages().length >= before + 4, `Open all opened the 4 tabs (${ctx.pages().length - before} new)`);
    // the groups get their names a moment after the tabs open, so wait for them (up to 6 s) rather than read once
    let groups = [];
    for (let i = 0; i < 40; i++) {
      groups = await sw.evaluate(() => chrome.tabGroups.query({}).then((g) => g.map((x) => `${x.title}:${x.color}`).sort()));
      if (groups.includes("Flights:blue") && groups.includes("Things to do:orange")) break;
      await pv.waitForTimeout(150);
    }
    check(groups.includes("Flights:blue") && groups.includes("Things to do:orange"), `groups kept their names and colours: ${groups.join(", ")}`);
  }
} finally { await ctx.close(); }
console.log(failed ? "SHARE PAGES FAILED" : "SHARE PAGES PASSED"); process.exit(failed ? 1 : 0);
