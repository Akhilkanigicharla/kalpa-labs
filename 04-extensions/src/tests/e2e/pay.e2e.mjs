// v2.4 payment walkthrough in TEST MODE (Akhil, 17 Dec 2026: "check every use case thrice … after payment it should
// throw notification payment completed"). No payment company is involved: this test makes a throwaway key pair, builds
// the extension with that public key, signs keys the way the server will after a real payment, and plays every case a
// buyer meets: a wrong key, a key from someone else, an expired key, a good key (the "Payment complete" page opens by
// itself), the last days of a week, a renewal still processing, a plan that ended, lifetime, and removing the key.
// Screens go to 04-extensions/design/screens/pay-*.png. Run it LAST: it leaves a test build in .output.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { chromium } from "playwright";
import { keygen, sign } from "../../tools/licence.mjs";

const root = path.resolve(import.meta.dirname, "../..");
const out = path.resolve(root, "../design/screens"); fs.mkdirSync(out, { recursive: true });
const DAY = 864e5;
const { priv, publicLine } = await keygen();
const stranger = (await keygen()).priv;   // a key pair that is not ours: its keys must be refused
const b = spawnSync("npx", ["wxt", "build"], { cwd: root, env: { ...process.env, WXT_LICENCE_PUBLIC_KEY: publicLine }, stdio: "inherit" });
if (b.status !== 0) { console.log("PAY FAILED: build"); process.exit(1); }

const ext = path.join(root, ".output/chrome-mv3");
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-pay-"));
const ctx = await chromium.launchPersistentContext(profile, { headless: true, channel: "chromium",
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false;
const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const key = (kind, ago = 0, k = priv) => sign(k, { kind, id: `test-${kind}-${ago}`, now: Date.now() - ago });
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker");
  const id = new URL(sw.url()).host;
  await new Promise((r) => setTimeout(r, 800));
  for (const p of ctx.pages()) if (p.url().endsWith("/welcome.html")) await p.close();
  await sw.evaluate((d) => chrome.storage.local.set({ trialEnds: Date.now() - d }), DAY);   // the free trial is over: only a key turns Pro on
  const pg = await ctx.newPage(); await pg.setViewportSize({ width: 390, height: 900 });
  await pg.goto(`chrome-extension://${id}/options.html#pro`); await pg.waitForSelector("#key-box");
  const msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
  const status = () => msg({ type: "licence-status" });
  const plan = async () => (await msg({ type: "status" })).planKind;

  // 1. wrong keys get a plain answer, and nothing is stored
  const tryKey = async (k) => {
    await pg.evaluate(() => { document.querySelector("#key-box").open = true; });
    await pg.fill("#key-in", k); await pg.click("#key-go");
    await pg.waitForFunction(() => !/Checking/.test(document.querySelector("#key-msg").textContent), null, { timeout: 5000 });
    return (await pg.textContent("#key-msg")).trim();
  };
  check(/Paste the payment ID/.test(await tryKey("")), "an empty box asks for the payment ID, nothing is sent");
  check(/doesn't look like a Tab Lifeboat key/.test(await tryKey("hello")), "a random text is refused in plain words");
  check(/isn't valid/.test(await tryKey(await key("month", 0, stranger))), "a key signed by someone else is refused");
  check(/run out/.test(await tryKey(await key("week", 30 * DAY))), "an expired weekly key is refused (renew message)");
  check((await status()).phase === "none" && (await plan()) !== "pro", "after wrong keys Pro is still off");

  // 2. a good monthly key: the "Payment complete" page opens by itself, the icon shows a tick
  await pg.evaluate(() => { document.querySelector("#key-box").open = true; });
  await pg.fill("#key-in", await key("month"));
  const [thanks] = await Promise.all([ctx.waitForEvent("page", { timeout: 8000 }), pg.click("#key-go")]);
  await thanks.waitForLoadState(); await thanks.waitForFunction(() => document.querySelector("#plan-line").textContent.length > 10, null, { timeout: 5000 });
  check(/payment complete/i.test(thanks.url() + (await thanks.textContent("h1"))), `payment page opened: "${(await thanks.textContent("h1")).trim()}"`);
  check(/You have Pro until /.test(await thanks.textContent("#plan-line")), `plan line: "${(await thanks.textContent("#plan-line")).trim()}"`);
  { // v2.6: Drive lines only when this build can turn Drive on (no OAuth client in CI builds)
    const drive = await thanks.evaluate(() => chrome.runtime.sendMessage({ type: "drive-status" }));
    const items = await thanks.locator("#unlocked li").allTextContents();
    // v2.7: 3 more Pro lines (sharing up to 100 tabs, schedules, focus timer); v2.8: 2 more (daily restore points, locked files)
    check(drive.ready ? items.length === 14 : items.length === 10 && !items.some((t) => /Drive/.test(t)), `the page lists what Pro unlocks here (${items.length}, Drive ${drive.ready ? "ready" : "not set up, so not promised"})`);
  }
  check(/receipt/.test(await thanks.textContent("main")) && /14 days/.test(await thanks.textContent("main")), "the page says where the receipt is and the 14-day refund");
  check(await sw.evaluate(() => chrome.action.getBadgeText({})) === "✓", "the toolbar icon shows a tick");
  const wide = await thanks.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
  check(wide, "payment page fits a 390 px phone width");
  for (const scheme of ["light", "dark"]) { await thanks.setViewportSize({ width: 390, height: 1100 }); await thanks.emulateMedia({ colorScheme: scheme }); await thanks.waitForTimeout(300); await thanks.screenshot({ path: path.join(out, `pay-complete-${scheme}.png`), fullPage: true }); }
  check((await plan()) === "pro", "Pro is on everywhere after the payment");
  await pg.reload(); await pg.waitForFunction(() => /You have Pro, monthly/.test(document.querySelector("#trial-state").textContent), null, { timeout: 5000 }).catch(() => {});
  check(/You have Pro until /.test(await pg.textContent("#trial-state")), "settings say when Pro ends (one-time payment, nothing renews)");
  check(await pg.isVisible("#key-off") && !(await pg.isVisible("#key-form")), "settings offer to remove the key, not to paste another");
  await pg.screenshot({ path: path.join(out, "pay-settings-pro.png") });
  await thanks.click("#go-pro"); await thanks.waitForURL(/options\.html#pro/, { timeout: 5000 }).catch(() => {});
  check(/options\.html#pro/.test(thanks.url()), "Set up Pro goes to the Pro settings");
  await thanks.close();

  // 3. the life of a timed plan: last days, renewal processing, ended (Pro off, nothing deleted)
  const put = async (k) => { await sw.evaluate((x) => chrome.storage.local.set({ licence: x }), k); };
  const popup = await ctx.newPage(); await popup.setViewportSize({ width: 380, height: 700 });
  const trialText = async () => { await popup.goto(`chrome-extension://${id}/popup.html`); await popup.waitForTimeout(700); return (await popup.isVisible("#trial")) ? (await popup.textContent("#trial")).trim() : ""; };
  await put(await key("week", 6 * DAY));
  check((await status()).phase === "soon" && /Pro ends on/.test(await trialText()), "a week in its last day: the popup says when Pro ends (one-time payment, nothing renews)");
  await popup.screenshot({ path: path.join(out, "pay-popup-soon.png") });
  await put(await key("week", 8 * DAY));
  check((await status()).phase === "grace" && (await plan()) === "pro" && /renewal processing/.test(await trialText()), "renewal still processing: Pro stays on, the popup says so");
  await put(await key("month", 40 * DAY));
  const ended = await status();
  check(ended.phase === "ended" && (await plan()) !== "pro" && /Pro ended on/.test(await trialText()), "a month that ended: Pro is off and the popup says when");
  await pg.reload(); await pg.waitForTimeout(800);
  check(/Your Pro ended on .*Everything you saved is still here/.test(await pg.textContent("#trial-state")) && await pg.isVisible("#key-form"), "settings show the end date and the key box again");
  check((await msg({ type: "list" })).ok, "everything saved is still listed after Pro ends");

  // 4. lifetime, then removing the key from this computer
  await put(await key("lifetime"));
  await pg.reload(); await pg.waitForTimeout(800);
  check((await status()).phase === "lifetime" && /Pro for life/.test(await pg.textContent("#trial-state")), "lifetime: settings say Pro for life");
  await pg.click("#key-off"); await pg.locator("#ask-box").waitFor({ state: "visible" });
  await pg.keyboard.press("Escape"); await pg.waitForTimeout(300);
  check(await pg.isVisible("#key-off") && !(await pg.isVisible("#ask-box")), "Esc on the confirm box keeps the key");
  await pg.click("#key-off"); await pg.locator("#ask-box").waitFor({ state: "visible" });
  check((await pg.evaluate(() => document.activeElement?.id)) === "ask-no", "the confirm box opens with Cancel focused, in the page itself");
  await pg.screenshot({ path: path.join(out, "pay-confirm-box.png") });
  await pg.click("#ask-yes");
  // wait for the message instead of a fixed 800 ms, and say what was there if it never came
  await pg.waitForFunction(() => /Key removed/.test(document.querySelector("#key-msg")?.textContent || ""), null, { timeout: 5000 }).catch(() => {});
  { const said = (await pg.textContent("#key-msg")).trim(), ph = (await status()).phase;
    check(/Key removed/.test(said) && ph === "none", `removing the key turns Pro off here and says so (message: "${said}", phase: ${ph}, box open: ${await pg.evaluate(() => document.querySelector("#ask-box").open)})`); }
  await pg.screenshot({ path: path.join(out, "pay-settings-removed.png") });
  // 5. a key handed over by a page that is not ours is ignored (our own site is the only one allowed, manifest)
  const mf = await sw.evaluate(() => chrome.runtime.getManifest());
  check(JSON.stringify(mf.externally_connectable?.matches) === JSON.stringify(["https://kalpalabs.dpdns.org/*"]), "only our own site may hand over a key");
  check(!mf.permissions.includes("notifications"), "no extra permission: the success page replaces a system notification");
} finally { await ctx.close(); }
console.log(failed ? "PAY FAILED" : "PAY PASSED"); process.exit(failed ? 1 : 0);
