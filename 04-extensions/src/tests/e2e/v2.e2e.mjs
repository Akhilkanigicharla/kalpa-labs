// Tab Lifeboat 2.x as a customer uses it, in a real Chromium with the built extension (triple check, 12 Dec 2026).
// Fresh install + trial, spaces (3 free, more in Pro, pinned and unsavable tabs stay), group by site, tab rest, snooze
// (closes, comes back on its own), auto-archive and sync gated to Pro, What changed? with reopen, the restored-tab
// setting, a 100-tab restore, side panel, trial end. No Google keys here: Drive and sync are checked up to sign-in.
// Run: npm run build && node tests/e2e/v2.e2e.mjs
import { chromium } from "playwright";
import http from "node:http"; import os from "node:os"; import path from "node:path"; import fs from "node:fs";

const ext = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const server = http.createServer((q, r) => { r.setHeader("content-type", "text/html"); r.end(`<title>Page ${q.url}</title><h1>${q.url}</h1>`); }).listen(0);
const port = server.address().port; const A = `http://127.0.0.1:${port}`; const B = `http://localhost:${port}`;
const ctx = await chromium.launchPersistentContext(fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-v2-")), { headless: true,
  ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: "chromium" }),
  args: ["--headless=new", `--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--no-sandbox"] });
await ctx.addInitScript(() => { try { localStorage.setItem("tlb-group", "all"); } catch { /* storage off */ } });   // settings groups (25 Dec): tests reach every section at once
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const until = async (f, ms = 15000) => { const end = Date.now() + ms; for (;;) { const v = await f(); if (v || Date.now() > end) return v; await wait(250); } };
const posted = []; await ctx.route("https://eu.i.posthog.com/**", (r) => { posted.push(r.request().url()); return r.fulfill({ status: 200, body: "{}" }); });
try {
  let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); const id = new URL(sw.url()).host;
  const ctl = await ctx.newPage(); await ctl.goto(`chrome-extension://${id}/popup.html`);
  const msg = (m) => ctl.evaluate((x) => chrome.runtime.sendMessage(x), m);
  const urlsIn = (w) => sw.evaluate(async (w) => (await chrome.tabs.query({ windowId: w })).map((t) => ({ url: t.url || t.pendingUrl, pinned: t.pinned, discarded: t.discarded, active: t.active, groupId: t.groupId })), w);
  const focus = (w) => sw.evaluate((w) => chrome.windows.update(w, { focused: true }), w);
  const setTrial = (on) => sw.evaluate((on) => chrome.storage.local.set({ trialEnds: on ? Date.now() + 14 * 864e5 : Date.now() - 1000 }), on);

  console.log("fresh install");
  const mf = await sw.evaluate(() => chrome.runtime.getManifest());
  check(/^2\.\d+\.\d+$/.test(mf.version), `version ${mf.version}`);
  check(mf.permissions.includes("sidePanel") && !mf.permissions.includes("notifications") && !mf.permissions.includes("identity"), `install permissions: ${mf.permissions.join(", ")} (no notifications; Google sign-in only when asked)`);
  const st0 = await msg({ type: "status" });
  check(st0.planKind === "trial" && st0.trialEnds > Date.now() + 13 * 864e5, "a new install starts the 14-day Pro trial");
  const panel = await sw.evaluate(() => chrome.sidePanel.getOptions({}));
  check(panel.path === "popup.html", `side panel opens Tab Lifeboat (${panel.path})`);
  await ctl.reload(); await ctl.waitForSelector("#list:not([aria-busy])");
  // v2.7 review: the saved list comes first; the tools are one tap away under "More tools", and stay open once opened
  check(await ctl.locator("#list").isVisible() && !(await ctl.locator("#group").isVisible()), "a new user sees the saved list, the tools are folded away");
  check(await ctl.evaluate(() => document.getElementById("list").getBoundingClientRect().top < 600), "the saved list starts inside Chrome's 600 px popup");
  await ctl.click("#more-tools > summary"); await ctl.waitForTimeout(200);
  for (const sel of ["#snooze", "#group", "#rest", "#spaces-h", "#space-add"]) check(await ctl.locator(sel).isVisible(), `popup shows ${sel}`);
  await ctl.reload(); await ctl.waitForSelector("#list"); await ctl.waitForTimeout(300);
  check(await ctl.locator("#group").isVisible(), "More tools stays open after the popup is opened again");
  check((await ctl.locator("#snooze option").count()) === 7, "snooze offers 6 times");
  // v2.3 welcome page: one tab on a fresh install, the first copy already taken there
  const wel = await until(async () => ctx.pages().find((p) => p.url().endsWith("/welcome.html")), 8000);
  check(!!wel, "a fresh install opens the welcome page once");
  if (wel) {
    await wel.waitForSelector("#saved-now:not(:empty)", { timeout: 8000 }).catch(() => {});
    // honest either way: a fresh test browser has no web pages open, so nothing is saved yet (never a copy of blank tabs)
    const said = ((await wel.textContent("#saved-now")) || "").trim();
    const autos0 = (await msg({ type: "list" })).sessions.filter((s) => s.kind === "auto").length;
    check(autos0 ? /First copy saved just now/.test(said) : /within 5 minutes/.test(said), `welcome page: "${said}" (${autos0} automatic copies)`);
    const wide = await wel.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
    check(wide, "welcome page has no sideways scroll");
    await wel.click("#go-import"); await wel.waitForURL(/options\.html#import/, { timeout: 5000 }).catch(() => {});
    check(/options\.html#import/.test(wel.url()), "Import tabs on the welcome page opens the import section");
    await wel.close();
  }
  const rs = await msg({ type: "rest-status" });
  check(rs.ok && rs.rest === 0 && rs.archive === 0 && rs.restoreMode === "big", `tab rest and auto-archive start off; restored tabs: ${rs.restoreMode}`);

  console.log("spaces");
  const w = await sw.evaluate(async (u) => (await chrome.windows.create({ url: u, focused: true })).id, [`${A}/work1`, `${A}/work2`, `${B}/work3`]);
  await sw.evaluate(async ({ w, A, id }) => { await chrome.tabs.create({ windowId: w, url: `${A}/pin`, pinned: true }); await chrome.tabs.create({ windowId: w, url: `chrome-extension://${id}/options.html`, active: false }); }, { w, A, id });
  await wait(1500); await focus(w);
  const work = await msg({ type: "space-new", name: "Work" });
  check(work.ok && work.tabs === 3, `saved this window as "Work" with ${work.tabs} tabs (pinned and settings pages not saved)`);
  check((await urlsIn(w)).length === 5, "saving a space closes nothing");
  const dupe = await msg({ type: "space-new", name: "work" });
  check(!dupe.ok && /already have/.test(dupe.error), `same name refused: "${dupe.error}"`);
  // the person changes what this window holds, then keeps it as a second space
  await sw.evaluate(async ({ w, A }) => {
    for (const p of ["/s1", "/s2"]) await chrome.tabs.create({ windowId: w, url: A + p });
    const old = (await chrome.tabs.query({ windowId: w })).filter((t) => /\/work\d$/.test(t.url || "")); await chrome.tabs.remove(old.map((t) => t.id));
  }, { w, A }); await wait(1000); await focus(w);
  const study = await msg({ type: "space-new", name: "Study" });
  check(study.ok && study.tabs === 2, `saved "Study" with ${study.tabs} tabs`);
  const list = await msg({ type: "space-list" });
  check(list.spaces.length === 2 && list.spaces.find((s) => s.id === list.active)?.name === "Study", "Study is the active space of this window");
  await focus(w);
  const toWork = await msg({ type: "space-switch", id: list.spaces.find((s) => s.name === "Work").id });
  await wait(1500); let now = await urlsIn(w);
  const has = (p) => now.some((t) => t.url?.endsWith(p));
  check(toWork.ok && ["/work1", "/work2", "/work3"].every(has) && !has("/s1") && !has("/s2"), `switched to Work: ${now.map((t) => new URL(t.url).pathname).join(" ")}`);
  check(now.some((t) => t.pinned && t.url.endsWith("/pin")), "the pinned tab stayed");
  check(now.some((t) => t.url.includes("/options.html")), "a tab that can't be saved (the settings page) stayed open");
  const studyNow = (await msg({ type: "list" })).sessions.find((s) => s.name === "Study");
  check(studyNow?.tabs === 2, `Study kept its ${studyNow?.tabs} tabs when you left it`);
  await focus(w);
  const back = await msg({ type: "space-switch", id: list.spaces.find((s) => s.name === "Study").id }); await wait(1500); now = await urlsIn(w);
  check(back.ok && has("/s1") && has("/s2") && !has("/work1"), "switched back to Study: its tabs are back, Work's are put away");
  const workNow = (await msg({ type: "list" })).sessions.find((s) => s.name === "Work");
  check(workNow?.tabs === 3, `Work still has its ${workNow?.tabs} tabs`);
  // Free: 3 spaces, existing ones stay; Pro (trial): up to 12
  await setTrial(false); check((await msg({ type: "status" })).planKind === "free", "trial ended: Free");
  await focus(w); const third = await msg({ type: "space-new", name: "Home" });
  check(third.ok, "Free can make a 3rd space");
  await focus(w); const fourth = await msg({ type: "space-new", name: "Client A" });
  check(!fourth.ok && /Free includes 3 spaces/.test(fourth.error), `Free stops at 3: "${fourth.error}"`);
  await focus(w); const sw2 = await msg({ type: "space-switch", id: list.spaces.find((s) => s.name === "Work").id }); await wait(1200);
  check(sw2.ok, "Free can still switch between its spaces");
  await setTrial(true); await focus(w);
  check((await msg({ type: "space-new", name: "Client A" })).ok, "Pro (trial) can make a 4th space");
  await ctl.reload(); await ctl.waitForSelector(".space-btn");
  check((await ctl.locator(".space-btn").count()) === 4 && (await ctl.locator('.space-btn[aria-pressed="true"]').count()) <= 1, "popup lists the 4 spaces, at most one marked current");

  console.log("group by site, tab rest");
  await sw.evaluate(async ({ w, A, B }) => { for (const u of [`${A}/g1`, `${A}/g2`, `${B}/g3`, `${B}/g4`]) await chrome.tabs.create({ windowId: w, url: u }); }, { w, A, B });
  await wait(1200); await focus(w);
  const g = await msg({ type: "group-sites" });
  const titles = await sw.evaluate(async (w) => (await chrome.tabGroups.query({ windowId: w })).map((x) => x.title), w);
  check(g.ok && g.groups >= 2 && titles.includes("127.0.0.1") && titles.includes("localhost"), `grouped ${g.tabs} tabs into ${g.groups} groups: ${titles.join(", ")}`);
  check((await urlsIn(w)).length >= 9, "grouping closed nothing");
  check(!(await msg({ type: "rest-set", name: "7" })).ok && (await msg({ type: "rest-set", name: "15" })).ok, "tab rest takes only the listed times");
  const rest = await msg({ type: "rest-now" }); await wait(800); now = await urlsIn(w);
  check(rest.ok && rest.rested >= 3 && now.filter((t) => t.discarded).length >= 3, `rested ${rest.rested} tabs; still in the tab strip: ${now.length}`);
  check(now.filter((t) => t.active).every((t) => !t.discarded) && now.filter((t) => t.pinned).every((t) => !t.discarded), "the tab you're on and pinned tabs are never rested");
  await msg({ type: "rest-set", name: "0" });

  console.log("snooze");
  await sw.evaluate(async ({ w, A }) => chrome.tabs.create({ windowId: w, url: `${A}/later`, active: true }), { w, A }); await wait(800); await focus(w);
  const sz = await msg({ type: "snooze-add", id: "hour" });
  check(sz.ok && Math.abs(sz.wakeAt - Date.now() - 3600e3) < 120e3, "snoozed for 1 hour");
  await wait(600); check(!(await urlsIn(w)).some((t) => t.url?.endsWith("/later")), "the snoozed tab closed");
  const sl = (await msg({ type: "snooze-list" })).snoozed;
  check(sl.length === 1 && sl[0].url.endsWith("/later"), "settings lists the snoozed tab");
  await sw.evaluate(async () => { const { snoozed } = await chrome.storage.local.get("snoozed"); snoozed[0].wakeAt = Date.now() + 500; await chrome.storage.local.set({ snoozed }); await chrome.alarms.create("snooze", { when: Date.now() + 1000 }); });
  const woke = await until(async () => (await sw.evaluate(() => chrome.tabs.query({}))).some((t) => (t.url || t.pendingUrl || "").endsWith("/later")), 45000);
  check(woke, "the snoozed tab came back by itself when its time came");
  check((await msg({ type: "snooze-list" })).snoozed.length === 0, "and left the snoozed list");
  const notWeb = await (async () => { const p = await ctx.newPage(); await p.goto(`chrome-extension://${id}/options.html`); await p.bringToFront(); const r = await p.evaluate(() => chrome.runtime.sendMessage({ type: "snooze-add", id: "hour" })); await p.close(); return r; })();
  check(!notWeb.ok && /web pages/.test(notWeb.error), `non-web pages can't be snoozed: "${notWeb.error}"`);

  console.log("Pro gates and trial end");
  await setTrial(false);
  check((await msg({ type: "archive-set", name: "12" })).error === "pro", "Free: auto-archive asks for Pro");
  check((await msg({ type: "sync-set", name: "on" })).error === "pro", "Free: sync asks for Pro");
  check((await msg({ type: "licence-set", name: "TLB1.not.a-key" })).ok === false, "a made-up licence key is refused");
  await ctl.reload(); await ctl.waitForSelector("#list:not([aria-busy])");
  const trialTxt = ((await ctl.textContent("#trial")) || "").trim();
  check(!/day.? left/i.test(trialTxt), `popup no longer counts trial days: "${trialTxt}"`);
  await setTrial(true);
  check((await msg({ type: "archive-set", name: "12" })).ok && (await msg({ type: "archive-set", name: "0" })).ok, "Pro (trial): auto-archive turns on and off");
  const sy = await msg({ type: "sync-set", name: "on" });
  check(sy.ok && (sy.warn || sy.added === 0), `Pro (trial): sync turns on; without Google sign-in it says so: "${sy.warn ?? "nothing to add"}"`);
  await msg({ type: "sync-set", name: "off" });
  const dn = await msg({ type: "drive-now" });
  check(dn.ok && dn.uploaded === false, "Back up now before Google sign-in uploads nothing and breaks nothing (the button only shows once connected)");

  console.log("What changed?");
  const H = 3600e3;
  const r0 = await msg({ type: "restore-backup", text: JSON.stringify({ format: "tab-lifeboat-backup", version: 1, exportedAt: "", sessions: [
    { id: "then", name: "Auto snapshot", kind: "auto", createdAt: Date.now() - 2 * H, windows: [{ groups: [], tabs: [{ url: `${A}/gone1`, title: "Gone 1" }, { url: `${A}/gone2`, title: "Gone 2" }, { url: `${A}/pin`, title: "Pinned, still open" }] }] }] }) });
  check(r0.ok, "an older snapshot is in place");
  const d = await msg({ type: "diff", name: "hour" });
  check(d.ok && d.goneCount === 2 && d.gone.map((t) => t.title).sort().join() === "Gone 1,Gone 2", `pages closed in the last hour: ${d.gone?.map((t) => t.title).join(", ")}`);
  await focus(w); const re = await msg({ type: "diff-reopen", name: "hour", url: `${A}/gone1` }); await wait(1000);
  check(re.ok && re.tabs === 1 && (await sw.evaluate(() => chrome.tabs.query({}))).some((t) => (t.url || t.pendingUrl || "").endsWith("/gone1")), "Reopen brings back that one page");
  const op = await ctx.newPage(); await op.goto(`chrome-extension://${id}/options.html`);
  await op.selectOption("#diff-since", "hour"); await op.waitForTimeout(800);
  check((await op.locator("#diff-list li").count()) === 1, `settings page lists ${await op.locator("#diff-list li").count()} closed page with a Reopen button`);
  await op.close();

  console.log("notes and tags (v2.3)");
  const nsess = (await msg({ type: "list" })).sessions.find((s) => s.name === "Work");
  const ns1 = await msg({ type: "note-set", id: nsess.id, text: "Client deck, due Friday", name: "#work, Q4, work" });
  check(ns1.ok && ns1.note === "Client deck, due Friday" && ns1.tags.join() === "work,Q4", `note and tags saved: ${ns1.tags?.join(", ")}`);
  const rowN = (await msg({ type: "list" })).sessions.find((s) => s.id === nsess.id);
  check(rowN.note === "Client deck, due Friday" && rowN.tags.length === 2, "the list carries the note and tags");
  const opN = await ctx.newPage(); await opN.setViewportSize({ width: 390, height: 900 }); await opN.goto(`chrome-extension://${id}/options.html`); await opN.waitForSelector("#list .sess");
  check(await opN.locator("#tag-box").isVisible() && (await opN.locator(".tag-chip").count()) >= 2, "settings shows a chip for each tag");
  await opN.locator(".tag-chip", { hasText: "#Q4" }).click(); await opN.waitForTimeout(300);
  const shownN = await opN.locator("#list > li.sess").count();
  check(shownN === 1 && (await opN.locator("#list .note-line").first().textContent()) === "Client deck, due Friday", `tag chip filters the list to ${shownN} session`);
  await opN.fill("#q", "friday"); await opN.waitForTimeout(300);
  check((await opN.locator("#list > li.sess").count()) === 1, "search finds a session by its note");
  await opN.fill("#q", ""); await opN.waitForTimeout(300);
  const other = opN.locator(".sess", { has: opN.locator(".meta strong", { hasText: /^Study$/ }) }).first();
  await other.locator(".sess-toggle").click(); await other.locator(".act", { hasText: "Add note" }).click();
  await other.locator(".note-form textarea").fill("Exam notes 📚"); await other.locator(".note-form input").fill("study");
  await other.locator(".note-form button[type=submit]").click(); await opN.waitForTimeout(600);
  check((await msg({ type: "list" })).sessions.find((s) => s.name === "Study")?.tags?.[0] === "study", "Add note in settings saves the note and tag");
  const exN = JSON.parse((await msg({ type: "export" })).json).sessions.find((s) => s.id === nsess.id);
  check(exN.note === "Client deck, due Friday" && exN.tags.length === 2, "the backup file keeps notes and tags");
  await opN.close();

  console.log("restored tabs and a big session");
  check(!(await msg({ type: "restore-mode-set", name: "sometimes" })).ok, "restore setting takes only its 3 choices");
  const big = await msg({ type: "import", text: Array.from({ length: 100 }, (_, i) => `${A}/big${i} | Big ${i}`).join("\n") });
  const bigId = (await msg({ type: "list" })).sessions.find((s) => s.tabs === 100)?.id;
  check(big.ok && !!bigId, "a 100-tab session is saved");
  await msg({ type: "restore-mode-set", name: "big" });
  const t0 = Date.now(); const rb = await msg({ type: "restore", id: bigId }); const ms = Date.now() - t0;
  check(rb.ok && rb.tabs === 100, `restored all ${rb.tabs} tabs in ${ms} ms`);
  const asleep = await until(async () => { const n = (await sw.evaluate(() => chrome.tabs.query({}))).filter((t) => /\/big\d+$/.test(t.url || t.pendingUrl || "") && t.discarded).length; return n >= 80 ? n : 0; }, 60000);
  check(asleep >= 80, `big session restored asleep: ${asleep} of 100 tabs wait to be clicked`);
  const alive = await sw.evaluate(() => chrome.runtime.getManifest().version);
  check(!!alive, "the browser and extension are still running after the big restore");
  const sv = await msg({ type: "save", name: "Everything" });
  check(sv.ok && sv.counts.tabs >= 100, `saving everything open works: ${sv.counts?.tabs} tabs`);
  await sw.evaluate(async () => { const ts = (await chrome.tabs.query({})).filter((t) => /\/big\d+$/.test(t.url || t.pendingUrl || "")); await chrome.tabs.remove(ts.map((t) => t.id)); });
  await msg({ type: "import", text: `${A}/n1 | N1\n${A}/n2 | N2\n${A}/n3 | N3` });
  const small = (await msg({ type: "list" })).sessions.find((s) => s.tabs === 3 && s.kind === "import")?.id;
  await msg({ type: "restore-mode-set", name: "never" }); await msg({ type: "restore", id: small }); await wait(3000);
  const ns = (await sw.evaluate(() => chrome.tabs.query({}))).filter((t) => /\/n\d$/.test(t.url || t.pendingUrl || ""));
  check(ns.length === 3 && ns.every((t) => !t.discarded), "'Load every tab now' loads every restored tab");
  check((await msg({ type: "rest-status" })).restoreMode === "never", "the restored-tab choice is kept");
  await msg({ type: "restore-mode-set", name: "big" });
  await wait(500);
  check(posted.length === 0, "nothing was sent anywhere (insights are off until the person says yes)");
} finally { await ctx.close().catch(() => {}); server.close(); }
console.log(failed ? "V2 FAILED" : "V2 PASSED"); process.exit(failed ? 1 : 0);
