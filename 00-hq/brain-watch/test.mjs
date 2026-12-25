// node 00-hq/brain-watch/test.mjs — runs lib.js against a real SQLite (node:sqlite) shaped like D1, with a fake Telegram.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { handleFetch, runCheck, decide, authorized, parseBeat, MAX_STATE, answerText, AI_MODELS, githubRun, OIDC_ISS, OIDC_AUD } from "./lib.js";

function fakeD1() {
  const s = new DatabaseSync(":memory:");
  s.exec(readFileSync(new URL("./schema.sql", import.meta.url), "utf8"));
  const prep = (sql) => {
    let args = [];
    const st = {
      bind: (...a) => { args = a; return st; },
      run: async () => { s.prepare(sql).run(...args); return { success: true }; },
      first: async () => s.prepare(sql).get(...args) ?? null,
      all: async () => ({ results: s.prepare(sql).all(...args) }),
    };
    return st;
  };
  return { prepare: prep, batch: async (sts) => { for (const x of sts) await x.run(); }, raw: s };
}

const KEY = "k".repeat(40);
let sent = [];
const tg = async (url, init) => { sent.push(JSON.parse(init.body)); return { ok: true }; };
const env = () => ({ DB: fakeD1(), BEAT_KEY: KEY, TELEGRAM_BOT_TOKEN: "t", CEO_CHAT_ID: "1905524851", ENABLED: "1", QUIET_MIN: "45" });
const req = (path, { method = "GET", key = KEY, headers = {}, body } = {}) =>
  new Request("https://w.example" + path, { method, body, headers: { ...(key ? { authorization: "Bearer " + key } : {}), ...headers } });
const beatH = { "x-brain-host": "oracle-n8n", "x-brain-service": "active", "x-brain-mem-free-mb": "540", "x-brain-load1": "0.3", "x-brain-state-age-s": "12" };
let ok = 0; const t = async (name, fn) => { await fn(); ok++; };

await t("auth: no key set refuses everything", () => assert.equal(authorized(req("/beat"), ""), false));
await t("auth: short key refused", () => assert.equal(authorized(req("/beat", { key: "abc" }), "abc"), false));
await t("auth: wrong key refused", () => assert.equal(authorized(req("/beat", { key: "x".repeat(40) }), KEY), false));
await t("health is open and says nothing", async () => {
  const r = await handleFetch(req("/health", { key: "" }), env()); assert.equal(await r.text(), "ok"); });
await t("unauthorized beat looks like 404", async () => {
  const r = await handleFetch(req("/beat", { method: "POST", key: "", headers: beatH, body: "{}" }), env()); assert.equal(r.status, 404); });
await t("bad host refused", () => assert.equal(parseBeat(new Headers({ "x-brain-host": "a b/../c" }), "", 0).error, "bad host"));
await t("oversize state refused", () => assert.equal(parseBeat(new Headers(beatH), "x".repeat(MAX_STATE + 1), 0).error, "state too big"));
await t("junk numbers become null", () => assert.equal(parseBeat(new Headers({ ...beatH, "x-brain-load1": "NaN" }), "", 0).load, null));

await t("beat stores row + state, status and state read back", async () => {
  const e = env();
  let r = await handleFetch(req("/beat", { method: "POST", headers: beatH, body: '{"plan":1}' }), e, 1_700_000_000_000);
  assert.equal(r.status, 204);
  r = await handleFetch(req("/beat", { method: "POST", headers: beatH, body: '{"plan":2}' }), e, 1_700_000_300_000);
  r = await handleFetch(req("/state?host=oracle-n8n"), e); assert.equal(await r.text(), '{"plan":2}');
  assert.equal(r.headers.get("x-brain-ts"), "1700000300");
  r = await handleFetch(req("/status"), e); const j = await r.json();
  assert.equal(j.hosts.length, 1); assert.equal(j.hosts[0].ts, 1700000300);
  r = await handleFetch(req("/state?host=other"), e); assert.equal(r.status, 404);
});

const A = (ts, host = "h") => ({ ts, host, service: "active" });
await t("decide: fresh + active = quiet", () => assert.equal(decide(A(1000), A(1000), "0", 1060, 45).alert, false));
await t("decide: quiet 46 min alerts once", () => {
  const d = decide(A(0), A(0), "0", 46 * 60, 45); assert.equal(d.alert, true); assert.equal(d.set, "1"); assert.match(d.text, /quiet since/);
  assert.equal(decide(A(0), A(0), "1", 46 * 60, 45).alert, false); });
await t("decide: box up, service failed alerts", () =>
  assert.match(decide(A(0), { ts: 2700, host: "h", service: "failed" }, "0", 2760, 45).text, /reads "failed"/));
await t("decide: old box inactive, new box active = no alarm", () =>
  assert.equal(decide(A(2700, "a1"), { ts: 2750, host: "n8n", service: "inactive" }, "0", 2760, 45).alert, false));
await t("decide: back after alert says so", () => assert.match(decide(A(100), A(100), "1", 160, 45).text, /is back/));

await t("check: no beats ever = silent", async () => { sent = []; const d = await runCheck(env(), Date.now(), tg); assert.equal(d.alert, false); assert.equal(sent.length, 0); });
await t("check: quiet sends one Telegram, then nothing, then back", async () => {
  const e = env(); sent = [];
  await handleFetch(req("/beat", { method: "POST", headers: beatH, body: "" }), e, 0);
  await runCheck(e, 50 * 60_000, tg); await runCheck(e, 65 * 60_000, tg);
  assert.equal(sent.length, 1); assert.equal(sent[0].chat_id, "1905524851"); assert.match(sent[0].text, /quiet since/);
  await handleFetch(req("/beat", { method: "POST", headers: beatH, body: "" }), e, 70 * 60_000);
  await runCheck(e, 71 * 60_000, tg); assert.equal(sent.length, 2); assert.match(sent[1].text, /is back/);
});
await t("check: service down on a beating box alerts", async () => {
  const e = env(); sent = [];
  await handleFetch(req("/beat", { method: "POST", headers: beatH, body: "" }), e, 0);
  await handleFetch(req("/beat", { method: "POST", headers: { ...beatH, "x-brain-service": "failed" }, body: "" }), e, 50 * 60_000);
  await runCheck(e, 51 * 60_000, tg); assert.equal(sent.length, 1); assert.match(sent[0].text, /is not running/); });
await t("check: kill switch keeps silent", async () => {
  const e = { ...env(), ENABLED: "0" }; sent = [];
  await handleFetch(req("/beat", { method: "POST", headers: beatH, body: "" }), e, 0);
  await runCheck(e, 99 * 60_000, tg); assert.equal(sent.length, 0); });
await t("check: group/channel chat ids are never used", async () => {
  const e = { ...env(), CEO_CHAT_ID: "-100123" }; sent = [];
  await handleFetch(req("/beat", { method: "POST", headers: beatH, body: "" }), e, 0);
  await runCheck(e, 99 * 60_000, tg); assert.equal(sent.length, 0); });
await t("check: old beats pruned to the newest 2016", async () => {
  const e = env();
  for (let i = 0; i < 2030; i++) e.DB.raw.prepare("INSERT INTO beats (ts, host) VALUES (?, 'h')").run(i);
  await runCheck(e, 2030 * 1000, tg);
  assert.equal(e.DB.raw.prepare("SELECT COUNT(*) AS n FROM beats").get().n, 2016);
});
const chatBody = JSON.stringify({ model: "local", max_tokens: 99999, messages: [{ role: "system", content: "s" }, { role: "user", content: "plan" }, { role: "tool", content: "x" }] });
await t("chat: no key = 404", async () => {
  const r = await handleFetch(req("/v1/chat/completions", { method: "POST", key: "", body: chatBody }), { ...env(), AI: {} }); assert.equal(r.status, 404); });
await t("chat: first model answers in OpenAI shape, inputs cleaned and capped", async () => {
  const calls = [];
  const AI = { run: async (m, inp) => { calls.push([m, inp]); return { response: "<think>hm</think>{\"top\":[1]}" }; } };
  const r = await handleFetch(req("/v1/chat/completions", { method: "POST", body: chatBody }), { ...env(), AI });
  const j = await r.json();
  assert.equal(j.choices[0].message.content, '{"top":[1]}'); assert.equal(j.choices[0].finish_reason, "stop");
  assert.equal(calls.length, 1); assert.equal(calls[0][0], AI_MODELS[0]);
  assert.equal(calls[0][1].max_tokens, 2048);
  const small = JSON.stringify({ max_tokens: 20, messages: [{ role: "user", content: "x" }] });
  await handleFetch(req("/v1/chat/completions", { method: "POST", body: small }), { ...env(), AI }); assert.equal(calls[1][1].max_tokens, 512); assert.deepEqual(calls[0][1].messages.map((m) => m.role), ["system", "user"]); });
await t("chat: falls to the next model on error or empty", async () => {
  const seen = []; const AI = { run: async (m) => { seen.push(m); if (seen.length === 1) throw new Error("4006 neurons"); return { choices: [{ message: { content: "ok" } }] }; } };
  const r = await handleFetch(req("/v1/chat/completions", { method: "POST", body: chatBody }), { ...env(), AI });
  assert.equal((await r.json()).choices[0].message.content, "ok"); assert.deepEqual(seen, AI_MODELS); });
await t("chat: every model fails = 503 with an OpenAI error body", async () => {
  const AI = { run: async () => ({ response: "" }) };
  const r = await handleFetch(req("/v1/chat/completions", { method: "POST", body: chatBody }), { ...env(), AI });
  assert.equal(r.status, 503); const m = (await r.json()).error.message;
  assert.match(m, /no Workers AI/); assert.match(m, /empty answer \(response\)/); });
await t("chat: a thrown model error is named in the 503", async () => {
  const AI = { run: async () => { throw new Error("5007: model not found"); } };
  const r = await handleFetch(req("/v1/chat/completions", { method: "POST", body: chatBody }), { ...env(), AI });
  assert.match((await r.json()).error.message, /glm-4.7-flash: 5007: model not found/); });
await t("chat: bad json 400, no binding 503, too big 413", async () => {
  let r = await handleFetch(req("/v1/chat/completions", { method: "POST", body: "{" }), { ...env(), AI: { run: async () => ({}) } }); assert.equal(r.status, 400);
  r = await handleFetch(req("/v1/chat/completions", { method: "POST", body: chatBody }), env()); assert.equal(r.status, 503);
  r = await handleFetch(req("/v1/chat/completions", { method: "POST", body: "x".repeat(70000) }), { ...env(), AI: {} }); assert.equal(r.status, 413); });
await t("answerText reads the three shapes", () => {
  assert.equal(answerText({ response: "a" }), "a"); assert.equal(answerText({ choices: [{ message: { content: "b" } }] }), "b");
  assert.equal(answerText({ output_text: "c" }), "c"); assert.equal(answerText(null), ""); });
await t("worker.js has only a default export", () => {
  const src = readFileSync(new URL("./worker.js", import.meta.url), "utf8");
  assert.equal((src.match(/^export /gm) || []).length, 1); assert.match(src, /^export default/m); });
await t("usage: calls add up per caller, a day refusal closes the model, bad input refused, no key no entry", async () => {
  const e = env(), now = Date.UTC(2026, 11, 25, 13, 0);
  const post = (u, key = KEY) => handleFetch(req("/usage", { method: "POST", key, body: JSON.stringify(u) }), e, now);
  const one = { day: "2026-12-25", key: "GROQ_API_KEY", model: "openai/gpt-oss-120b", who: "agents-b8", calls: 1, tok_in: 900, tok_out: 300 };
  assert.equal((await post(one)).status, 204);
  assert.equal((await post(one)).status, 204);
  assert.equal((await post({ ...one, who: "brain", calls: 0, refused: 1, closed_until: now / 1000 + 3600 })).status, 204);
  assert.equal((await post({ ...one, key: "bad key" })).status, 400);
  assert.equal((await post({ ...one, closed_until: now / 1000 + 9 * 86400 })).status, 204);  // a far-off close is ignored
  assert.equal((await post(one, "x".repeat(40))).status, 404);
  const r = await (await handleFetch(req("/usage?day=2026-12-25"), e, now)).json();
  const teams = r.rows.find((x) => x.who === "agents-b8"), brain = r.rows.find((x) => x.who === "brain");
  assert.equal(teams.calls, 3); assert.equal(teams.tok_in, 2700); assert.equal(teams.closed_until, 0);
  assert.equal(brain.refused, 1); assert.equal(brain.closed_until, now / 1000 + 3600);
  assert.equal((await handleFetch(req("/usage"), e, now)).status, 400);
  await runCheck(e, Date.UTC(2027, 0, 20), async () => ({ ok: true }));  // two weeks on: the old count is gone
  assert.equal((await (await handleFetch(req("/usage?day=2026-12-25"), e, now)).json()).rows.length, 0); });
await t("usage: a GitHub run of our repo signs with its OIDC token; a pull request, a stranger's repo or a bad signature does not", async () => {
  const { publicKey, privateKey } = await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048,
    publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
  const jwk = { ...(await crypto.subtle.exportKey("jwk", publicKey)), kid: "k1" };
  const now = Date.UTC(2026, 11, 25, 13, 0), sec = now / 1000;
  const enc = (o) => Buffer.from(JSON.stringify(o)).toString("base64url");
  const sign = async (claims, kid = "k1") => {
    const head = enc({ alg: "RS256", kid }), body = enc({ iss: OIDC_ISS, aud: OIDC_AUD, repository: "o/r", event_name: "schedule",
      nbf: sec - 10, exp: sec + 300, ...claims });
    const sig = Buffer.from(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", privateKey, new TextEncoder().encode(head + "." + body))).toString("base64url");
    return head + "." + body + "." + sig; };
  const e = { ...env(), GITHUB_REPO: "o/r" }, jwks = async () => ({ keys: [jwk] });
  const u = JSON.stringify({ day: "2026-12-25", key: "GEMINI_API_KEY", model: "gemma-4-31b-it", who: "agents-b1", calls: 1 });
  const post = async (tok) => (await handleFetch(new Request("https://w.example/usage", { method: "POST", body: u,
    headers: { authorization: "Bearer " + tok } }), e, now, jwks)).status;
  assert.equal(await post(await sign({})), 204);
  assert.equal(await post(await sign({ event_name: "pull_request" })), 404);
  assert.equal(await post(await sign({ repository: "stranger/r" })), 404);
  assert.equal(await post(await sign({ exp: sec - 1 })), 404);
  assert.equal(await post((await sign({})).slice(0, -4) + "AAAA"), 404);
  const beat = (await handleFetch(new Request("https://w.example/state", { headers: { authorization: "Bearer " + (await sign({})) } }), e, now, jwks)).status;
  assert.equal(beat, 404);  // the token opens only the AI count, never the brain's state
  assert.equal(await githubRun(new Request("https://w.example/usage"), e, now, jwks), null); });
await t("private: the company book opens only with the server's key, never with a GitHub run's token or none", async () => {
  const e = env(); e.DB.raw.prepare("INSERT INTO private_doc (name, ts, body) VALUES ('company-book', 1, '{\"version\":\"1.1\"}')").run();
  const get = (h) => handleFetch(new Request("https://w.example/private/company-book", { headers: h }), e, Date.now(), async () => ({ keys: [] }));
  const r = await get({ authorization: "Bearer " + KEY });
  assert.equal(r.status, 200); assert.equal((await r.json()).version, "1.1");
  assert.equal((await get({})).status, 404);
  assert.equal((await get({ authorization: "Bearer eyJhbGciOiJSUzI1NiJ9.e30.x" })).status, 404);
  assert.equal((await handleFetch(new Request("https://w.example/private/other", { headers: { authorization: "Bearer " + KEY } }), e, Date.now())).status, 404); });
console.log(`brain-watch: ${ok} checks passed`);
