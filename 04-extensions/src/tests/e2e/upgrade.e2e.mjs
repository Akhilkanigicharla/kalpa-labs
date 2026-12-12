// Update test with real old data (the #1 complaint about OneTab, Session Buddy and Tab Session Manager is "the update
// wiped my tabs"). Installs the live version (0.2.0, built from git 435fe85 into OLD_EXT), saves real tabs, a tab group,
// an import, a snapshot and a deleted session, then updates the SAME profile and extension id to the new build.
// Run: OLD_EXT=/path/to/0.2.0/chrome-mv3 node tests/e2e/upgrade.e2e.mjs   (after npm run build)
import { chromium } from "playwright";
import os from "node:os";
import path from "node:path";
import fs from "node:fs";
import http from "node:http";

const NEW = path.resolve(import.meta.dirname, "../../.output/chrome-mv3");
const OLD = process.env.OLD_EXT; if (!OLD || !fs.existsSync(path.join(OLD, "manifest.json"))) { console.log("set OLD_EXT to the old build"); process.exit(2); }
// A test-only manifest "key" pins the extension id, so the old and new builds (in two folders) are the same extension,
// as on the store; the new folder means Chrome starts the new code and fires onInstalled "update".
import { execFileSync } from "node:child_process";
const keyDir = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-key-"));
execFileSync("openssl", ["genrsa", "-out", path.join(keyDir, "k.pem"), "2048"], { stdio: "ignore" });
const pub = execFileSync("openssl", ["rsa", "-in", path.join(keyDir, "k.pem"), "-pubout", "-outform", "DER"], { stdio: ["ignore", "pipe", "ignore"] }).toString("base64");
let slot = "";
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-upg-"));
const server = http.createServer((q, r) => { r.setHeader("content-type", "text/html"); r.end(`<title>Page ${q.url}</title>`); }).listen(0);
const base = `http://127.0.0.1:${server.address().port}`;
let failed = false; const check = (ok, m) => { console.log(`  ${ok ? "✓" : "✗"} ${m}`); if (!ok) failed = true; };
const launch = () => chromium.launchPersistentContext(profile, { headless: true, channel: "chromium", args: ["--headless=new", `--disable-extensions-except=${slot}`, `--load-extension=${slot}`, "--no-sandbox"] });
const sw0 = async (ctx) => { let [sw] = ctx.serviceWorkers(); sw ??= await ctx.waitForEvent("serviceworker"); return sw; };
const copy = (from) => {
  slot = fs.mkdtempSync(path.join(os.tmpdir(), "lifeboat-slot-")); fs.cpSync(from, slot, { recursive: true });
  const mf = path.join(slot, "manifest.json"); fs.writeFileSync(mf, JSON.stringify({ ...JSON.parse(fs.readFileSync(mf, "utf8")), key: pub }));
};

copy(OLD);
let ctx = await launch(); let sw = await sw0(ctx); const id = new URL(sw.url()).host;
const ver = (c) => c.serviceWorkers()[0]?.evaluate(() => chrome.runtime.getManifest().version);
const OLDVER = JSON.parse(fs.readFileSync(path.join(OLD, "manifest.json"), "utf8")).version;   // 0.1.0 is what the store serves (seen 4 Dec 2026); 0.2.0 also tested
check((await ver(ctx)) === OLDVER, `old version installed: ${await ver(ctx)}`);
let pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`);
let msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
const tabs = []; for (const p of ["/mail", "/docs", "/తెలుగు", "/a?x=1#h"]) { const t = await ctx.newPage(); await t.goto(base + p); tabs.push(t); }
await sw.evaluate(async () => { const ts = (await chrome.tabs.query({})).filter((t) => /docs|mail/.test(t.url)); const g = await chrome.tabs.group({ tabIds: ts.map((t) => t.id) }); await chrome.tabGroups.update(g, { title: "Work 💼", color: "purple" }); });
const saved = await msg({ type: "save", name: "Before update 🚀" });
await msg({ type: "import", text: "https://example.com/1 | One\nhttps://example.com/2 | Two" });
await msg({ type: "snapshot" });
const gone = await msg({ type: "save", name: "Deleted one" }); await msg({ type: "delete", id: gone.session.id });
const before = (await msg({ type: "list" })).sessions;
const trashBefore = (await msg({ type: "trash-list" }))?.sessions ?? null;   // 0.1.0 had no Recently deleted
check(before.length >= 3 && (trashBefore === null || trashBefore.length === 1), `old version holds ${before.length} sessions + ${trashBefore?.length ?? "no"} in Recently deleted`);
// 2.1 and later: a snoozed tab and the tab-rest setting must survive the update too
await tabs[3].bringToFront();
const oldSnooze = await msg({ type: "snooze-add", id: "tomorrow" }).catch(() => null);
if (oldSnooze?.ok) await msg({ type: "rest-set", name: "30" });
console.log(`  · old version ${oldSnooze?.ok ? "has" : "has no"} snooze`);
await ctx.close();

// ---- update in place (same folder → same id; Chrome fires onInstalled "update")
copy(NEW);
// Chrome keeps the compiled worker script of an unpacked extension in the profile; a store update replaces it.
// Dropping that cache (only the script cache: IndexedDB and storage stay) makes Chrome load the new code, as the store does.
fs.rmSync(path.join(profile, "Default", "Service Worker"), { recursive: true, force: true });
ctx = await launch(); sw = await sw0(ctx);
const posted = []; await ctx.route("https://eu.i.posthog.com/**", (r) => { posted.push(r.request().url()); return r.fulfill({ status: 200, body: "{}" }); });
check(new URL(sw.url()).host === id, "same extension id after the update");
check((await ver(ctx)) !== OLDVER, `new version running: ${await ver(ctx)}`);
await new Promise((r) => setTimeout(r, 1500));   // let onInstalled finish
pg = await ctx.newPage(); await pg.goto(`chrome-extension://${id}/popup.html`);
msg = (m) => pg.evaluate((x) => chrome.runtime.sendMessage(x), m);
const after = (await msg({ type: "list" })).sessions;
for (const b of before) {
  const a = after.find((x) => x.id === b.id);
  check(!!a && a.tabs === b.tabs && a.name === b.name, `kept "${b.name}" with ${b.tabs} tabs`);
}
const trashAfter = (await msg({ type: "trash-list" })).sessions;
if (trashBefore) check(trashAfter.length === 1 && trashAfter[0].name === "Deleted one", "Recently deleted survived the update");
else check(trashAfter.length === 0, "Recently deleted starts empty after an update from a version without it");
if (oldSnooze?.ok) {
  check((await msg({ type: "snooze-list" })).snoozed.length === 1, "the snoozed tab survived the update");
  check((await msg({ type: "rest-status" })).rest === 30, "the tab-rest setting survived the update");
}
const full = await msg({ type: "session-get", id: saved.session.id });
const g = full.session.windows.flatMap((w) => w.groups);
check(g.some((x) => x.title === "Work 💼" && x.color === "purple"), "tab group name, emoji and colour survived");
check(full.session.windows.flatMap((w) => w.tabs).some((t) => t.url.includes("%E0%B0") || t.url.includes("తెలుగు")), "Telugu address survived");
const st = await msg({ type: "status" });
check(st.planKind === "trial" && st.trialEnds > Date.now() + 13 * 864e5, "updating users get the 14-day Pro trial");
check(st.insights === null, "insights stay off until the person answers");
await pg.reload(); await pg.waitForSelector("#list:not([aria-busy]) .sess");
check((await pg.locator("#list .sess").count()) >= 3, "the new popup lists the old sessions");
check(/updated/i.test((await pg.textContent("#banner-msg")) || "") || !(await pg.locator("#banner").isVisible()), `update banner: "${((await pg.textContent("#banner-msg")) || "").trim() || "none (all tabs still open)"}"`);
for (const t of tabs) await t.close().catch(() => {});
const before2 = ctx.pages().length;
const r = await msg({ type: "restore", id: saved.session.id });
await new Promise((res) => setTimeout(res, 1500));
check(r.ok && r.tabs >= 4 && ctx.pages().length > before2, `restore of an old session works after the update (${r.tabs} tabs)`);
const grp = await sw.evaluate(async () => (await chrome.tabGroups.query({})).map((x) => `${x.title}|${x.color}`));
check(grp.includes("Work 💼|purple"), `tab group recreated on restore (${grp.join(", ")})`);
await new Promise((res) => setTimeout(res, 500));
check(posted.length === 0, "nothing was sent anywhere before the person said yes");
await ctx.close(); server.close();
console.log(failed ? "UPGRADE FAILED" : "UPGRADE PASSED"); process.exit(failed ? 1 : 0);
