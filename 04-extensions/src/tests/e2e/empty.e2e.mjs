// 25 Dec 2026 review: a brand-new user with nothing saved yet. The settings card must not say "Your tabs are safe"
// until a snapshot or a save exists; it says "Nothing is saved yet" with one Save now button, in every language.
// Run: npm run build && node tests/e2e/empty.e2e.mjs
import { chromium } from "playwright";
import os from "node:os"; import path from "node:path"; import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const LANGS = ["ro", "es", "de", "fr", "pt", "it", "hi", "ja", "ru", "id", "tr", "pl"];
const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-empty-")), {
  headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });
await ctx.route("https://eu.i.posthog.com/**", (r) => r.fulfill({ status: 200, body: "{}" }));
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); const id = new URL(sw.url()).host;
  for (const p of ctx.pages()) if (!p.url().startsWith("chrome-extension://")) await p.close().catch(() => {});   // no web pages open: nothing to snapshot
  const pg = await ctx.newPage(); await pg.setViewportSize({ width: 390, height: 900 });
  const card = () => pg.evaluate(() => ({ h: document.getElementById("h-proof").textContent.trim(), empty: !document.getElementById("st-empty").hidden,
    btn: document.getElementById("st-save-now").textContent.trim(), tall: document.getElementById("st-save-now").getBoundingClientRect().height }));
  const open = async () => { await pg.goto(`chrome-extension://${id}/options.html`); await pg.waitForTimeout(1200); return card(); };

  console.log("nothing saved yet");
  const en = await open();
  check(en.h === "Nothing is saved yet" && en.empty, `a new user does not read "Your tabs are safe" (${en.h})`);
  check(en.btn === "Save my tabs now" && en.tall >= 44, `one Save now button, ${Math.round(en.tall)} px tall`);
  for (const l of LANGS) {
    await pg.evaluate((x) => chrome.storage.local.set({ lang: x }), l);
    const c = await open();
    check(c.empty && c.h && c.h !== "Nothing is saved yet" && c.h !== "Your tabs are safe" && c.btn && c.btn !== "Save my tabs now", `${l}: "${c.h}" · "${c.btn}"`);
  }
  await pg.evaluate(() => chrome.storage.local.set({ lang: "en" }));
  console.log("after the first save");
  await open(); await pg.click("#st-save-now"); await pg.waitForTimeout(1500);
  const done = await card();
  check(done.h === "Your tabs are safe" && !done.empty, `after Save now the card says "${done.h}"`);
} catch (e) { console.log(e); failed = true; }
finally { await ctx.close(); }
if (failed) { console.log("empty e2e: FAILED"); process.exit(1); }
console.log("empty e2e: all good");
