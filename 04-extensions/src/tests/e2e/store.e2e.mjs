// E10 store assets from the REAL built extension: raw screens (store/raw/, also used by the site) and the
// Chrome Web Store images (store/): 1280×800 screenshots (light + dark), 440×280 small promo tile, 1400×560 marquee.
// Run: npm run test:store
import { chromium } from "playwright";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";
import http from "node:http";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const store = path.resolve(import.meta.dirname, "../../../store");
const raw = path.join(store, "raw");
fs.mkdirSync(raw, { recursive: true });
const titles = { "/plan": "Q4 plan — Docs", "/budget": "Budget 2027 — Sheets", "/notes": "Meeting notes", "/flights": "Flights to Goa", "/recipes": "Dal makhani recipe" };
const server = http.createServer((req, res) => { res.setHeader("content-type", "text/html"); res.end(`<title>${titles[req.url] || req.url}</title><h1>${req.url}</h1>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-store-"));
const ctx = await chromium.launchPersistentContext(profile, {
  headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"],
});
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false;
const check = (ok, msg) => { console.log(`  ${ok ? "✓" : "✗"} ${msg}`); if (!ok) failed = true; };
const png = (f) => `data:image/png;base64,${fs.readFileSync(f).toString("base64")}`;

try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
  const id = new URL(sw.url()).host;
  const pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`);
  const msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
  const onetab = ["Research", "Shopping", "Reading"].map((g, i) => Array.from({ length: 5 + i * 4 }, (_, j) => `https://example.com/${g.toLowerCase()}/${j} | ${g} — page ${j + 1}`).join("\n")).join("\n\n");
  await msg({ type: "import", text: onetab });
  const open = []; for (const p of Object.keys(titles)) { const t = await ctx.newPage(); await t.goto(base + p); open.push(t); }
  const kept = await msg({ type: "save", name: "Before the Chrome update" });
  // v2.4: a note and tags, as a real user keeps them (store shot 4)
  await msg({ type: "note-set", id: kept.session.id, text: "Client deck: send the final version on Friday.", name: "work, client" });
  await msg({ type: "snapshot" });
  for (const t of open) await t.close();

  for (const scheme of ["light", "dark"]) {
    await pg.emulateMedia({ colorScheme: scheme });
    await pg.setViewportSize({ width: 380, height: 780 }); await pg.goto(`chrome-extension://${id}/popup.html`);
    await pg.waitForSelector("#list li"); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(300);
    // v0.4: the store shot shows a session opened, with its tabs, groups and site icons
    await pg.locator(".sess", { hasText: "Imported from OneTab" }).locator(".sess-toggle").click(); await pg.mouse.move(2, 2); await pg.waitForTimeout(1200);   // pointer off the row, the tap ripple fades first
    await pg.screenshot({ path: path.join(raw, `popup-${scheme}.png`) });
    // v2.7: the share panel on that session (WhatsApp, Telegram, email, QR, link)
    await pg.locator(".sess", { hasText: "Imported from OneTab" }).locator(".act", { hasText: /^Share$/ }).first().click(); await pg.mouse.move(2, 2); await pg.waitForTimeout(1200);
    await pg.screenshot({ path: path.join(raw, `popup-share-${scheme}.png`) });
    await pg.setViewportSize({ width: 820, height: 1000 }); await pg.goto(`chrome-extension://${id}/options.html#import`);
    await pg.waitForSelector("#importText"); await pg.fill("#importText", "https://example.com/reading/1 | Reading — page 1\nhttps://example.com/reading/2 | Reading — page 2");
    await pg.evaluate(() => { document.fonts.ready; document.activeElement?.blur(); }); await pg.waitForTimeout(500);
    await pg.locator("#import").screenshot({ path: path.join(raw, `popup-import-${scheme}.png`) });
    await pg.setViewportSize({ width: 820, height: 1000 }); await pg.goto(`chrome-extension://${id}/options.html`);
    await pg.waitForSelector("#list li"); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(300);
    await pg.screenshot({ path: path.join(raw, `options-${scheme}.png`) });
    // v2.4: notes and tags: the #work chip pressed, so the list shows only that session with its note
    await pg.locator(".tag-chip", { hasText: "#work" }).first().click(); await pg.mouse.move(2, 2); await pg.waitForTimeout(1200);
    await pg.screenshot({ path: path.join(raw, `options-notes-${scheme}.png`) });
  }

  // composed listing images: headline on the left, the real screen on the right (v2.6 Lantern: warm paper, plum; IBM Plex Sans since 23 Dec 2026, the Kalpa UI face)
  const comp = await ctx.newPage();
  const kui = path.resolve(import.meta.dirname, "../../assets/kui");
  const woff2 = (f) => `data:font/woff2;base64,${fs.readFileSync(path.join(kui, f)).toString("base64")}`;
  const lantern = `@font-face{font-family:"IBM Plex Sans";font-weight:100 700;src:url(${woff2("IBMPlexSans-latin.woff2")})}
    :root{--bg:#FAFAF8;--fg:#2A2024;--muted:#5E5258;--rule:#E5E5E1;--accent:#7A3F5E;--accent-fg:#FFF8F0;--gold:#B8892B}
    [data-theme=dark]{--bg:#1A1417;--fg:#F3EBE4;--muted:#C2B4B9;--rule:#3A2F35;--accent:#E3A6C4;--accent-fg:#2A1020;--gold:#E2B95A}`;
  const frame = (w, h, scheme, body) => `<!doctype html><html data-theme="${scheme}"><style>${lantern}
    *{box-sizing:border-box}html,body{margin:0;width:${w}px;height:${h}px;overflow:hidden}
    body{background:var(--bg);color:var(--fg);font:400 22px/1.45 "IBM Plex Sans",sans-serif;display:flex;align-items:center;gap:56px;padding:0 64px;position:relative}
    .dots{position:absolute;left:64px;right:64px;top:32px;height:3px;background:radial-gradient(circle at 3px 1.5px,var(--gold) 1.2px,transparent 1.6px) 0 0/7px 3px}
    h1{font:600 54px/1.08 "IBM Plex Sans",sans-serif;letter-spacing:-.02em;margin:0 0 20px}.t{flex:1}.t p{color:var(--muted);margin:0 0 8px}
    .shot{border-radius:16px;border:1px solid var(--rule);box-shadow:0 24px 48px -24px rgb(42 32 36 / .35)}
    .brand{display:flex;gap:12px;align-items:center;font:600 24px "IBM Plex Sans",sans-serif;color:var(--accent);margin-bottom:24px}.brand img{width:40px;border-radius:10px}</style><body><div class="dots"></div>${body}</body></html>`;
  const icon = png(path.resolve(import.meta.dirname, "../../public/icon/128.png"));
  const slides = [
    ["1-save", "Every tab, saved in one click.", ["All windows, pinned tabs and tab groups.", "Open one tab or the whole session.", "Save & close frees memory."], "popup", 700],
    ["2-proof", "Saved every 5 minutes, by itself.", ["Automatic snapshots on your computer.", "The newest one, right at the top."], "options", 660],
    ["3-import", "Move in from any tab saver.", ["OneTab, Session Buddy, Toby, Arc or bookmarks.", "Preview first, then import."], "popup-import", 520],
    ["4-share", "Share a whole tab group in one tap.", ["WhatsApp, Telegram, email, a QR code or a link.", "Your friend opens every tab. No account."], "popup-share", 700],
    ["5-private", "Your tabs stay on your computer.", ["No account. Nothing is sent unless you say yes.", "A backup file you own, any time."], "options", 660],
  ];
  for (const scheme of ["light", "dark"]) {
    for (const [name, h, lines, screen, height] of slides) {
      const img = png(path.join(raw, `${screen}-${scheme}.png`));
      await comp.setViewportSize({ width: 1280, height: 800 });
      await comp.setContent(frame(1280, 800, scheme, `<div class="t"><div class="brand"><img src="${icon}">Tab Lifeboat</div><h1>${h}</h1>${lines.map((l) => `<p>${l}</p>`).join("")}</div>
        <img class="shot" src="${img}" style="${screen === "popup-import" ? "width:600px;height:auto" : `height:${height}px`};${screen.startsWith("options") ? "width:600px;object-fit:cover;object-position:center top" : ""}">`));
      await comp.evaluate(() => document.fonts.ready);
      await comp.screenshot({ path: path.join(store, `screenshot-${name}-${scheme}.png`) });
    }
  }
  await comp.setViewportSize({ width: 440, height: 280 });
  await comp.setContent(frame(440, 280, "light", `<div class="t" style="text-align:center"><img src="${icon}" style="width:72px"><h1 style="font-size:40px;margin:8px 0 6px">Tab Lifeboat</h1><p style="font-size:18px">Your tabs, backed up automatically.</p></div>`));
  await comp.evaluate(() => document.fonts.ready); await comp.screenshot({ path: path.join(store, "promo-small-440x280.png") });
  await comp.setViewportSize({ width: 1400, height: 560 });
  await comp.setContent(frame(1400, 560, "dark", `<div class="t"><div class="brand"><img src="${icon}">Tab Lifeboat</div><h1>Your tabs, backed up automatically.</h1><p>Save all tabs and groups in one click. Snapshots on your computer. We never see them.</p></div>
    <img class="shot" src="${png(path.join(raw, "popup-dark.png"))}" style="height:480px">`));
  await comp.evaluate(() => document.fonts.ready); await comp.screenshot({ path: path.join(store, "promo-marquee-1400x560.png") });

  const { execFileSync } = await import("node:child_process");
  for (const f of fs.readdirSync(store).filter((f) => f.endsWith(".png"))) {
    const [w, h] = execFileSync("python3", ["-c", `from PIL import Image;print(*Image.open("${path.join(store, f)}").size)`]).toString().trim().split(" ").map(Number);
    const want = f.startsWith("screenshot") ? [1280, 800] : f.includes("440x280") ? [440, 280] : [1400, 560];
    check(w === want[0] && h === want[1], `${f} is ${w}×${h}`);
  }
} finally { await ctx.close(); server.close(); }
console.log(failed ? "STORE ASSETS FAILED" : `STORE ASSETS PASSED → ${store}`); process.exit(failed ? 1 : 0);
