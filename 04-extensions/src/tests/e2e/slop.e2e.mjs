// Kalpa slop check on the real built popup and settings page (Akhil's Impeccable reel, 23 Dec 2026).
// Runs 00-hq/design/kui/slopcheck.js, our port of the 63 Impeccable rules, inside the extension pages at 390 px light + dark
// (settings also at 1280 px), plus the two rules the site runner adds: cream background and faces outside the Kalpa type.
// Any "slop" rule fails the run; quality findings are printed. Run after a build: node tests/e2e/slop.e2e.mjs
import { chromium } from "playwright";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const js = fs.readFileSync(path.resolve(import.meta.dirname, "../../../../00-hq/design/kui/slopcheck.js"), "utf8");
const FACES = ["ibm plex sans", "ibm plex mono", "noto sans telugu", "noto sans devanagari", "system-ui", "ui-sans-serif",
  "ui-monospace", "sans-serif", "monospace", "apple color emoji", "segoe ui emoji", "noto color emoji"];
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-slop-"));
const ctx = await chromium.launchPersistentContext(profile, {
  headless: true,
  ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"],
});
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let slop = 0;
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
  const id = new URL(sw.url()).host;
  for (const [file, widths] of [["popup.html", [390]], ["options.html", [390, 1280]]]) {
    for (const width of widths) for (const scheme of ["light", "dark"]) {
      const pg = await ctx.newPage();
      await pg.setViewportSize({ width, height: 844 });
      await pg.emulateMedia({ colorScheme: scheme });
      await pg.goto(`chrome-extension://${id}/${file}`);
      await pg.waitForTimeout(600);
      const found = await pg.evaluate(js);
      const extra = await pg.evaluate((faces) => {
        const out = [], bg = getComputedStyle(document.body).backgroundColor;
        const m = /rgba?\(([^)]+)\)/.exec(bg);
        if (m) { const [r, g, b] = m[1].split(/[ ,]+/).map(Number); if (min(r, g, b) > 200 && r - b >= 8 && r >= g >= b) out.push({ rule: "cream-palette", kind: "slop", el: "body", note: bg }); }
        function min(...a) { return Math.min(...a); }
        const seen = new Set();
        for (const e of document.querySelectorAll("body *")) {
          if (!e.offsetParent || ![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
          const first = getComputedStyle(e).fontFamily.split(",")[0].trim().replace(/["']/g, "").toLowerCase();
          if (!faces.includes(first)) seen.add(first);
        }
        for (const f of seen) out.push({ rule: "design-system-font", kind: "slop", el: "page", note: f });
        return out;
      }, FACES);
      const all = [...found, ...extra];
      const s = all.filter((f) => f.kind === "slop"), q = all.filter((f) => f.kind !== "slop");
      slop += s.length;
      console.log(`  ${s.length ? "✗" : "✓"} ${file} ${width} ${scheme}: ${s.length} slop, ${q.length} quality`);
      for (const f of [...s, ...q].slice(0, 12)) console.log(`      ${f.kind} ${f.rule} ${f.el} ${f.note || ""}`);
      await pg.close();
    }
  }
} finally {
  await ctx.close();
  fs.rmSync(profile, { recursive: true, force: true });
}
if (slop) { console.log(`SLOP CHECK FAILED: ${slop} hits in the popup or settings`); process.exit(1); }
console.log("SLOP CHECK PASSED (popup + settings)");
