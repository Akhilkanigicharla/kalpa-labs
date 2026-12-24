// Kalpa QR Pro dashboard, the parts that need no browser: CSV reading, the API client (time limit, retries,
// error words), the three languages having the same words, and page wiring (scripts, CSP, payments switch).
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const C = require("../src/dyn/config.js");
const X = require("../src/dyn/i18n.js");
const csv = require("../src/dyn/csv.js");
const { call, says, ApiError } = require("../src/dyn/api.js");
const read = (f) => fs.readFileSync(path.join(__dirname, "..", f), "utf8");

test("CSV: header row, quotes, commas and newlines inside quotes, BOM, CRLF, semicolons, blank rows", () => {
  const p = csv.parse('\uFEFFlink,name\r\nexample.com/a,"Table 1, window"\r\n\r\n"example.com/b","He said ""hi"""\r\n,no link\r\nexample.com/c,"two\nlines"\r\n');
  assert.deepStrictEqual(p.rows, [{ target: "example.com/a", label: "Table 1, window" }, { target: "example.com/b", label: 'He said "hi"' }, { target: "example.com/c", label: "two\nlines" }]);
  assert.strictEqual(p.skipped, 1);
  assert.deepStrictEqual(csv.parse("example.com/x;మెనూ 🍛\nexample.com/y;मेन्यू").rows.map((r) => r.label), ["మెనూ 🍛", "मेन्यू"]);
  assert.deepStrictEqual(csv.parse("=cmd|' /C calc'!A0,x").rows[0].target, "=cmd|' /C calc'!A0", "kept as text; the server refuses it as a link");
  const big = csv.parse(Array.from({ length: 520 }, (_, i) => `example.com/${i},n${i}`).join("\n"), 500);
  assert.strictEqual(big.rows.length, 500);
  assert.strictEqual(big.over, 20);
  assert.strictEqual(csv.parse("").rows.length, 0);
});

const ok = (body, status = 200) => async () => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

test("API: sends the key as a Bearer header, JSON body, no cookies, to the configured Worker", async () => {
  let seen;
  const r = await call("POST", "/api/codes", { key: "kq_x", body: { target: "a" } }, async (url, init) => { seen = { url, init }; return new Response('{"id":"1"}'); });
  assert.deepStrictEqual(r, { id: "1" });
  assert.strictEqual(seen.url, C.API + "/api/codes");
  assert.strictEqual(seen.init.headers.Authorization, "Bearer kq_x");
  assert.strictEqual(seen.init.credentials, "omit");
  assert.ok(seen.init.signal, "every call has a time limit");
});

test("API: reads retry twice on a lost connection or 5xx; writes and 4xx never retry", async () => {
  let n = 0;
  const flaky = async () => { n++; if (n < 3) throw new TypeError("Failed to fetch"); return new Response('{"ok":true}'); };
  assert.deepStrictEqual(await call("GET", "/api/me", {}, flaky), { ok: true });
  assert.strictEqual(n, 3);
  n = 0;
  await assert.rejects(call("POST", "/api/codes", { body: {} }, async () => { n++; throw new TypeError("x"); }), (e) => e.code === "offline");
  assert.strictEqual(n, 1, "a write is never sent twice by itself");
  n = 0;
  await assert.rejects(call("GET", "/api/me", {}, async () => { n++; return new Response('{"error":"bad_key","message":"nope"}', { status: 401 }); }), (e) => e.status === 401 && e.code === "bad_key");
  assert.strictEqual(n, 1);
  n = 0;
  await assert.rejects(call("GET", "/api/me", {}, async () => { n++; return new Response("<html>", { status: 502 }); }), (e) => e.code === "server");
  assert.strictEqual(n, 3);
});

test("API: error words come from our own translations, else the server's plain message", () => {
  const t = X.T.te;
  assert.strictEqual(says(new ApiError(0, "offline"), t), t.e.offline);
  assert.strictEqual(says(new ApiError(402, "free_limit", "x"), t), t.e.free_limit);
  assert.strictEqual(says(new ApiError(400, "target_scheme", "Codes can open web links only."), t), "Codes can open web links only.");
  assert.strictEqual(says(new ApiError(503, "busy"), t), t.e.server);
  assert.strictEqual(says(new Error("boom"), t), t.e.server);
});

test("Telugu and Hindi have every English word, with the same {gaps}", () => {
  const keys = (o, p = "") => Object.keys(o).flatMap((k) => (typeof o[k] === "object" ? keys(o[k], `${p}${k}.`) : [`${p}${k}`]));
  const en = keys(X.T.en).sort();
  const val = (o, k) => k.split(".").reduce((a, b) => a[b], o);
  for (const l of ["te", "hi"]) {
    assert.deepStrictEqual(keys(X.T[l]).sort(), en, l);
    for (const k of en) assert.deepStrictEqual((val(X.T[l], k).match(/\{\w+\}/g) || []).sort(), (val(X.T.en, k).match(/\{\w+\}/g) || []).sort(), `${l} ${k}`);
  }
  assert.strictEqual(X.fmt("{n} of {max}", { n: 2, max: 3 }), "2 of 3");
});

test("page wiring: every script loads, CSP lets the page reach only the Worker, payments switched off, no innerHTML", () => {
  const html = read("dynamic.html");
  for (const f of fs.readdirSync(path.join(__dirname, "../src/dyn"))) assert.ok(html.includes(`src="src/dyn/${f}"`), f);
  assert.match(html, new RegExp(`connect-src 'self' ${C.API.replace(/\./g, "\\.")};`));
  assert.match(read("netlify.toml"), new RegExp(`connect-src 'self' ${C.API.replace(/\./g, "\\.")};`));
  assert.match(read("index.html"), /connect-src 'none'/, "the free maker still sends nothing anywhere");
  assert.match(html, /<meta name="robots" content="noindex">/);
  assert.doesNotMatch(html, /<script>|\son[a-z]+="/i, "no inline scripts or handlers");
  assert.strictEqual(C.PAYMENTS, false, "Get Pro stays hidden until Akhil says go");
  for (const f of fs.readdirSync(path.join(__dirname, "../src/dyn"))) assert.doesNotMatch(read(`src/dyn/${f}`), /innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(/, f);
  for (const f of fs.readdirSync(path.join(__dirname, "../src/dyn"))) assert.ok(read(`src/dyn/${f}`).split("\n").length <= 300, `${f} over 300 lines`);
});
