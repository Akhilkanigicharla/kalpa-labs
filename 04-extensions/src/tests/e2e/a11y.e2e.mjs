// Accessibility scan (axe-core, WCAG 2.1 A + AA) of every screen, light and dark, with real data and an opened session.
// Run: npm run build && node tests/e2e/a11y.e2e.mjs
import { chromium } from "playwright";
import os from "node:os"; import path from "node:path"; import fs from "node:fs";
const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const axe = fs.readFileSync(path.resolve(import.meta.dirname, "../../node_modules/axe-core/axe.min.js"), "utf8");
const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-a11y-")), { headless: true, channel: "chromium",
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false;
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); const id = new URL(sw.url()).host;
  const pg = await ctx.newPage(); await pg.setViewportSize({ width: 390, height: 900 }); await pg.goto(`chrome-extension://${id}/popup.html`);
  await pg.evaluate((x) => chrome.runtime.sendMessage(x), { type: "import", text: "https://example.com/a | Alpha\nhttps://example.com/b | Beta\n\nhttps://example.org/c | Gamma" });
  await pg.evaluate((x) => chrome.runtime.sendMessage(x), { type: "snapshot" });
  for (const scheme of ["light", "dark"]) for (const page of ["popup.html", "options.html", "feedback.html", "welcome.html", "thanks.html"]) {
    await pg.emulateMedia({ colorScheme: scheme }); await pg.goto(`chrome-extension://${id}/${page}`); await pg.waitForTimeout(600);
    const t = pg.locator(".sess-toggle").first(); if (await t.count()) { await t.click(); await pg.waitForTimeout(300); }
    await pg.evaluate(axe);   // the page CSP blocks injected script tags (good); evaluate runs it in the page for the test only
    const r = await pg.evaluate(() => axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] }));
    const bad = r.violations.map((v) => `${v.id} (${v.impact}) ×${v.nodes.length}: ${v.nodes[0].target.join(" ")}${v.nodes[0].any?.[0]?.message ? " · " + v.nodes[0].any[0].message.slice(0, 90) : ""}`);
    console.log(`  ${bad.length ? "✗" : "✓"} ${page} ${scheme}: ${bad.length ? bad.join("\n      ") : `0 problems, ${r.passes.length} rules passed`}`);
    if (bad.length) failed = true;
  }
} finally { await ctx.close(); }
console.log(failed ? "A11Y FAILED" : "A11Y PASSED"); process.exit(failed ? 1 : 0);
