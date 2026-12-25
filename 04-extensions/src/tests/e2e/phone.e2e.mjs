// Worst-case data on narrow screens (repo skill break-ui; Akhil 24 Dec 2026: "Really ui is very broken"). Real Chrome:
// long names, Telugu, emoji, a one-tab session and 40 sessions, then every Tab Lifeboat page at 360 px and 390 px wide,
// light and dark system setting. Fails if anything sticks out sideways or the page turns dark (white look only).
// Run: npm run build && node tests/e2e/phone.e2e.mjs   Screenshots → design/review/e2e/phone-*.png
import { chromium } from "playwright";
import http from "node:http"; import os from "node:os"; import path from "node:path"; import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const out = path.resolve(import.meta.dirname, "../../design/review/e2e"); fs.mkdirSync(out, { recursive: true });
const server = http.createServer((req, res) => { res.setHeader("content-type", "text/html; charset=utf-8"); res.end(`<title>${decodeURIComponent(req.url.slice(1))}</title><h1>x</h1>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-phone-"));
const ctx = await chromium.launchPersistentContext(path.join(tmp, "profile"), {
  headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
await ctx.route("https://eu.i.posthog.com/**", (r) => r.fulfill({ status: 200, body: "{}" }));
// What sticks out to the right of the screen (ignores hidden things and things inside a box that scrolls sideways on purpose).
const overflow = (page) => page.evaluate(() => {
  const w = document.documentElement.clientWidth, bad = [];
  for (const el of document.querySelectorAll("body *")) {
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const st = getComputedStyle(el); if (st.visibility === "hidden" || st.display === "none") continue;
    let p = el.parentElement, clipped = false;
    while (p) { const ps = getComputedStyle(p); if (/(auto|scroll|hidden|clip)/.test(ps.overflowX)) { clipped = true; break; } p = p.parentElement; }
    const name = el.tagName.toLowerCase() + (el.id ? `#${el.id}` : "") + (el.className && typeof el.className === "string" ? `.${el.className.split(" ")[0]}` : "");
    if (!clipped && r.right > w + 1) bad.push(`${name} +${Math.round(r.right - w)}px`);
  }
  return { page: document.documentElement.scrollWidth - w, bad: bad.slice(0, 6) };
});
const bg = (page) => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); const id = new URL(sw.url()).host;
  const ctl = await ctx.newPage(); await ctl.goto(`chrome-extension://${id}/options.html`);
  const viaPage = (m) => ctl.evaluate((x) => chrome.runtime.sendMessage(x), m);
  for (const p of ctx.pages()) if (p.url().includes("/welcome.html")) await p.close();

  console.log("worst-case data");
  const names = [
    "Aleksandra Wiśniewska-Kowalczyk — quarterly review for northwind-industries-holdings (final final v3, do not close)",
    "తెలుగు పరీక్ష ప్రణాళిక — గ్రూప్ 2 సిలబస్ మరియు పాత ప్రశ్నపత్రాలు",
    "🎄🎁 Christmas gifts for the whole family 👨‍👩‍👧‍👦",
    "Jo",
  ];
  const tabs = [];
  for (const [i, n] of names.entries()) {
    for (const p of tabs.splice(0)) await p.close();
    const count = i === 3 ? 1 : 6;
    for (let t = 0; t < count; t++) { const p = await ctx.newPage(); await p.goto(`${base}/${encodeURIComponent(t === 0 ? "https://bartholomew.fitzgerald@northwind-industries-holdings.example.com/a/very/long/path/that/never/ends?utm_source=newsletter&utm_medium=email" : `Page ${t} ${n}`)}`); tabs.push(p); }
    const r = await viaPage({ type: "save", name: n }); check(r.ok, `saved "${n.slice(0, 30)}…"`);
  }
  for (let i = 0; i < 36; i++) await viaPage({ type: "save", name: `Session ${i + 1}` });
  check((await viaPage({ type: "list" })).sessions.length >= 40, "40 saved sessions in the list");

  {   // v2.9 picture check: the popup draws 12 saved sessions and offers the rest, and no icon box is left empty
    const pg = await ctx.newPage(); await pg.setViewportSize({ width: 390, height: 844 }); await pg.goto(`chrome-extension://${id}/popup.html`);
    await pg.waitForSelector("#list:not([aria-busy]) .more-row", { timeout: 15000 }).catch(() => {});
    const kept = await pg.$$eval("#list > li.sess", (l) => l.length - l.filter((x) => /^Auto ·/.test(x.querySelector(".sub")?.textContent ?? "")).length);
    check(kept === 12, `popup: 12 saved sessions drawn, automatic snapshots folded apart (${kept})`);
    check(/Show all \d+ sessions/.test(await pg.textContent("#list .more-row")), "popup: a Show all button for the rest");
    const empty = await pg.$$eval("#list .icons", (b) => b.filter((x) => !x.textContent.trim() && !x.querySelector("img")).length);
    check(empty === 0, `popup: every icon box shows a letter or an icon (${empty} empty)`);
    await pg.click("#list .more-row button");
    check((await pg.$$eval("#list > li.sess", (l) => l.length)) >= 40, "popup: Show all draws every session");
    await pg.close();
  }
  for (const scheme of ["light", "dark"]) {
    for (const [w, h] of [[360, 640], [390, 844]]) {
      const pages = [["popup", "popup.html"], ["settings", "options.html"], ["welcome", "welcome.html"], ["thanks", "thanks.html"], ["feedback", "feedback.html"]];
      for (const [label, file] of pages) {
        const pg = await ctx.newPage(); await pg.emulateMedia({ colorScheme: scheme }); await pg.setViewportSize({ width: w, height: h });
        await pg.goto(`chrome-extension://${id}/${file}`); await pg.waitForTimeout(900);
        const o = await overflow(pg);
        check(o.page <= 1 && o.bad.length === 0, `${label} ${w}px ${scheme}: nothing sticks out${o.bad.length ? ` (${o.bad.join(", ")})` : ""}`);
        const b = await bg(pg); const rgb = (b.match(/\d+/g) ?? []).map(Number); const light = b === "rgba(0, 0, 0, 0)" || (rgb.length >= 3 && rgb[0] + rgb[1] + rgb[2] > 600);
        check(light, `${label} ${w}px ${scheme}: stays white (${b})`);
        if (w === 390) await pg.screenshot({ path: path.join(out, `phone-${label}-${scheme}.png`), fullPage: label !== "settings" });
        if (w === 390 && label === "settings") await pg.screenshot({ path: path.join(out, `phone-${label}-${scheme}-full.png`), fullPage: true });
        await pg.close();
      }
    }
  }
} catch (e) { console.log(e); failed = true; }
finally { await ctx.close(); server.close(); }
if (failed) { console.log("phone e2e: FAILED"); process.exit(1); }
console.log("phone e2e: all good");
