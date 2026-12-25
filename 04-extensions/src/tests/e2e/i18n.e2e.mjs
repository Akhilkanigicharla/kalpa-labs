// v0.6 languages: walks every screen in Romanian the way a user would and fails if any English text is left
// (session names, page titles and addresses are user content and stay as they are).
// Run: npm run build && node tests/e2e/i18n.e2e.mjs        LIST=1 prints the untranslated strings as JSON.
import { chromium } from "playwright";
import os from "node:os"; import path from "node:path"; import fs from "node:fs";
const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const out = path.resolve(import.meta.dirname, "../../../design/screens"); fs.mkdirSync(out, { recursive: true });
const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-i18n-")), { headless: true, channel: "chromium",
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const all = new Set();
const L = process.env.LANG_CODE || "ro"; const SAVE = { ro: "Salvează", es: "Guardar", de: "speichern", fr: "Enregistrer", pt: "Salvar", hi: "सेव", ja: "保存", ru: "Сохранить", id: "Simpan", it: "Salva", tr: "kaydet", pl: "Zapisz" }[L];
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); const id = new URL(sw.url()).host;
  await ctx.route("https://eu.i.posthog.com/**", (r) => r.fulfill({ status: 200, body: "{}" }));
  const pg = await ctx.newPage(); await pg.setViewportSize({ width: 390, height: 900 }); await pg.goto(`chrome-extension://${id}/popup.html`);
  const msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
  await pg.evaluate((l) => chrome.storage.local.set({ lang: l }), L);
  await msg({ type: "import", text: Array.from({ length: 120 }, (_, i) => `https://example.com/p${i} | Page ${i}`).join("\n") + "\n\nhttps://example.org/x | Other" });
  const s1 = await msg({ type: "save", name: "My work" }); await msg({ type: "snapshot" });
  const s2 = await msg({ type: "save", name: "To delete" }); await msg({ type: "delete", id: s2.session.id });
  await pg.evaluate(() => chrome.storage.local.set({ banner: null }));
  const grab = async (p) => { for (const m of await p.evaluate(() => globalThis.__i18nMisses?.() ?? [])) all.add(m); };
  // popup: list, opened session, restore (ask + result), star, rename, copy, delete + undo, search, save, save msg, insights
  await pg.reload(); await pg.waitForSelector("#list:not([aria-busy]) .sess");
  check((await pg.getAttribute("html", "lang")) === L, `popup is marked lang=${L}`);
  check((await pg.textContent("#save")).includes(SAVE), `main button is translated: "${(await pg.textContent("#save")).trim()}"`);
  await pg.screenshot({ path: path.join(out, `popup-${L}.png`), fullPage: true });
  const big = pg.locator(".sess", { hasText: "Imported from OneTab" }).first(); await big.locator(".sess-toggle").click(); await big.locator(".tabs .tab").first().waitFor();
  check(/^(Page \d+|Other)$/.test((await big.locator(".tab-title").first().textContent()) || ""), "page titles are left exactly as saved");
  await big.locator(".open").click(); await pg.waitForTimeout(200);
  await pg.locator("#scope-selected").check({ force: true }); await pg.click("#save"); await pg.waitForTimeout(400);
  await pg.locator("#scope-window").check({ force: true }); await pg.click("#save"); await pg.waitForTimeout(500);
  await pg.fill("#find", "Page 11"); await pg.waitForTimeout(400); await pg.fill("#find", "zzzz"); await pg.waitForTimeout(400); await pg.fill("#find", "");
  await pg.waitForTimeout(800);
  const mine = pg.locator(".sess", { has: pg.locator(".meta strong", { hasText: /^My work$/ }) }).first();
  if ((await mine.locator(".sess-toggle").getAttribute("aria-expanded")) !== "true") await mine.locator(".sess-toggle").click();
  await mine.locator(".act").first().waitFor();
  for (const a of [1, 3]) { await pg.locator(".sess", { has: pg.locator(".meta strong", { hasText: /^My work$/ }) }).first().locator(".act").nth(a).click(); await pg.waitForTimeout(350); }
  await pg.locator(".sess", { has: pg.locator(".meta strong", { hasText: /^My work$/ }) }).first().locator(".act.danger").click(); await pg.waitForTimeout(300); await grab(pg);
  await pg.click("#toast-btn"); await pg.waitForTimeout(400);
  await pg.click("#insights-yes").catch(() => {}); await pg.waitForTimeout(400); await grab(pg);
  // v2.x (triple check 12 Dec 2026): every reply the tidy tools and spaces can show
  await pg.click("#more-tools > summary"); await pg.waitForTimeout(150);   // v2.7: the tools fold under "More tools"
  for (const sel of ["#group", "#rest"]) { await pg.click(sel); await pg.waitForTimeout(400); await grab(pg); }
  await pg.selectOption("#snooze", "hour"); await pg.waitForTimeout(400); await grab(pg);
  await pg.click("#space-add"); await pg.waitForTimeout(300); await grab(pg);
  await pg.fill("#space-name", "My work"); await pg.click("#space-add"); await pg.waitForTimeout(400); await grab(pg);
  check((await pg.locator(".meta strong", { hasText: /^My work$/ }).count()) === 1, "session names are left exactly as saved");
  // options: every section, editor, trash, import preview, exports, pro, prices, privacy
  await pg.setViewportSize({ width: 390, height: 1200 }); await pg.goto(`chrome-extension://${id}/options.html`); await pg.waitForSelector("#list .sess"); await pg.waitForTimeout(700);
  await pg.screenshot({ path: path.join(out, `options-${L}.png`), fullPage: true });
  await pg.fill("#importText", "https://a.example | A\nhttps://b.example | B"); await pg.waitForTimeout(500);
  await pg.fill("#importText", "nothing here"); await pg.waitForTimeout(500);
  await pg.locator(".sess", { hasText: "My work" }).first().locator(".sess-toggle").click(); await pg.waitForTimeout(300);
  await pg.locator(".act", { hasText: /Edit|Editează|Editar|bearbeiten|Modifier|संपादित|編集|Изменить|Modifica|düzenle|Edytuj/ }).first().click(); await pg.waitForTimeout(500);
  await pg.locator("#edit-tabs button").first().click().catch(() => {}); await pg.waitForTimeout(400);
  await pg.click("button.buy[data-bill=year]"); await pg.waitForTimeout(300);
  await pg.locator("#find").fill("Page 5"); await pg.waitForTimeout(500);
  await pg.locator("#trash button").first().click(); await pg.waitForTimeout(400);
  await pg.locator("details.what summary").click(); await pg.waitForTimeout(200); await grab(pg);
  // v2.3 note editor (open, save with tags, then the tag chips) and the welcome page
  { const ms = pg.locator(".sess", { has: pg.locator(".meta strong", { hasText: /^My work$/ }) }).first();
    if ((await ms.locator(".sess-toggle").getAttribute("aria-expanded")) !== "true") await ms.locator(".sess-toggle").click();
    await ms.locator(".act").nth(2).click(); await pg.waitForTimeout(300); await grab(pg);
    await ms.locator(".note-form input").fill("work"); await ms.locator(".note-form button[type=submit]").click(); await pg.waitForTimeout(600); await grab(pg); }
  for (const v of ["hour", "yesterday", "morning"]) { await pg.selectOption("#diff-since", v); await pg.waitForTimeout(400); await grab(pg); }
  await pg.selectOption("#rest-after", "15"); await pg.waitForTimeout(300); await pg.selectOption("#restore-mode", "never"); await pg.waitForTimeout(300); await grab(pg);
  await pg.goto(`chrome-extension://${id}/welcome.html`); await pg.waitForTimeout(900); await grab(pg);
  await pg.screenshot({ path: path.join(out, `welcome-${L}.png`), fullPage: true });
  // feedback: empty, bad email, sent
  await pg.setViewportSize({ width: 390, height: 900 }); await pg.goto(`chrome-extension://${id}/feedback.html`); await pg.waitForTimeout(500);
  await pg.screenshot({ path: path.join(out, `feedback-${L}.png`), fullPage: true });
  await pg.click("#send"); await pg.fill("#text", "Foarte bun"); await pg.fill("#email", "x"); await pg.click("#send"); await grab(pg);
  await pg.fill("#email", ""); await pg.click("label:has(input[value='5'])"); await pg.click("#send"); await pg.locator("#done").waitFor(); await pg.waitForTimeout(200); await grab(pg);
  const left = [...all].filter((s) => !/^(Feedback|Pro:|OneTab \d+|Tab Lifeboat|OneTab|PostHog|Pro|CSV|Markdown|Google Drive|My work|To delete|Other|Page \d+|example\.(com|org)|[A-Za-z]\.example|you@example\.com|Alt\+Shift\+Y|https?:\/\/\S+( \| \S+)?)$/.test(s) && !/^Imported from OneTab|^Auto snapshot \d|^Saved \d/.test(s));
  if (process.env.LIST) console.log(JSON.stringify(left, null, 1));
  check(left.length === 0, `no English left on any screen (${left.length} untranslated${left.length ? ": " + left.slice(0, 6).map((x) => JSON.stringify(x.slice(0, 50))).join(", ") : ""})`);
} finally { await ctx.close(); }
console.log(failed ? `I18N ${L} FAILED` : `I18N ${L} PASSED`); process.exit(failed ? 1 : 0);
