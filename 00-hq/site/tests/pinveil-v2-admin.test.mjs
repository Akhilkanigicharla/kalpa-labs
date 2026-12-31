// PinVeil owner admin (/admin/*, ENG 146-147, admin-page-12): the lock (token on every call, 404 when unset, wrong tokens
// limited), customer list + search + last seen + plan, the read-only view logged first, block/unblock (dashboard and new
// sessions refused), plan set by hand, sign-in help (one-time passkey link), errors with the customer who hit them, feature
// off switches without a deploy (sessions, demo, sign-ups, webhooks), and the admin log.
import test from "node:test";
import assert from "node:assert/strict";
import { env0, signUp, dash, newProject, authenticator, credId, jar } from "./pinveil-v2-dash-helpers.mjs";
import { call, seedProject, T0 } from "./pinveil-v2-helpers.mjs";
import { _resetSwitches } from "../netlify/functions/_pinveil/admin.mjs";

const TOKEN = "t".repeat(40);
const adm = (env, method, path, body) => call(env, method, "admin/" + path, { body, headers: { authorization: "Bearer " + TOKEN } });
const withAdmin = () => { const e = env0(); e.deps.adminToken = TOKEN; _resetSwitches(); return e; };

test("admin lock: unset token = 404, wrong or missing token = 401, then 429 after 10 wrong tries", async () => {
  const off = env0(); _resetSwitches();
  assert.equal((await call(off, "GET", "admin/owners", { headers: { authorization: "Bearer " + TOKEN } })).status, 404);
  const env = withAdmin();
  assert.equal((await call(env, "GET", "admin/owners")).status, 401);
  let last;
  for (let i = 0; i < 11; i++) last = await call(env, "GET", "admin/owners", { headers: { authorization: "Bearer " + "x".repeat(40) } });
  assert.equal(last.status, 429);
  assert.equal((await adm(env, "GET", "owners")).status, 200, "the right token still works");
});

test("admin: customers listed newest first with joined, last seen, plan; search by name; view is logged before it shows", async () => {
  const env = withAdmin();
  const a = await signUp(env, "Asha's Café"); await newProject(env, a.j, "Front desk");
  const later = { ...env, now: T0 + 60_000 };
  await signUp(later, "Corner Gym");
  const list = await adm(env, "GET", "owners");
  assert.equal(list.status, 200); assert.equal(list.data.total, 2);
  assert.equal(list.data.data[0].name, "Corner Gym");
  assert.ok(list.data.data.every((o) => o.created && o.last_seen && o.plan === "free" && !("creds" in o) && !("uid" in o)));
  const found = await adm(env, "GET", "owners?q=" + encodeURIComponent("café"));
  assert.deepEqual(found.data.data.map((o) => o.name), ["Asha's Café"]);
  const oid = found.data.data[0].id;
  const view = await adm(env, "GET", "owners/" + oid);
  assert.equal(view.data.projects[0].name, "Front desk");
  assert.equal(view.data.projects[0].usage_this_month.live, 0);
  assert.ok(!JSON.stringify(view.data).includes("pub:"), "no passkey public keys");
  const log = await adm(env, "GET", "log");
  assert.equal(log.data.data[0].action, "viewed_as_customer"); assert.equal(log.data.data[0].owner, oid);
  assert.equal((await adm(env, "GET", "owners/own_nope")).status, 404);
});

test("admin: block pauses the dashboard and new PIN sessions; unblock restores; both logged", async () => {
  const env = withAdmin();
  const s = await seedProject(env, { mode: "test" });
  await call(env, "POST", "accounts", { body: { user: "cust_1", pin: "4821" }, headers: s.auth });
  assert.equal((await adm(env, "POST", `owners/${s.oid}/block`, { blocked: true, reason: "chargeback" })).data.blocked, true);
  const ses = await call(env, "POST", "sessions", { body: { user: "cust_1", mode: "shuffle" }, headers: s.auth });
  assert.equal(ses.status, 403); assert.equal(ses.data.error.code, "account_paused");
  await adm(env, "POST", `owners/${s.oid}/block`, { blocked: false });
  assert.equal((await call(env, "POST", "sessions", { body: { user: "cust_1", mode: "shuffle" }, headers: s.auth })).status, 200);
  const acts = (await adm(env, "GET", "log")).data.data.map((x) => x.action);
  assert.deepEqual(acts.slice(0, 2), ["unblocked", "blocked"]);
  // a blocked owner's dashboard says so
  const o = await signUp(env, "Paused shop");
  await adm(env, "POST", `owners/${o.owner.id}/block`, { blocked: true });
  const me = await dash(env, o.j, "GET", "me");
  assert.equal(me.status, 403); assert.equal(me.data.error.code, "account_paused");
});

test("admin: plan set by hand (e.g. after a refund ends it) and validated", async () => {
  const env = withAdmin();
  const { j, owner } = await signUp(env);
  const until = new Date(T0 + 30 * 86_400_000).toISOString();
  assert.equal((await adm(env, "POST", `owners/${owner.id}/plan`, { plan: "pro", until })).data.plan, "pro");
  assert.equal((await dash(env, j, "GET", "plan")).data.plan, "pro");
  assert.equal((await adm(env, "POST", `owners/${owner.id}/plan`, { plan: "gold" })).status, 400);
  assert.equal((await adm(env, "POST", `owners/${owner.id}/plan`, { plan: "pro", until: "2001-01-01" })).status, 400);
  await adm(env, "POST", `owners/${owner.id}/plan`, { plan: "free" });
  assert.equal((await dash(env, j, "GET", "plan")).data.plan, "free");
});

test("admin sign-in help: a one-time link lets the customer add a new passkey once, for 30 minutes", async () => {
  const env = withAdmin();
  const { owner } = await signUp(env, "Lost phone shop");
  const r = await adm(env, "POST", `owners/${owner.id}/recovery`);
  const token = r.data.link.split("#recover=")[1];
  assert.match(token, /^pvr_/);
  const j = {}, id = credId();
  const o = await dash(env, j, "POST", "register/options", { body: { recovery: token } }); jar(o, j);
  assert.equal(o.status, 200, JSON.stringify(o.data));
  const v = await dash(env, j, "POST", "register/verify", { body: { response: authenticator(id).register(o.data.challenge) } });
  assert.equal(v.status, 200, JSON.stringify(v.data)); assert.equal(v.data.owner.id, owner.id);
  assert.equal(v.data.owner.passkeys.length, 2);
  const again = await dash(env, {}, "POST", "register/options", { body: { recovery: token } });
  assert.equal(again.status, 410, "used once");
  const r2 = await adm(env, "POST", `owners/${owner.id}/recovery`);
  const late = { ...env, now: T0 + 31 * 60_000 };
  assert.equal((await dash(late, {}, "POST", "register/options", { body: { recovery: r2.data.link.split("#recover=")[1] } })).status, 410, "expired");
  assert.equal((await dash(env, {}, "POST", "register/options", { body: { recovery: "nope" } })).status, 400);
});

test("admin switches: sessions, demo and sign-ups answer a plain 503 'paused' without a deploy; webhooks wait; all logged", async () => {
  const env = withAdmin();
  const s = await seedProject(env, { mode: "test" });
  await call(env, "POST", "accounts", { body: { user: "cust_1", pin: "4821" }, headers: s.auth });
  const put = await adm(env, "PUT", "switches", { sessions: false, demo: false, signups: false });
  assert.deepEqual(put.data, { sessions: false, demo: false, signups: false, webhooks: true });
  const ses = await call(env, "POST", "sessions", { body: { user: "cust_1", mode: "shuffle" }, headers: s.auth });
  assert.equal(ses.status, 503); assert.equal(ses.data.error.code, "paused"); assert.match(ses.data.error.message, /another way/);
  assert.equal((await call(env, "POST", "demo/enrol", { body: { pin: "4821" } })).data.error.code, "paused");
  assert.equal((await call(env, "POST", "dash/register/options", { body: { name: "New" }, headers: { "x-pinveil-csrf": "1" } })).data.error.code, "paused");
  assert.equal((await adm(env, "PUT", "switches", { sessions: "no" })).status, 400);
  await adm(env, "PUT", "switches", { sessions: true, demo: true, signups: true });
  assert.equal((await call(env, "POST", "sessions", { body: { user: "cust_1", mode: "shuffle" }, headers: s.auth })).status, 200);
  assert.equal((await adm(env, "GET", "log")).data.data.filter((x) => x.action === "switches").length, 2, "the refused change is not logged as done");
  await adm(env, "PUT", "switches", { webhooks: false });
  assert.equal((await adm(env, "GET", "switches")).data.webhooks, false);
  await adm(env, "PUT", "switches", { webhooks: true });
  _resetSwitches();
});

test("admin errors: an unexpected server error is listed with the route pattern and the customer, never the body", async () => {
  const env = withAdmin();
  const { j, owner } = await signUp(env);
  const p = await newProject(env, j);
  const store = env.store, get = store.get.bind(store);
  store.get = async (k, o) => { if (String(k).startsWith("use/")) throw new Error("blob read failed"); return get(k, o); };
  const r = await dash(env, j, "GET", `projects/${p}/usage`);
  store.get = get;
  assert.equal(r.status, 500);
  const errs = await adm(env, "GET", "errors");
  assert.ok(errs.data.data.some((e) => e.route === "dash/projects/:id/usage" && e.owner === owner.id && /blob read failed/.test(e.message)), JSON.stringify(errs.data));
});

test("delete account (ENG 118): the name must be typed; keys, passkeys, projects, PIN records, events and the owner are gone", async () => {
  const env = withAdmin();
  const { j, owner, id } = await signUp(env, "Gone Shop");
  const pid = await newProject(env, j, "Desk");
  const k = await dash(env, j, "POST", `projects/${pid}/keys`, { body: { mode: "test" } });
  const sk = { authorization: "Bearer " + k.data.secret_key };
  await dash(env, j, "PUT", `projects/${pid}/origins`, { body: { origins: ["https://desk.example"] } });
  assert.equal((await call(env, "POST", "accounts", { body: { user: "cust_1", pin: "4821" }, headers: sk })).status, 200);
  assert.equal((await dash(env, j, "DELETE", "account", { body: { confirm: "Wrong" } })).status, 400);
  const del = await dash(env, j, "DELETE", "account", { body: { confirm: "Gone Shop" } });
  assert.equal(del.status, 200); assert.equal(del.data.projects, 1);
  assert.match(del.headers.get("set-cookie"), /Max-Age=0/);
  const left = (await env.store.list({ prefix: "" })).blobs.map((b) => b.key);
  for (const bad of ["owner/" + owner.id, "proj/" + pid, "acct/" + pid, "aud/" + owner.id, "evt/" + pid])
    assert.ok(!left.some((x) => x.startsWith(bad)), bad + " still stored: " + left.filter((x) => x.startsWith(bad)).join());
  assert.equal((await call(env, "POST", "accounts", { body: { user: "cust_2", pin: "4821" }, headers: sk })).status, 401, "keys no longer work");
  assert.equal((await dash(env, j, "GET", "me")).status, 401, "signed out");
  assert.ok(id);
});

test("admin backup (ENG 13): pages through accounts, projects, keys and PIN records, never events; restoring it brings an account back", async () => {
  const env = withAdmin();
  const s = await seedProject(env, { mode: "test" });
  await call(env, "POST", "accounts", { body: { user: "cust_1", pin: "4821" }, headers: s.auth });
  const b = await adm(env, "GET", "backup");
  assert.equal(b.status, 200); assert.equal(b.data.format, "pinveil-backup-1");
  const keys = Object.keys(b.data.items);
  for (const want of ["owner/" + s.oid, "proj/" + s.pid]) assert.ok(keys.includes(want), want);
  assert.ok(keys.some((k) => k.startsWith("acct/")) && keys.some((k) => k.startsWith("key/")));
  assert.ok(!keys.some((k) => /^(evt|dlv|ses|dses|chal|use)\//.test(k)));
  assert.ok(!JSON.stringify(b.data).includes('"4821"'), "no PIN in clear");
  assert.equal((await adm(env, "GET", "log")).data.data[0].action, "backup");
  // restore into an empty store: the business key and the PIN work again
  const fresh = withAdmin();
  for (const [k, v] of Object.entries(b.data.items)) await fresh.store.setJSON(k, v);
  assert.equal((await call(fresh, "POST", "sessions", { body: { user: "cust_1", mode: "shuffle" }, headers: s.auth })).status, 200);
});

test("restore script: dry run counts, --write restores without overwriting newer records", async () => {
  const { restore } = await import("../../../08-microapps/pinveil/dev/restore-backup.mjs");
  const env = withAdmin();
  const s = await seedProject(env, { mode: "test" });
  const b = (await adm(env, "GET", "backup")).data;
  const fresh = withAdmin();
  assert.equal((await restore(fresh.store, b)).written, 0, "dry run writes nothing");
  await fresh.store.setJSON("owner/" + s.oid, { id: s.oid, name: "Newer name" });
  const r = await restore(fresh.store, b, { write: true });
  assert.ok(r.written > 0); assert.equal(r.kept, 1);
  assert.equal((await fresh.store.get("owner/" + s.oid, { type: "json" })).name, "Newer name");
  await assert.rejects(() => restore(fresh.store, { format: "x" }), /Not a PinVeil backup/);
});
