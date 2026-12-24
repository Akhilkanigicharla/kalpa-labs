// End-to-end: account sync in a real Chrome with the built extension, against a stand-in chatgpt.com served by
// Playwright (no network; the policy list from our website is stood in too). Proves: nothing is sent before the person
// turns sync on and accepts the notice; Sync now reads the chats from the site's own tab and saves them in the vault;
// requests go only to that site, about 2.5 s apart; a second Sync now reads only what changed; a 403 check page stops it.
// NOT YET RUN (24 Dec 2026): the build sandbox's Chromium doesn't load extensions, so this has never passed and is not in
// CI. Run it once on GitHub (npx playwright install chromium; npm run build; node tests/e2e/sync.e2e.mjs) before adding it
// to .github/workflows/chat-vault.yml. The same flow is covered without a browser by tests/sync-run.test.ts.
import { launch, openVault, report } from "./harness.mjs";

const { check, finish } = report("sync-e2e.json", "Account sync e2e");
const { ctx } = await launch("chat-vault-sync-");
const iso = (s) => new Date(s * 1000).toISOString();
const T = 1_766_000_000;
let chats = { s1: T, s2: T - 10, s3: T - 20 };
let blockRead = "";
const site = [], policy = [];
const json = (r, v, status = 200) => r.fulfill({ status, contentType: "application/json", body: JSON.stringify(v) });
await ctx.route("https://kalpalabs.dpdns.org/**", (r) => { policy.push(r.request().url()); json(r, { version: 1, sites: { chatgpt: { allowed: true }, claude: { allowed: true }, gemini: { allowed: true } } }); });
await ctx.route("https://chatgpt.com/**", (r) => {
  const u = new URL(r.request().url());
  if (!u.pathname.startsWith("/api/") && !u.pathname.startsWith("/backend-api/")) return r.fulfill({ contentType: "text/html", body: "<!doctype html><title>ChatGPT</title><main>Stand-in</main>" });
  site.push({ path: u.pathname + u.search, at: Date.now(), auth: r.request().headers().authorization ?? "" });
  if (u.pathname === "/api/auth/session") return json(r, { accessToken: "stand-in-token" });
  if (u.pathname === "/backend-api/conversations") {
    const list = Object.entries(chats).sort((a, b) => b[1] - a[1]);
    const off = Number(u.searchParams.get("offset")), lim = Number(u.searchParams.get("limit"));
    return json(r, { items: list.slice(off, off + lim).map(([id, at]) => ({ id, title: `Synced ${id}`, create_time: iso(at - 50), update_time: iso(at) })), total: list.length });
  }
  const id = u.pathname.split("/").pop();
  if (id === blockRead) return r.fulfill({ status: 403, contentType: "text/html", body: "<html>Just a moment...</html>" });
  return json(r, { title: `Synced ${id}`, create_time: chats[id] - 50, update_time: chats[id], current_node: "b", mapping: {
    a: { id: "a", parent: null, message: { author: { role: "user" }, create_time: chats[id] - 40, content: { content_type: "text", parts: [`Question ${id}`] } } },
    b: { id: "b", parent: "a", message: { author: { role: "assistant" }, create_time: chats[id] - 30, content: { content_type: "text", parts: [`Answer ${id}`] } } } } });
});
const outside = [];
ctx.on("request", (req) => { const u = new URL(req.url()); if (!["chatgpt.com", "kalpalabs.dpdns.org"].includes(u.host) && !/^(chrome-extension|data|blob):/.test(u.protocol)) outside.push(u.host); });

let code = 1;
try {
  const { V, pg, chats: vault } = await openVault(ctx);
  await pg.goto(V("#welcome")); await pg.waitForSelector("#agree");
  await pg.check("#agree"); await pg.getByRole("button", { name: "Start my vault" }).click();
  const tab = await ctx.newPage();
  await tab.goto("https://chatgpt.com/");
  await pg.goto(V("#import")); await pg.waitForSelector("#accountSync .as-row[data-site=chatgpt]");
  check(site.length === 0 && policy.length === 0, "opening the Import screen sends nothing, to the AI site or to us");
  check(!(await pg.$("[data-sync=chatgpt]")), "no Sync now button until the person turns sync on");

  await pg.click("label[for=as-sw-chatgpt]");
  await pg.waitForSelector("dialog.as-notice[open]");
  check((await pg.textContent("dialog.as-notice")).includes("terms limit automated access"), "the notice says the site's terms limit automated access");
  await pg.getByRole("button", { name: "Not now" }).click();
  check(!(await pg.isChecked("#as-sw-chatgpt")) && site.length === 0, "Not now leaves sync off and sends nothing");
  await pg.click("label[for=as-sw-chatgpt]"); await pg.click("#syncNoticeYes");
  await pg.waitForSelector("[data-sync=chatgpt]");
  check(policy.length === 1 && site.length === 0, "turning on checks our short list once and still sends nothing to the site");

  const syncAndWait = async () => {
    await pg.click("[data-sync=chatgpt]");
    await pg.waitForFunction(() => /Done|stopped|check page/.test(document.querySelector("#accountSync .as-row[data-site=chatgpt] .as-prog")?.textContent ?? ""), null, { timeout: 90_000 });
    return pg.textContent("#accountSync .as-row[data-site=chatgpt] .as-prog");
  };
  const line1 = await syncAndWait();
  const saved = (await vault()).filter((c) => c.site === "chatgpt");
  check(saved.length === 3 && saved.every((c) => c.n === 2 && c.url.startsWith("https://chatgpt.com/c/")), "Sync now saves the 3 chats with their words and links", `${saved.length}; ${line1}`);
  check(site.slice(1).every((x) => x.auth === "Bearer stand-in-token") && site.length === 5, "the session token goes only to the site's own API", `${site.length} requests`);
  const gaps = site.slice(1).map((x, i) => x.at - site[i].at);
  check(gaps.every((g) => g >= 2400), "requests are about 2.5 s apart or more", gaps.join(", "));

  const before = site.length;
  chats = { ...chats, s2: T + 100, s4: T + 50 };
  await syncAndWait();
  const reads = site.slice(before).filter((x) => x.path.startsWith("/backend-api/conversation/")).map((x) => x.path.split("/").pop()).sort();
  check(JSON.stringify(reads) === '["s2","s4"]', "a second Sync now reads only the new and changed chats", reads.join(","));

  chats = { ...chats, s5: T + 200 }; blockRead = "s5";
  const line3 = await syncAndWait();
  check(/check page/.test(line3), "a check page stops the sync with plain words", line3.trim().slice(0, 80));
  check(outside.length === 0, "nothing went to any other site", [...new Set(outside)].join(", "));
  code = finish();
} catch (e) {
  console.log("  ✗ run failed:", e.message);
  code = 1;
} finally {
  await ctx.close();
}
process.exit(code);
