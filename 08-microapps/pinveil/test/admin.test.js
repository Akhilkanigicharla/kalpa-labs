// Owner admin page (admin/index.html, ENG 146-147, admin-page-12) in jsdom against the fake API: the token gate, the
// customer list with search, the read-only view, pause with a confirm and a reason, plan by hand, the sign-in help link,
// errors with the customer, switches without a deploy, and the admin log. Nothing is drawn with innerHTML.
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { load, until, createFake } = require("./helpers.js");
const TOKEN = "a".repeat(40);

test("admin: a short or wrong token is refused; the right one opens the page and stays for this tab only", async () => {
  const fake = createFake({ adminToken: TOKEN });
  const t = load("admin/index.html", { fake });
  assert.ok(t.$("app").classList.contains("hidden"));
  t.$("tokenIn").value = "short";
  t.$("tokenForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  assert.match(t.$("tokenErr").textContent, /at least 32/);
  t.$("tokenIn").value = "b".repeat(40);
  t.$("tokenForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => /wasn't accepted/.test(t.$("tokenErr").textContent), "wrong token");
  t.$("tokenIn").value = TOKEN;
  t.$("tokenForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => !t.$("app").classList.contains("hidden"), "admin opens");
  assert.equal(t.w.sessionStorage.getItem("pinveil-admin-token"), TOKEN);
  assert.equal(t.w.localStorage.getItem("pinveil-admin-token"), null, "never in localStorage");
  t.$("lockBtn").click();
  assert.equal(t.w.sessionStorage.getItem("pinveil-admin-token"), null);
  assert.ok(!t.$("tokenForm").classList.contains("hidden"));
  t.close();
});

test("admin: customers, search, read-only view, pause with reason, plan by hand, sign-in help, errors, switches, log", async () => {
  const fake = createFake({ adminToken: TOKEN });
  const t = load("admin/index.html", { fake, before: (w) => w.sessionStorage.setItem("pinveil-admin-token", TOKEN) });
  await until(() => t.$("custRows").querySelectorAll("tr:not(.skel-row)").length === 2, "customer rows");
  assert.match(t.$("custRows").textContent, /Corner Gym/); assert.match(t.$("custRows").textContent, /never/, "last seen never");
  t.$("searchIn").value = "café";
  t.$("searchForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => t.$("custRows").querySelectorAll("tr:not(.skel-row)").length === 1, "search");
  t.$("searchIn").value = "";
  t.$("searchForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => t.$("custRows").querySelectorAll("tr:not(.skel-row)").length === 2, "all again");
  [...t.$("custRows").querySelectorAll("button")][0].click();
  await until(() => t.$("detH").textContent === "Corner Gym", "detail");
  assert.match(t.$("detProjects").textContent, /Front desk.*12 live, 40 test/);
  assert.equal(fake.state.adminLog[0].action, "viewed_as_customer");
  // pause needs a confirm; the reason goes to the log
  t.$("blockBtn").click();
  await until(() => t.$("dlgConfirm").hasAttribute("open"), "confirm");
  t.$("cfReason").value = "chargeback";
  t.$("cfGo").click();
  await until(() => fake.state.customers[0].blocked === true, "paused");
  assert.equal(fake.state.adminLog.find((x) => x.action === "blocked").reason, "chargeback");
  await until(() => t.$("blockBtn").textContent === "Unpause account", "button flips");
  // plan by hand
  t.$("planSel").value = "pro";
  t.$("planForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => fake.state.customers[0].plan === "pro", "plan set");
  // sign-in help link shown once, copyable
  t.$("helpBtn").click();
  await until(() => !t.$("helpOut").classList.contains("hidden"), "help link");
  assert.match(t.$("helpLink").textContent, /#recover=pvr_/);
  // errors list names the customer
  assert.match(t.$("errList").textContent, /dash\/projects\/:id\/usage: blob read failed \(customer own_a/);
  // switches: pausing asks first, switching on doesn't
  const sw = () => [...t.$("switches").querySelectorAll("button[role=switch]")];
  await until(() => sw().length === 4, "switches drawn");
  sw()[0].click();
  await until(() => t.$("dlgConfirm").hasAttribute("open"), "confirm pause");
  t.$("cfGo").click();
  await until(() => fake.state.switches.sessions === false, "sessions paused");
  await until(() => sw()[0].getAttribute("aria-checked") === "false", "switch shows paused");
  sw()[0].click();
  await until(() => fake.state.switches.sessions === true, "sessions back on without a confirm");
  await until(() => /switches/.test(t.$("logList").textContent), "log shows switches");
  // backup: collected and offered as a download
  t.w.URL.createObjectURL = () => "blob:pinveil-test"; t.w.URL.revokeObjectURL = () => {};
  t.$("bkBtn").click();
  await until(() => /Saved 2 records/.test(t.$("bkMsg").textContent), "backup saved");
  assert.equal(fake.state.adminLog[0].action, "backup");
  assert.equal(t.d.querySelector("script:not([src]):not([type])"), null, "no inline scripts");
  t.close();
});

test("admin: when the site has no admin token the page says so plainly", async () => {
  const fake = createFake({});
  const t = load("admin/index.html", { fake });
  t.$("tokenIn").value = TOKEN;
  t.$("tokenForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => /isn't switched on/.test(t.$("tokenErr").textContent), "404 explained");
  t.close();
});
