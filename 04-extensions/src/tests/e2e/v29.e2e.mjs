// v2.9 in real Chrome, as a buyer would: paste the payment ID, Pro turns on, a refund turns it off; and the spare copy
// brings saved sessions back after the browser empties the extension's database. Kalpa's server is faked inside the
// extension's own service worker (its fetch is replaced), so nothing reaches the internet and nothing is charged.
// Run: npm run build && node tests/e2e/v29.e2e.mjs   Screenshots → design/review/e2e/v29-*.png
import { chromium } from "playwright";
import http from "node:http"; import os from "node:os"; import path from "node:path"; import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const out = path.resolve(import.meta.dirname, "../../design/review/e2e"); fs.mkdirSync(out, { recursive: true });
const server = http.createServer((req, res) => { res.setHeader("content-type", "text/html"); res.end(`<title>Page ${req.url}</title><h1>${req.url}</h1>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-v29-"));
const ctx = await chromium.launchPersistentContext(path.join(tmp, "profile"), {
  headless: true, ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const until = async (f, ms = 10000) => { const end = Date.now() + ms; for (;;) { const v = await f(); if (v || Date.now() > end) return v; await wait(200); } };
await ctx.route("https://eu.i.posthog.com/**", (r) => r.fulfill({ status: 200, body: "{}" }));
const DAY = 864e5;
const PAYMENT_ID = ["pay", "TEST12345"].join("_");   // a made-up payment ID: nothing real is checked or charged
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); const id = new URL(sw.url()).host;
  // Kalpa's checkout server, faked: answers restore and the daily check. `refunded` flips the daily answer.
  const fakeServer = (refunded) => sw.evaluate(([refunded, DAY]) => {
    self.__calls ??= [];
    self.__realFetch ??= self.fetch.bind(self); const real = self.__realFetch;
    self.fetch = async (url, init) => {
      const u = String(url);
      if (!u.startsWith("https://kalpalabs.dpdns.org/apps/api/")) return real(url, init);
      const body = JSON.parse(init?.body ?? "{}"); self.__calls.push({ path: new URL(u).pathname, body });
      const json = (s, j) => new Response(JSON.stringify(j), { status: s, headers: { "content-type": "application/json" } });
      if (u.endsWith("/restore")) return body.unlocks === "tab-lifeboat" ? json(200, { unlock: { item: "tab-lifeboat", pid: body.payment_id, exp: Date.now() + 365 * DAY, sig: "b".repeat(64) } }) : json(409, { error: "not this app" });
      if (u.endsWith("/unlock")) return json(200, refunded ? { ok: false } : { ok: true });
      return json(404, {});
    };
  }, [refunded, DAY]);
  await fakeServer(false);
  const ctl = await ctx.newPage(); await ctl.setViewportSize({ width: 1280, height: 900 });
  await ctl.goto(`chrome-extension://${id}/options.html#pro`);
  const viaPage = (m) => ctl.evaluate((x) => chrome.runtime.sendMessage(x), m);
  for (const p of ctx.pages()) if (p.url().includes("/welcome.html")) await p.close();

  console.log("paying for Pro");
  check(/Already paid\? Enter your payment ID/.test(await ctl.textContent("#key-box summary")), "the Pro card asks for a payment ID, not a licence key");
  check(/Nothing renews by itself/.test(await ctl.textContent("#pro")), "every price says nothing renews by itself");
  check(!/Razorpay|Dodo|Stripe/.test(await ctl.textContent("#pro")), "no payment company named before sales open");
  await ctl.click("#key-box summary");
  await ctl.fill("#key-in", "hello"); await ctl.click("#key-go");
  check(await until(async () => /doesn't look|not|Paste|key/.test(await ctl.textContent("#key-msg"))), "a made-up word is refused with a plain message");
  check((await sw.evaluate(() => self.__calls.length)) === 0, "…and nothing is sent to our server");
  await ctl.fill("#key-in", PAYMENT_ID); await ctl.click("#key-go");
  check(await until(async () => /Pro is on/.test(await ctl.textContent("#key-msg"))), "pasting the payment ID turns Pro on");
  const calls = await sw.evaluate(() => self.__calls);
  check(calls.length === 1 && calls[0].path === "/apps/api/restore" && Object.keys(calls[0].body).sort().join() === "payment_id,unlocks", "only the payment ID and the app name were sent");
  check(await until(async () => /You have Pro until/.test(await ctl.textContent("#trial-state"))), "the card says until when, and doesn't claim it renews");
  const st = await viaPage({ type: "status" }); check(st.planKind === "pro", "the extension's plan is Pro");
  check(await until(() => ctx.pages().some((p) => p.url().includes("/thanks.html"))), "the Payment complete page opened once");
  for (const p of ctx.pages()) if (p.url().includes("/thanks.html")) { await p.screenshot({ path: path.join(out, "v29-thanks.png") }); await p.close(); }
  check(await until(async () => (await ctl.isHidden("#prices-box")) && (await ctl.isVisible("#prices-open"))), "someone who has Pro sees their plan first, prices folded away");
  await ctl.locator("#pro").screenshot({ path: path.join(out, "v29-pro-paid.png") });
  await ctl.click("#prices-open");
  check(await until(() => ctl.isVisible("#prices-box")), "…and one tap on Extend or change your plan shows the prices");
  const tops = await ctl.$$eval(".price .buy", (bs) => bs.map((b) => Math.round(b.getBoundingClientRect().top)));
  check(tops.length === 3 && new Set(tops).size === 1, `the three buy buttons sit on one line (${tops.join(", ")})`);
  await ctl.waitForTimeout(900); await ctl.locator("#pro").screenshot({ path: path.join(out, "v29-pro-extend.png") });

  console.log("a refund ends Pro");
  await fakeServer(true);
  await ctl.evaluate(async (DAY) => { const { appPro } = await chrome.storage.local.get("appPro"); appPro.checkedAt = Date.now() - 2 * DAY; await chrome.storage.local.set({ appPro }); }, DAY);
  await viaPage({ type: "licence-status" });   // runs the daily check (it's a day overdue)
  const ended = await until(async () => (await viaPage({ type: "licence-status" })).phase === "ended");
  check(!!ended, "after the refund, the next daily check ends Pro");
  check((await viaPage({ type: "status" })).planKind !== "pro", "…and the Pro features switch off");

  console.log("the spare copy");
  for (let i = 0; i < 3; i++) await (await ctx.newPage()).goto(`${base}/work-${i}`);
  const saved = await viaPage({ type: "save", name: "Client work" });
  check(saved.ok, "saved a session called Client work");
  check(await until(async () => String((await ctl.evaluate(() => chrome.storage.local.get("spare"))).spare ?? "").includes("Client work"), 8000), "a spare copy with Client work in it was written a few seconds later");   // an older spare copy (written before the save) does not count
  // empty the session database behind the extension's back, as a browser bug or a bad update would
  await ctl.evaluate(async () => {
    const db = await new Promise((ok, no) => { const r = indexedDB.open("tab-lifeboat"); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
    const tx = db.transaction("sessions", "readwrite"); tx.objectStore("sessions").clear(); await new Promise((ok) => { tx.oncomplete = ok; }); db.close();
  });
  check((await viaPage({ type: "list" })).sessions.length === 0, "the database is empty (simulated loss)");
  const back = await until(async () => (await viaPage({ type: "list" })).sessions.some((s) => s.name === "Client work"), 10000);
  check(!!back, "Client work came back by itself from the spare copy");
  const pop = await ctx.newPage(); await pop.setViewportSize({ width: 380, height: 600 }); await pop.goto(`chrome-extension://${id}/popup.html`);
  check(await until(() => pop.isVisible("#healed")), "the popup says what happened");
  check(/brought back from the spare copy/.test(await pop.textContent("#healed")), "…in plain words");
  await pop.screenshot({ path: path.join(out, "v29-popup-healed.png") });
} catch (e) { console.log(e); failed = true; }
finally { await ctx.close(); server.close(); }
if (failed) { console.log("v29 e2e: FAILED"); process.exit(1); }
console.log("v29 e2e: all good");
