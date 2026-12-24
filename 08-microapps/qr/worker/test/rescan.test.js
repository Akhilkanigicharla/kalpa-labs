// Nightly fraud re-scan (tools/rescan.mjs): list reading, host matching, and a full run against the real Worker.
import test from "node:test";
import assert from "node:assert/strict";
import { hostOf, listed, parseFeed, run } from "../../tools/rescan.mjs";
import { ADMIN, setup } from "./helpers.js";

test("lists: hosts, hosts-file lines, URLs, comments; whole platforms never listed", () => {
  const s = parseFeed("# comment\n! adblock\nBad.Example\n0.0.0.0 evil.test\nhttps://phish.example.org/login?x=1\n\ngithub.io\nnot a host\nlocalhost\n");
  assert.deepEqual([...s].sort(), ["bad.example", "evil.test", "phish.example.org"]);
});

test("matching: exact host or a parent domain, web links only", () => {
  const bad = new Set(["bad.example"]);
  assert.ok(listed(hostOf("https://bad.example/x"), bad));
  assert.ok(listed(hostOf("https://login.BAD.example./x"), bad));
  assert.ok(!listed(hostOf("https://notbad.example/"), bad));
  assert.ok(!listed(hostOf("https://example/"), bad));
  assert.equal(hostOf("upi://pay?pa=a@b"), null);
  assert.equal(hostOf("tel:+911234"), null);
  assert.ok(!listed(null, bad));
});

test("a full run pages through codes and flags only the bad ones; dry run flags nothing", async () => {
  const w = setup({ BLOCKED_HOSTS: "" });
  const key = await w.signup();
  await w.makePro(key);
  for (let i = 0; i < 4; i++) await w.code(key, { target: `https://shop${i}.example.com/` });
  const bad = (await w.code(key, { target: "https://pay.bad.example/upi" })).json;
  const off = (await w.code(key, { target: "https://bad.example/" })).json;
  await w.call("POST", "/api/admin/off", { headers: { Authorization: `Bearer ${ADMIN}` }, body: { slug: off.slug } });
  const fetchImpl = async (url, init = {}) => {
    if (url.startsWith("https://feed.test/")) return new Response("bad.example\n");
    const u = new URL(url);
    return w.call(init.method || "GET", u.pathname + u.search, { headers: init.headers, body: init.body ? JSON.parse(init.body) : undefined });
  };
  const logs = [];
  const dry = await run({ api: "https://q.example", token: ADMIN, feeds: ["https://feed.test/list.txt"], dry: true, fetchImpl, log: (s) => logs.push(s) });
  assert.deepEqual(dry.hits, [bad.slug], "switched-off codes are not re-checked");
  assert.equal(w.db.row("SELECT COUNT(*) AS n FROM codes WHERE flagged = 1").n, 0);
  const real = await run({ api: "https://q.example", token: ADMIN, feeds: ["https://feed.test/list.txt"], fetchImpl, log: (s) => logs.push(s) });
  assert.equal(real.flagged, 1);
  assert.equal(w.db.row("SELECT slug FROM codes WHERE flagged = 1").slug, bad.slug);
  assert.ok(!logs.join("\n").includes("pay.bad.example/upi"), "logs never print the links");
});

test("no readable list stops the run with an error; a wrong token is an error, not a silent pass", async () => {
  await assert.rejects(run({ api: "https://q.example", token: "x", feeds: ["https://feed.test/x"], fetchImpl: async () => new Response("", { status: 503 }), log() {} }), /No list/);
  const w = setup();
  const fetchImpl = async (url, init = {}) => (url.startsWith("https://feed.test/") ? new Response("bad.example\n")
    : w.call("GET", new URL(url).pathname, { headers: init.headers }));
  await assert.rejects(run({ api: "https://q.example", token: "wrong", feeds: ["https://feed.test/x"], fetchImpl, log() {} }), /404/);
});
