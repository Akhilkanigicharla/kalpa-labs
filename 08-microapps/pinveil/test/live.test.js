// Live pieces of the site (23 Dec 2026): dashboard events and webhook deliveries that update without a reload (ETag polls,
// 304 when quiet), resend with rate-limit wording, the live status page with incident history, and the sandbox timeline.
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { load, until, tick, createFake, padReady, tapDigit } = require("./helpers.js");

function signedInWithProject(opts = {}) {
  const fake = createFake(Object.assign({ signedIn: true }, opts));
  fake.handle("POST", "/pinveil/api/v1/dash/projects", { "x-pinveil-csrf": "1" }, '{"name":"Shop"}');
  return fake;
}
const ev = (n, type = "pin.verified") => ({ id: "evt_" + String(n).padStart(9, "0") + "AAAAAAAAAAAAAAAA", type, created: new Date(Date.UTC(2026, 11, 23, 10, n)).toISOString(),
  data: { session: "ses_x", user: "cust_" + n, mode: "shuffle", attempts_left: 9 } });

test("dashboard events: polls with If-None-Match, quiet polls get 304, a new event appears live and is announced", async () => {
  const fake = signedInWithProject({ events: [ev(1)] });
  const t = load("dashboard/index.html", { passkeys: true, fake, hash: "#events", before: (w) => { w.PV_POLL_MS = 40; } });
  await until(() => t.$("evRows").querySelectorAll("tr:not(.skel-row)").length === 1, "first event");
  await until(() => fake.state.calls.filter((c) => /events/.test(c.route) && c.headers["if-none-match"]).length >= 2, "conditional polls");
  assert.match(t.$("evUpdated").textContent, /^Updated /);
  assert.equal(t.$("evLiveText").textContent, "Live");
  fake.state.events.unshift(ev(2, "pin.failed"));
  await until(() => t.$("evRows").querySelectorAll("tr").length === 2, "new event without a reload");
  assert.ok(t.$("evRows").querySelector("tr.fresh"), "new row highlighted");
  assert.match(t.$("evNews").textContent, /1 new event/);
  t.$("evPause").click();
  assert.equal(t.$("evLiveText").textContent, "Paused");
  assert.equal(t.$("evPause").getAttribute("aria-pressed"), "true");
  const n = fake.state.calls.length;
  await tick(200);
  assert.equal(fake.state.calls.length, n, "no polls while paused");
  t.close();
});

test("dashboard deliveries: attempts, results and next retry show; 'Send again' resends; a 429 says when to retry", async () => {
  const fake = signedInWithProject({ deliveries: [
    { id: "dlv_00000000aAAAAAAAAAAAA", event: ev(1).id, type: "pin.verified", attempt: 2, ok: false, status: 503, at: "2026-12-23T10:02:00.000Z", ms: 120, next_retry_at: "2026-12-23T11:02:00.000Z", gave_up: false, how: "auto" },
    { id: "dlv_00000000bBBBBBBBBBBBB", event: ev(1).id, type: "pin.verified", attempt: 1, ok: false, status: 410, at: "2026-12-23T10:01:00.000Z", ms: 80, next_retry_at: null, gave_up: true, how: "auto" }] });
  fake.state.plan = "starter";   // live webhooks need a paid plan (402 on Free)
  const put = fake.handle("PUT", "/pinveil/api/v1/dash/projects/" + fake.state.projects[0].id + "/webhook", { "x-pinveil-csrf": "1" }, JSON.stringify({ mode: "live", url: "https://hooks.example.com/pv" }));
  assert.ok(!put || !put.status || put.status < 300, "webhook saved");
  const t = load("dashboard/index.html", { passkeys: true, fake, hash: "#events", before: (w) => { w.PV_POLL_MS = 40; } });
  await until(() => !t.$("v-events").hidden, "events view");
  t.d.querySelector('#evTab [data-tab="deliveries"]').click();
  await until(() => t.$("dlvRows").querySelectorAll("tr:not(.skel-row)").length === 2, "delivery rows");
  assert.ok(t.$("evPanel").hidden); assert.ok(!t.$("dlvPanel").hidden); assert.ok(t.$("evType").hidden);
  const text = t.$("dlvRows").textContent;
  assert.match(text, /Failed · HTTP 503/); assert.match(text, /Retry /); assert.match(text, /410 Gone/);
  const again = [...t.$("dlvRows").querySelectorAll("button")].find((b) => b.textContent === "Send again");
  assert.ok(again, "send again button");
  again.click();
  await until(() => t.$("dlvRows").querySelectorAll("tr").length === 3, "the resend shows up live");
  assert.match(t.$("dlvRows").textContent, /by hand/);
  fake.state.resendLimited = true;
  [...t.$("dlvRows").querySelectorAll("button")].find((b) => b.textContent === "Send again").click();
  await until(() => /try again in 60 seconds/.test(t.d.body.textContent), "rate-limit wording with the wait");
  t.close();
});

test("dashboard: live key roll needs the project name typed; test roll does not", async () => {
  const fake = signedInWithProject();
  const pid = fake.state.projects[0].id;
  for (const mode of ["test", "live"]) fake.handle("POST", `/pinveil/api/v1/dash/projects/${pid}/keys`, { "x-pinveil-csrf": "1" }, JSON.stringify({ mode }));
  const t = load("dashboard/index.html", { passkeys: true, fake, hash: "#keys" });
  const rollBtns = await until(() => { const b = [...t.d.querySelectorAll("#keysBox button")].filter((x) => x.textContent === "Roll secret key"); return b.length === 2 && b; }, "roll buttons");
  rollBtns[1].click();
  await until(() => t.$("dlgConfirm").open || t.$("dlgConfirm").hasAttribute("open"), "confirm dialog");
  assert.ok(!t.$("cfTypeWrap").classList.contains("hidden"), "type-to-confirm shown for live");
  assert.equal(t.$("cfGo").disabled, true);
  t.$("cfType").value = "Shop"; t.$("cfType").dispatchEvent(new t.w.Event("input"));
  assert.equal(t.$("cfGo").disabled, false);
  t.$("cfNo").click();
  rollBtns[0].click();
  await until(() => t.$("dlgConfirm").open || t.$("dlgConfirm").hasAttribute("open"), "confirm dialog (test)");
  assert.ok(t.$("cfTypeWrap").classList.contains("hidden"));
  t.close();
});

test("status: degraded webhooks read as delays; incidents render as plain text, newest first", async () => {
  const hostile = "<img src=x onerror=alert(1)>";
  const t = load("status/index.html", { fakeOpts: {
    health: { status: 200, body: { ok: true, status: "degraded", version: "2.1.0", store_ms: 9, checks: { store: "ok", secret: "ok", webhooks: "backlog" } } },
    incidents: { updated: "2026-12-23", incidents: [{ id: "inc_1", title: "Webhooks late " + hostile, status: "monitoring", impact: "minor", started: "2026-12-23T09:00:00Z", resolved: null,
      updates: [{ at: "2026-12-23T09:30:00Z", text: "Retries are catching up." }] }] } } });
  await until(() => t.$("statusTitle").textContent !== "Checking…", "status");
  assert.equal(t.$("statusTitle").textContent, "Working, with delays");
  assert.match(t.$("checks").textContent, /Webhook delivery\s*Delayed/);
  await until(() => /Webhooks late/.test(t.$("incidents").textContent), "incident");
  assert.equal(t.$("incidents").querySelector("img"), null, "no HTML from the file");
  assert.match(t.$("incidents").textContent, /Fixed, watching/);
  assert.match(t.$("incidents").textContent, /Retries are catching up/);
  t.close();
});

test("billing: offers link to the shared Kalpa checkout by region; a paid unlock left by the checkout starts the plan live", async () => {
  const fake = signedInWithProject();
  fake.state.region = "in";
  const t = load("dashboard/index.html", { passkeys: true, fake, hash: "#billing", before: (w) => {
    w.localStorage.setItem("kalpa-unlock:pinveil-starter", JSON.stringify({ item: "pinveil-starter", pid: "pay_ABCDEF123456", exp: Date.UTC(2027, 0, 23), sig: "good" }));
  } });
  await until(() => /Starter is on/.test(t.$("billMsg").textContent), "auto-activated from the checkout's unlock");
  assert.equal(fake.state.plan, "starter");
  await until(() => t.$("planName").textContent === "Starter", "plan card updated without a reload");
  assert.match(t.$("billState").textContent, /on Starter until/);
  const links = () => [...t.$("billOffers").querySelectorAll("a")].map((a) => [a.textContent, a.getAttribute("href")]);
  await until(() => links().some(([, h]) => h === "/apps/pay/pinveil-pro-in/"), "rupee offers from /api/region");
  assert.ok(links().some(([x, h]) => /Renew Starter · ₹999 a month/.test(x) && h === "/apps/pay/pinveil-starter-in/"), JSON.stringify(links()));
  assert.ok(t.$("billPeriodWrap").classList.contains("hidden"), "no yearly offer in rupees");
  // the same unlock is not sent again on the next check
  const n = fake.state.redeemed;
  t.$("billActivate").click();
  await until(() => /No payment found/.test(t.$("billMsg").textContent), "nothing left to apply");
  assert.equal(fake.state.redeemed, n);
  // switch to dollars, yearly
  t.$("billSwitch").click();
  t.d.querySelector('#billPeriod [data-period="year"]').click();
  assert.ok(links().some(([x, h]) => /Upgrade to Pro · \$490 a year/.test(x) && h === "/apps/pay/pinveil-pro-year-intl/"), JSON.stringify(links()));
  t.close();
});

test("billing: checkout switched off or a payment used elsewhere says so plainly; Free stays", async () => {
  const fake = signedInWithProject();
  fake.state.billingOff = true;
  const t = load("dashboard/index.html", { passkeys: true, fake, before: (w) => {
    w.localStorage.setItem("kalpa-unlock:pinveil-pro", JSON.stringify({ item: "pinveil-pro", pid: "pay_ZZZZZZ123456", exp: Date.UTC(2027, 0, 23), sig: "good" }));
  } });
  await until(() => /aren't switched on yet/.test(t.$("billMsg").textContent), "billing off message");
  assert.equal(fake.state.plan, "free");
  fake.state.billingOff = false; fake.state.usedElsewhere = true;
  t.$("billActivate").click();
  await until(() => /already upgraded another/.test(t.$("billMsg").textContent), "used elsewhere");
  assert.match(t.$("billState").textContent, /Free plan/);
  t.close();
});

test("sandbox timeline: Shuffle logs the session, a fresh layout per digit, each tap as a position, and the verdict; no digits", async () => {
  const t = load("index.html");
  assert.match(t.$("sbTimeline").textContent, /Nothing yet/);
  t.$("sbPin").value = "4071";
  t.$("sbForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await padReady(t.d, 0);
  for (const dgt of "4071") await tapDigit(t, dgt);
  await until(() => /POST \/verify: match/.test(t.$("sbTimeline").textContent), "verdict in the timeline");
  const lines = [...t.$("sbTimeline").querySelectorAll("li")].map((li) => li.textContent);
  assert.match(lines[0], /^\+0\.\d s.*made session …/);
  assert.equal(lines.filter((l) => /New layout drawn by the server for digit/.test(l)).length, 4);
  assert.equal(lines.filter((l) => /key position row \d, col \d sent/.test(l)).length, 4);
  assert.ok(lines.some((l) => /All 4 taps sent as key positions/.test(l)));
  assert.ok(!lines.join(" ").match(/\b4071\b/), "the PIN never appears");
  assert.ok(t.$("sbPair").classList.contains("hidden"), "no pairing badge outside Phone Veil");
  assert.equal(t.$("sbTimeline").getAttribute("aria-live"), "polite");
  t.close();
});

test("sandbox timeline: Phone Veil pairing badge goes waiting -> scanned -> paired live, with matching timeline lines", async () => {
  const t = load("index.html");
  t.d.querySelector('#sbModes [data-mode="veil"]').click();
  t.$("sbPin").value = "3906";
  t.$("sbForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => t.d.querySelector("#device .qr svg"), "QR code");
  assert.ok(!t.$("sbPair").classList.contains("hidden"));
  assert.equal(t.$("sbPair").dataset.pairing, "waiting");
  assert.match(t.$("sbTimeline").textContent, /Waiting for a phone to scan/);
  const ses = [...t.fake.state.sessions.values()].pop();
  t.fake.handle("POST", "/pinveil/api/v1/pair", {}, JSON.stringify({ s: ses.id, p: ses.pair.p }));
  await until(() => t.$("sbPair").dataset.pairing === "claimed", "badge: scanned", 6000);
  assert.match(t.$("sbPairText").textContent, /scanned/);
  [...t.d.querySelectorAll("#device button")].find((b) => b.textContent === "Codes match").click();
  await until(() => t.$("sbPair").dataset.pairing === "confirmed", "badge: paired");
  assert.match(t.$("sbTimeline").textContent, /Codes match\. Only the phone shows the layout/);
  for (const dgt of "3906") await tapDigit(t, dgt);
  await until(() => /POST \/verify: match/.test(t.$("sbTimeline").textContent), "verdict");
  t.close();
});

test("delete account: needs the account name typed, then deletes and signs out with a plain message", async () => {
  const fake = signedInWithProject();
  const t = load("dashboard/index.html", { passkeys: true, fake, hash: "#settings" });
  await until(() => !t.$("v-settings").hidden, "settings");
  t.$("delAcct").click();
  await until(() => t.$("dlgConfirm").hasAttribute("open"), "confirm");
  assert.equal(t.$("cfGo").disabled, true);
  t.$("cfType").value = "Test Shop"; t.$("cfType").dispatchEvent(new t.w.Event("input"));
  assert.equal(t.$("cfGo").disabled, false);
  t.$("cfGo").click();
  await until(() => fake.state.deleted === true, "deleted on the server");
  await until(() => !t.$("auth").classList.contains("hidden") && /deleted/.test(t.$("authMsg").textContent), "signed out with a message");
  t.close();
});
