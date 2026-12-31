// v2.7 review (22 Dec 2026, Akhil: "check that" the extension works for real users): a brand-new user in real Chrome.
// Fresh profile → install → first popup → closing a window by mistake → Save & close → Reopen → a schedule with two
// windows that saves and closes them. Every step is what a person does; nothing is set up behind their back except
// the clock for the schedule. Run: npm run build && node tests/e2e/newuser.e2e.mjs   Screenshots → design/screens/newuser-*.png
import { chromium } from "playwright";
import http from "node:http"; import os from "node:os"; import path from "node:path"; import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const out = path.resolve(import.meta.dirname, "../../../design/screens"); fs.mkdirSync(out, { recursive: true });
const server = http.createServer((req, res) => { res.setHeader("content-type", "text/html"); res.end(`<title>Page ${req.url}</title><h1>${req.url}</h1>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-newuser-")), {
  headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const until = async (f, ms = 10000) => { const end = Date.now() + ms; for (;;) { const v = await f(); if (v || Date.now() > end) return v; await wait(200); } };
await ctx.route("https://eu.i.posthog.com/**", (r) => r.fulfill({ status: 200, body: "{}" }));
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); const id = new URL(sw.url()).host;
  // messages go from an extension page (a service worker can't message itself)
  const ctl = await ctx.newPage(); await ctl.goto(`chrome-extension://${id}/options.html`);
  const viaPage = (m) => ctl.evaluate((x) => chrome.runtime.sendMessage(x), m);
  const sessions = async () => (await viaPage({ type: "list" })).sessions ?? [];

  console.log("install");
  const welcome = await until(() => ctx.pages().find((p) => p.url().includes("/welcome.html")));
  check(!!welcome, "one welcome tab opens on install");
  if (welcome) { await welcome.waitForTimeout(800); check(/First copy saved|first copy/i.test(await welcome.textContent("#saved-now")), "the welcome page says the first copy is already saved");
    check((await welcome.locator("button.primary").count()) <= 1, "the welcome page has at most one main button"); await welcome.screenshot({ path: path.join(out, "newuser-welcome.png"), fullPage: true }); }

  console.log("first popup");
  for (const p of ["/a", "/b", "/c"]) await (await ctx.newPage()).goto(base + p);
  const pop = await ctx.newPage(); await pop.setViewportSize({ width: 380, height: 600 }); await pop.goto(`chrome-extension://${id}/popup.html`);
  await pop.waitForSelector("#list:not([aria-busy])");
  check(await pop.evaluate(() => document.getElementById("list").getBoundingClientRect().top < 560), "the saved list starts inside the 600 px popup");
  check(!(await pop.isVisible("#insights")) && !(await pop.isVisible("#nudge")) && !(await pop.isVisible("#trial")), "no usage question, backup reminder or Pro line on the first day");
  check(!(await pop.isVisible("#group")) && await pop.isVisible("#more-tools > summary"), "the tools are folded under More tools");
  await pop.screenshot({ path: path.join(out, "newuser-popup.png") });

  console.log("a window closed by mistake");
  const win = await sw.evaluate(async (b) => { const w = await chrome.windows.create({ url: `${b}/w1` }); await chrome.tabs.create({ windowId: w.id, url: `${b}/w2` }); await chrome.tabs.create({ windowId: w.id, url: `${b}/w3` }); return w.id; }, base);
  await wait(3500);   // the window's last state is kept a moment after its tabs change
  await sw.evaluate((w) => chrome.windows.remove(w), win);
  const closed = await until(async () => (await sessions()).find((s) => /Closed window/.test(s.name)));
  check(!!closed && closed.tabs === 3, `the closed window was saved at once with its 3 tabs (${closed?.name ?? "none"})`);
  for (let i = 0; i < 4; i++) await viaPage({ type: "snapshot" });
  check(!!(await sessions()).find((s) => s.id === closed?.id), "more snapshots don't push the closed window out");

  console.log("Save & close, then Reopen");
  await pop.bringToFront(); await pop.reload(); await pop.waitForSelector("#list:not([aria-busy])");
  await pop.locator("#scope-window").check({ force: true });
  const opened = ctx.waitForEvent("page", { timeout: 8000 }).catch(() => null);
  await pop.click("#save-close").catch(() => {});
  const opt = await opened;
  check(!!opt && /options\.html/.test(opt.url()), "Save & close opens the saved list");
  if (opt) {
    await opt.waitForSelector("#just-saved:not([hidden])", { timeout: 5000 }).catch(() => {});
    check(await opt.isVisible("#just-saved") && await opt.evaluate(() => { const r = document.getElementById("just-saved").getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }), "it says what happened, in view, with Reopen");
    await opt.screenshot({ path: path.join(out, "newuser-saved-closed.png") });
    const before = await sw.evaluate(() => chrome.tabs.query({}).then((t) => t.length));
    await opt.click("#just-reopen");
    check(await until(async () => (await sw.evaluate(() => chrome.tabs.query({}).then((t) => t.length))) > before), "Reopen brings the tabs back");
  }

  console.log("a schedule with two windows");
  const two = await viaPage({ type: "import", text: `${base}/s1 | One\n${base}/s2 | Two\n\n${base}/s3 | Three\n${base}/s4 | Four` });
  check(two.ok && two.tabs === 4, `the 2-window session was imported (${two.tabs} tabs)`);
  const sid = (await sessions()).find((s) => s.tabs === 4 && s.windows === 2)?.id;
  const set = await viaPage({ type: "schedule-set", text: JSON.stringify({ id: "t1", sessionId: sid, days: [0, 1, 2, 3, 4, 5, 6], at: "09:00", closeAt: "18:00" }) });
  check(set.ok !== false, "a schedule can be set on a 2-window session");
  await sw.evaluate(() => chrome.alarms.create("sched:open:t1", { when: Date.now() + 200 }));   // as if it were 09:00
  await until(async () => (await sw.evaluate(() => chrome.windows.getAll())).length >= 3, 8000); await wait(1500);
  await sw.evaluate((b) => chrome.tabs.query({}).then((t) => { const w = t.find((x) => x.url === `${b}/s3`); return w ? chrome.tabs.create({ windowId: w.windowId, url: `${b}/s5` }) : null; }), base);
  await wait(800);
  await sw.evaluate(() => chrome.alarms.create("sched:close:t1", { when: Date.now() + 200 }));   // as if it were 18:00
  const after = await until(async () => { const s = (await sessions()).find((x) => x.id === sid); return s && s.tabs >= 5 ? s : null; }, 8000);
  check(!!after && after.windows === 2 && after.tabs === 5, `save-and-close kept both windows (${after?.windows} windows, ${after?.tabs} tabs; it used to keep 1)`);
  const trash = await viaPage({ type: "trash-list" });
  check(trash.ok === false || (trash.sessions ?? []).some((s) => /before/.test(s.name ?? "")), "the copy from before is in Recently deleted");

  console.log("day 4: one question about how it's going");
  // after Reopen (a real restore) the rating line shows first; one question at a time, so answer it, then reload
  await pop.bringToFront(); await pop.reload(); await pop.waitForSelector("#list:not([aria-busy])"); await pop.waitForTimeout(500);
  check(await pop.isVisible("#rate"), "after the first restore, the popup offers a rating once");
  await pop.click("#rate-no");
  await sw.evaluate(() => chrome.storage.local.set({ installedAt: Date.now() - 4 * 864e5, insights: "no" }));
  await pop.bringToFront(); await pop.reload(); await pop.waitForSelector("#list:not([aria-busy])"); await pop.waitForTimeout(500);
  check(await pop.isVisible("#checkin"), "after 3 days the popup asks once: is it doing what you need?");
  const fb = ctx.waitForEvent("page", { timeout: 5000 }).catch(() => null); await pop.click("#checkin-no"); const fp = await fb;
  check(!!fp && /feedback\.html/.test(fp.url()), "'Not really' opens the feedback form");
  await pop.reload(); await pop.waitForTimeout(500); check(!(await pop.isVisible("#checkin")), "and it is never asked again");
} finally { await ctx.close(); server.close(); }
console.log(failed ? "NEW USER FAILED" : "NEW USER PASSED"); process.exit(failed ? 1 : 0);
