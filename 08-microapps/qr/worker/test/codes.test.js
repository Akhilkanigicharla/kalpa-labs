// Dynamic codes: create, list + pages, edit, delete, free limit, Pro-only names and bulk, history, export.
import test from "node:test";
import assert from "node:assert/strict";
import { setup } from "./helpers.js";

test("create a code: random 7-letter short name, cleaned target and label, history noted", async () => {
  const { signup, code, call } = setup();
  const key = await signup();
  const { status, json } = await code(key, { target: "kalpalabs.in/menu", label: " మెనూ 🍛 " });
  assert.equal(status, 201);
  assert.match(json.slug, /^[A-Za-z0-9]{7}$/);
  assert.equal(json.target, "https://kalpalabs.in/menu");
  assert.equal(json.label, "మెనూ 🍛");
  const h = await (await call("GET", `/api/codes/${json.id}/history`, { key })).json();
  assert.deepEqual(h.items.map((e) => e.kind), ["created"]);
});

test("free plan: 3 codes, the 4th is a 402 that says the codes keep working", async () => {
  const { signup, code } = setup();
  const key = await signup();
  for (let i = 0; i < 3; i++) assert.equal((await code(key, { target: `example.com/${i}` })).status, 201);
  const r = await code(key, { target: "example.com/4" });
  assert.equal(r.status, 402);
  assert.equal(r.json.error, "free_limit");
  assert.match(r.json.message, /keep working/);
});

test("own short names are Pro only, must be valid and free, and deleted names are never reused", async () => {
  const { signup, code, makePro, call } = setup();
  const key = await signup();
  assert.equal((await code(key, { target: "example.com", slug: "cafe-menu" })).json.error, "pro_only");
  await makePro(key);
  const made = await code(key, { target: "example.com", slug: "Cafe-Menu" });
  assert.equal(made.status, 201);
  assert.equal(made.json.slug, "cafe-menu");
  assert.equal((await code(key, { target: "example.com", slug: "cafe-menu" })).status, 409);
  assert.equal((await code(key, { target: "example.com", slug: "api" })).status, 409);
  assert.equal((await code(key, { target: "example.com", slug: "a" })).json.error, "slug_bad");
  await call("DELETE", `/api/codes/${made.json.id}`, { key });
  const again = await code(key, { target: "example.com", slug: "cafe-menu" });
  assert.equal(again.status, 409, "a deleted name stays retired so printed codes can't be taken over");
  const other = await signup();
  await makePro(other);
  assert.equal((await code(other, { target: "evil.example.org", slug: "cafe-menu" })).status, 409);
});

test("bad targets come back as 400 with a plain message", async () => {
  const { signup, code } = setup();
  const key = await signup();
  for (const [t, e] of [["javascript:alert(1)", "target_scheme"], [`https://u:p${"@"}x.com`, "target_creds"], ["http://192.168.0.1", "target_private"],
    ["https://q.example/abc", "target_loop"], ["https://evil.example", "target_blocked"], ["upi://pay?pn=x", "target_bad"], ["", "target_empty"]]) {
    const r = await code(key, { target: t });
    assert.equal(r.status, 400, t);
    assert.equal(r.json.error, e, t);
    assert.ok(r.json.message.length > 10);
  }
});

test("list pages newest first with a cursor; a broken cursor is a 400", async () => {
  const { signup, code, makePro, call } = setup();
  const key = await signup();
  await makePro(key);
  for (let i = 0; i < 7; i++) await code(key, { target: `example.com/${i}`, label: `c${i}` });
  const seen = [];
  let next = "";
  let pages = 0;
  do {
    const r = await (await call("GET", `/api/codes?limit=3${next ? `&before=${encodeURIComponent(next)}` : ""}`, { key })).json();
    seen.push(...r.items.map((c) => c.label));
    next = r.next;
    pages++;
  } while (next && pages < 10);
  assert.equal(pages, 3);
  assert.equal(new Set(seen).size, 7, "no code twice, none missed");
  assert.equal((await call("GET", "/api/codes?before=garbage", { key })).status, 400);
  assert.equal((await call("GET", "/api/codes?before=1|x' OR 1=1--", { key })).status, 400);
  const big = await (await call("GET", "/api/codes?limit=100000", { key })).json();
  assert.equal(big.items.length, 7);
});

test("accounts never see each other's codes", async () => {
  const { signup, code, call } = setup();
  const a = await signup();
  const b = await signup();
  const c = (await code(a, { target: "example.com" })).json;
  assert.equal((await (await call("GET", "/api/codes", { key: b })).json()).items.length, 0);
  assert.equal((await call("PATCH", `/api/codes/${c.id}`, { key: b, body: { target: "evil.org" } })).status, 404);
  assert.equal((await call("DELETE", `/api/codes/${c.id}`, { key: b })).status, 404);
  assert.equal((await call("GET", `/api/codes/${c.id}/stats`, { key: b })).status, 404);
  assert.equal((await call("GET", `/api/codes/${c.id}/history`, { key: b })).status, 404);
});

test("re-pointing: new target, 7-day check page by default, history keeps old and new", async () => {
  const { signup, code, call } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com/old" })).json;
  const r = await (await call("PATCH", `/api/codes/${c.id}`, { key, body: { target: "example.com/new", label: "Menu" } })).json();
  assert.equal(r.target, "https://example.com/new");
  assert.ok(r.check_until > Date.now() + 6.9 * 86_400_000);
  const h = await (await call("GET", `/api/codes/${c.id}/history`, { key })).json();
  assert.ok(h.items.some((e) => e.kind === "repointed" && e.detail.includes("/old") && e.detail.includes("/new")));
  assert.ok(h.items.some((e) => e.kind === "relabelled"));
  const off = await (await call("PATCH", `/api/codes/${c.id}`, { key, body: { check: false } })).json();
  assert.equal(off.check_until, 0, "the owner can switch the check page off");
  const bad = await call("PATCH", `/api/codes/${c.id}`, { key, body: { target: "javascript:alert(1)" } });
  assert.equal(bad.status, 400);
});

test("when Pro ends: codes keep working, editing pauses above the free limit, deleting still works", async () => {
  const { signup, code, call, makePro } = setup();
  const key = await signup();
  await makePro(key);
  const made = [];
  for (let i = 0; i < 5; i++) made.push((await code(key, { target: `example.com/${i}` })).json);
  await makePro(key, Date.now() - 1000);
  const r = await call("PATCH", `/api/codes/${made[0].id}`, { key, body: { target: "example.com/x" } });
  assert.equal(r.status, 402);
  assert.match((await r.json()).message, /Every code still works/);
  const scan = await call("GET", `/${made[4].slug}`);
  assert.equal(scan.status, 302);
  assert.equal(scan.headers.get("Location"), "https://example.com/4");
  assert.equal((await call("DELETE", `/api/codes/${made[0].id}`, { key })).status, 200);
  assert.equal((await call("DELETE", `/api/codes/${made[1].id}`, { key })).status, 200);
  assert.equal((await call("PATCH", `/api/codes/${made[2].id}`, { key, body: { label: "ok" } })).status, 200, "back at 3, editing works again");
});

test("switched-off codes can't be edited by their owner", async () => {
  const { signup, code, call, db } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com" })).json;
  db.raw.prepare("UPDATE codes SET disabled = 1 WHERE id = ?").run(c.id);
  assert.equal((await call("PATCH", `/api/codes/${c.id}`, { key, body: { target: "example.org" } })).status, 423);
});

test("delete removes the code, its scans and old links from history", async () => {
  const { signup, code, call, db } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com/secret-path" })).json;
  db.raw.prepare("INSERT INTO scans (code_id, day, country, device, n) VALUES (?, '2026-12-01', 'IN', 'mobile', 2)").run(c.id);
  assert.deepEqual(await (await call("DELETE", `/api/codes/${c.id}`, { key })).json(), { deleted: c.id });
  assert.equal(db.row("SELECT COUNT(*) AS n FROM scans").n, 0);
  assert.equal(db.row("SELECT COUNT(*) AS n FROM events WHERE detail LIKE '%secret-path%'").n, 0);
  assert.equal((await call("GET", `/${c.slug}`)).status, 404);
  assert.equal((await call("DELETE", `/api/codes/${c.id}`, { key })).status, 404);
});

test("bulk (Pro): good rows made in one batch, bad rows listed by row number, 500 at most", async () => {
  const { signup, call, makePro, db } = setup();
  const key = await signup();
  const free = await call("POST", "/api/codes/bulk", { key, body: { rows: [{ target: "example.com" }] } });
  assert.equal(free.status, 402);
  await makePro(key);
  const rows = Array.from({ length: 500 }, (_, i) => ({ target: `example.com/${i}`, label: `Table ${i} 🍛` }));
  rows[3] = { target: "javascript:alert(1)" };
  rows[7] = null;
  rows[9] = { target: "http://10.0.0.1" };
  const before = db.queries;
  const r = await call("POST", "/api/codes/bulk", { key, body: { rows } });
  assert.equal(r.status, 201);
  assert.ok(db.queries - before < 20, `bulk used ${db.queries - before} database calls; the free plan allows ~50`);
  const j = await r.json();
  assert.equal(j.created.length, 497);
  assert.deepEqual(j.failed.map((f) => f.row), [4, 8, 10]);
  assert.equal(db.row("SELECT COUNT(*) AS n FROM codes").n, 497);
  assert.equal(db.row("SELECT COUNT(*) AS n FROM events WHERE kind = 'created'").n, 497);
  assert.equal((await call("POST", "/api/codes/bulk", { key, body: { rows: Array(501).fill({ target: "example.com" }) } })).status, 413);
  assert.equal((await call("POST", "/api/codes/bulk", { key, body: { rows: [] } })).status, 400);
  assert.equal((await call("POST", "/api/codes/bulk", { key, body: { rows: "nope" } })).status, 400);
});

test("CSV export: every code, formula injection neutralised", async () => {
  const { signup, code, call, makePro, db } = setup();
  const key = await signup();
  await makePro(key);
  await code(key, { target: "example.com/a", label: "=HYPERLINK(\"http://evil\")" });
  await code(key, { target: "example.com/b", label: "+91 menu, \"quoted\"" });
  await code(key, { target: "example.com/c", label: "@SUM(A1)" });
  const before = db.queries;
  const r = await call("GET", "/api/export", { key });
  assert.ok(db.queries - before < 6);
  assert.equal(r.status, 200);
  assert.match(r.headers.get("Content-Type"), /text\/csv/);
  assert.match(r.headers.get("Content-Disposition"), /attachment; filename="kalpa-qr-codes.csv"/);
  const text = await r.text();
  const lines = text.trim().split("\r\n");
  assert.equal(lines[0], "short_link,target,label,created_utc,switched_off");
  assert.equal(lines.length, 4);
  assert.ok(text.includes(`"'=HYPERLINK(""http://evil"")"`));
  assert.ok(text.includes(`"'+91 menu, ""quoted"""`));
  assert.ok(text.includes("'@SUM(A1)"));
  assert.ok(lines.slice(1).every((l) => l.startsWith("https://q.example/")));
});

test("the free limit holds even when many creates arrive at once", async () => {
  const { signup, code, db } = setup();
  const key = await signup();
  const all = await Promise.all(Array.from({ length: 8 }, (_, i) => code(key, { target: `example.com/${i}` })));
  assert.equal(all.filter((r) => r.status === 201).length, 3);
  assert.equal(db.row("SELECT COUNT(*) AS n FROM codes").n, 3);
});
