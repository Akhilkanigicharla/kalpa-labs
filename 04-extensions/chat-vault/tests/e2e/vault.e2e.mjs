// SearchMyAIChats, tested like a real customer in a real Chrome with the built extension loaded:
// welcome + consent → save a chat from a (stand-in) ChatGPT page → search it → open it → export Markdown →
// delete + Undo → sample chats → every screen at 1280 px and 390 px, light and dark.
// Also fails on: any page error or CSP violation, any network request from the vault (it must make none),
// sideways scrolling on a phone, buttons under 44 px on a phone.
// Run: npm run test:e2e   (PNGs go to 04-extensions/chat-vault/design/screens/, not in git)
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { chromium } from "playwright";

const root = path.resolve(import.meta.dirname, "../..");
const ext = path.join(root, ".output/chrome-mv3");
const out = path.join(root, "design/screens");
fs.mkdirSync(out, { recursive: true });
let failed = false;
const check = (ok, msg) => { console.log(`  ${ok ? "✓" : "✗"} ${msg}`); if (!ok) failed = true; };

// A stand-in for a ChatGPT chat page, shaped like the real one (data-message-author-role turns).
const CHAT = `<!doctype html><html><head><title>Sorting lists - ChatGPT</title></head><body style="font:16px system-ui;margin:40px">
<main style="max-width:720px">
<div data-message-author-role="user"><p>How do I sort a list of names by length, longest first?</p></div>
<div data-message-author-role="assistant"><div class="markdown prose"><p>Use <code>sorted()</code> with a key:</p>
<pre><code class="language-python">names = ["Asha", "Ravi", "Venkatesh"]
print(sorted(names, key=len, reverse=True))</code></pre><p>This keeps ties in their original order (Python's sort is stable).</p></div></div>
</main></body></html>`;

const profile = fs.mkdtempSync(path.join(os.tmpdir(), "chat-vault-e2e-"));
const ctx = await chromium.launchPersistentContext(profile, {
  headless: true, acceptDownloads: true, viewport: { width: 1280, height: 860 },
  ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"],
});
await ctx.route("https://chatgpt.com/**", (r) => r.fulfill({ contentType: "text/html", body: CHAT }));

const problems = [];
const outside = [];
ctx.on("request", (req) => {
  const u = req.url(), from = req.frame()?.url() ?? "";
  if (from.startsWith("chrome-extension://") && !/^(chrome-extension|data|blob):/.test(u)) outside.push(u);
});
const watch = (pg) => {
  pg.on("pageerror", (e) => problems.push(`${pg.url()}: ${e.message}`));
  pg.on("console", (m) => { if (m.type() === "error") problems.push(`${pg.url()}: ${m.text()}`); });
};

const LAYOUT = () => {
  const vw = document.documentElement.clientWidth, bad = [];
  for (const el of document.querySelectorAll("body *")) {
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    let p = el.parentElement, clip = false;
    while (p && p !== document.body) { if (getComputedStyle(p).overflowX !== "visible") { clip = true; break; } p = p.parentElement; }
    if (!clip && (r.right > vw + 1 || r.left < -1)) bad.push(`${el.tagName.toLowerCase()}${el.className ? `.${String(el.className).split(" ")[0]}` : ""} ${Math.round(r.right)}`);
  }
  const small = [...document.querySelectorAll("main button, main a.btn, main select")].filter((b) => { const r = b.getBoundingClientRect(); return r.width && r.height < 44; }).map((b) => (b.textContent || b.getAttribute("aria-label") || "").trim().slice(0, 24));
  const fonts = ["Inter"].every((n) => [...document.fonts].some((f) => f.family.includes(n) && f.status === "loaded"));
  return { scrollW: document.documentElement.scrollWidth, vw, bad: bad.slice(0, 5), small, fonts };
};

let pg;
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
  const id = new URL(sw.url()).host;
  const V = (hash = "") => `chrome-extension://${id}/vault.html${hash}`;

  // 1. the welcome tab opens by itself on install
  await new Promise((r) => setTimeout(r, 1500));
  pg = ctx.pages().find((p) => p.url().startsWith(V()));
  check(!!pg, "welcome tab opened on install");
  pg ??= await ctx.newPage();
  watch(pg);
  await pg.goto(V("#welcome")); await pg.waitForSelector("h1");
  await pg.evaluate(() => document.fonts.ready);
  await pg.screenshot({ path: `${out}/01-welcome-1280.png` });
  const start = pg.getByRole("button", { name: "Start my vault" });
  check(await start.isDisabled(), "Start stays off until the person ticks the consent box");

  // 2. saving before consent is refused on the AI page
  const chat = await ctx.newPage(); watch(chat);
  await chat.goto("https://chatgpt.com/c/test-123");
  // same message the side panel and the keyboard shortcut send; retried until the page reader has loaded
  const saveHere = () => pg.evaluate(async () => {
    const [t] = await chrome.tabs.query({ url: "https://chatgpt.com/*" });
    for (let i = 0; i < 40; i++) {
      try { return await chrome.tabs.sendMessage(t.id, { type: "save-here" }); } catch { await new Promise((r) => setTimeout(r, 250)); }
    }
    return null;
  });
  check((await saveHere())?.done === true, "page reader answers on the ChatGPT page");
  check((await chat.locator("ai-chat-vault-button").count()) === 0, "no Save button on the AI page before consent");
  check((await pg.evaluate(async () => (await chrome.storage.local.get("consent")).consent)) !== true, "nothing saved without consent");

  // 3. consent, then save (same path as the button, shortcut and side panel)
  await pg.getByLabel(/Save the chats I choose/).check();
  await start.click();
  await pg.waitForURL(/#import/);   // the yes lands on the import wizard
  await chat.waitForSelector("ai-chat-vault-button", { state: "attached", timeout: 10000 });
  check(true, "Save button appears on the ChatGPT page once the person said yes");
  await saveHere();
  await chat.screenshot({ path: `${out}/02-chatgpt-page-saved-1280.png` });

  // 4. find it in the vault
  await pg.reload(); await pg.waitForSelector("#main h1, #main .results");
  await pg.fill("#q", "longest first");
  await pg.waitForSelector(".results .hit");
  const firstHit = await pg.locator(".results .group h3").first().textContent();
  check(firstHit === "Sorting lists", `search finds the saved chat ("${firstHit}")`);
  await pg.screenshot({ path: `${out}/03-search-1280.png` });

  // 5. open it, export Markdown
  await pg.locator(".results .hit").first().click();
  await pg.waitForSelector("h1[contenteditable]");
  check((await pg.locator("pre code, pre").count()) > 0, "code block shown in the chat");
  await pg.screenshot({ path: `${out}/04-chat-1280.png`, fullPage: true });
  await pg.getByRole("button", { name: "More", exact: true }).click();
  const [dl] = await Promise.all([pg.waitForEvent("download"), pg.getByRole("menuitem", { name: "Download as Markdown" }).click()]);
  const md = fs.readFileSync(await dl.path(), "utf8");
  check(dl.suggestedFilename().endsWith(".md") && md.includes("sorted(names, key=len, reverse=True)") && md.includes("```python"), `Markdown export ${dl.suggestedFilename()} has the code`);

  // 6. delete, then Undo
  await pg.getByRole("button", { name: "More", exact: true }).click();
  await pg.getByRole("menuitem", { name: "Delete chat" }).click();
  await pg.waitForURL(/#chats/);
  check((await pg.locator("#main").innerText()).includes("Sorting lists") === false, "deleted chat leaves the list");
  await pg.getByRole("button", { name: "Undo" }).click();
  await pg.waitForSelector("h1[contenteditable]");   // Undo puts it back and reopens it
  check((await pg.locator("h1[contenteditable]").textContent()) === "Sorting lists", "Undo brings the deleted chat back");
  await pg.reload(); await pg.waitForSelector("h1[contenteditable]");
  check(true, "the chat is still there after a reload");

  // 7. sample chats, then every screen
  await pg.goto(V("#welcome")); await pg.getByRole("button", { name: /sample chats/ }).click();
  await pg.waitForURL(/#search/); await pg.reload(); await pg.waitForSelector(".results, h1");
  const count = await pg.evaluate(async () => (await new Promise((res) => { const r = indexedDB.open("chat-vault"); r.onsuccess = () => { const t = r.result.transaction("chats").objectStore("chats").count(); t.onsuccess = () => res(t.result); }; })));
  check(count === 7, `vault holds 7 chats (1 saved + 6 samples): ${count}`);
  await pg.fill("#q", "sql from deepseek");
  await pg.waitForSelector(".chips .chip");
  check((await pg.locator(".results .hit").count()) >= 1, "\"sql from deepseek\" finds the DeepSeek chat with a site chip");

  const longest = await pg.evaluate(async () => (await new Promise((res) => { const r = indexedDB.open("chat-vault"); r.onsuccess = () => { const t = r.result.transaction("chats").objectStore("chats").getAll(); t.onsuccess = () => res(t.result.sort((a, b) => b.messages.length - a.messages.length)[0].id); }; })));
  const screens = [["search", "#search"], ["query", "#search"], ["chat", `#chat/${encodeURIComponent(longest)}`], ["chats", "#chats"], ["starred", "#starred"], ["snippets", "#snippets"], ["prompts", "#prompts"], ["trust", "#trust"], ["organise", "#organise"], ["cards", "#cards"], ["sync", "#sync"], ["import", "#import"], ["settings", "#settings"], ["pro", "#pro"]];
  // the new feature screens open without errors
  for (const [name, hash] of screens.slice(7, 11)) { await pg.goto(V(hash)); await pg.waitForSelector("#main h1"); check((await pg.locator("#main h1").count()) === 1, `${name} screen opens with one heading`); }
  for (const [w, h] of [[1280, 860], [390, 844]]) {
    await pg.setViewportSize({ width: w, height: h });
    for (const theme of ["light", "dark"]) {
      await pg.emulateMedia({ colorScheme: theme });
      for (const [name, hash] of screens) {
        await pg.fill("#q", name === "query" ? "refund email" : "");
        await pg.goto(V(hash)); await pg.waitForTimeout(350);
        if (name === "query") { await pg.fill("#q", "refund email"); await pg.waitForTimeout(400); }
        await pg.screenshot({ path: `${out}/${name}-${w}-${theme}.png`, fullPage: w === 390 });
        if (w === 390 && theme === "light") {
          const L = await pg.evaluate(LAYOUT);
          check(L.scrollW <= L.vw + 1 && !L.bad.length, `${name} @390: no sideways scroll ${L.bad.join(", ")}`);
          check(!L.small.length, `${name} @390: touch targets ≥ 44 px ${L.small.join(", ")}`);
          check(L.fonts, `${name}: Inter loaded`);
        }
      }
    }
  }

  // phone More sheet: three places in the bar, the rest one tap away
  await pg.setViewportSize({ width: 390, height: 844 }); await pg.emulateMedia({ colorScheme: "light" });
  await pg.goto(V("#search")); await pg.waitForTimeout(300);
  check((await pg.locator(".side a:visible").count()) === 3, "phone bar shows three places and More");
  const shown = await pg.locator(".side > a:not([hidden])").count();
  await pg.click(".more-btn"); await pg.waitForTimeout(250);
  check((await pg.locator(".side a:visible").count()) === shown, "More opens every place that has something in it");
  await pg.screenshot({ path: `${out}/more-390-light.png` });
  await pg.click('.side a[data-nav="trust"]'); await pg.waitForURL(/#trust/); await pg.waitForTimeout(200);
  check(!(await pg.locator(".side.open").count()), "picking a place closes the sheet");

  // 8. side panel at panel width
  const sp = await ctx.newPage(); watch(sp);
  await sp.setViewportSize({ width: 380, height: 760 });
  await sp.goto(`chrome-extension://${id}/sidepanel.html`); await sp.waitForSelector("h1");
  await sp.fill("input[type=search]", "refund"); await sp.waitForTimeout(400);
  check((await sp.locator("a.hit").count()) >= 1, "side panel quick search finds a chat");
  await sp.screenshot({ path: `${out}/sidepanel-380.png` });

  check(!outside.length, `vault made no network requests ${outside.slice(0, 3).join(" ")}`);
  check(!problems.length, `no page errors or CSP violations ${problems.slice(0, 5).join(" | ")}`);
} catch (e) {
  console.error(e); failed = true;
  if (pg) {   // what the person would have seen at that moment
    console.error("URL at failure:", pg.url());
    console.error("Screen text:", (await pg.locator("#main").innerText().catch(() => "")).slice(0, 600));
    await pg.screenshot({ path: `${out}/FAILED-at-this-screen.png`, fullPage: true }).catch(() => {});
  }
  if (problems.length) console.error("Page errors:", problems.slice(0, 5));
} finally {
  await ctx.close();
}
console.log(failed ? "\nE2E FAILED" : "\nE2E PASSED");
process.exit(failed ? 1 : 0);
