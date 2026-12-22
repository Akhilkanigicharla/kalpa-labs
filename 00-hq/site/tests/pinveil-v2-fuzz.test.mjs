// PinVeil v2 fuzzing: thousands of malformed requests (bad JSON, wrong types, huge bodies, odd Unicode, prototype
// pollution keys, broken escapes, long URLs) across every route. The server must answer every one with a 4xx in the
// contract's error shape: never a 500, never a crash, never a polluted Object prototype. Seeded, so runs repeat.
// node --test 00-hq/site/tests/pinveil-v2-fuzz.test.mjs   (in-memory store, no network)
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { _reset } from "../netlify/functions/_pinveil/v2.mjs";
import { call, makeEnv, seedProject, setPin, startSession, freshIp } from "./pinveil-v2-helpers.mjs";

beforeEach(() => _reset());

let seed = 20261222;
const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2 ** 31) / 2 ** 31);
const pick = (a) => a[Math.floor(rnd() * a.length)];
const ODD = ["", " ", "\u0000", "\u202e", "😀", "ü", "%", "%E0%A4%A", "../", "<script>", "'\"", "\\", "null", "-1", "1e309", "0x1F",
  "A".repeat(23), "ses_" + "A".repeat(28), "evt_" + "a".repeat(25), "x".repeat(3000), "constructor", "__proto__"];
function value(depth = 0) {
  switch (Math.floor(rnd() * (depth > 2 ? 6 : 9))) {
    case 0: return null;
    case 1: return pick([0, -1, 1.5, 9, 10, 1e309, -0, 2 ** 53, NaN]);
    case 2: return pick([true, false]);
    case 3: case 4: return pick(ODD);
    case 5: return String(Math.floor(rnd() * 1e8));
    case 6: return Array.from({ length: Math.floor(rnd() * 4) }, () => value(depth + 1));
    default: {
      const o = {};
      for (let i = Math.floor(rnd() * 5); i > 0; i--) o[pick(["user", "pin", "mode", "metadata", "session", "s", "t", "p", "slot", "match", "name", "origins", "url", "response", "constructor", "x"])] = value(depth + 1);
      return o;
    }
  }
}
function rawBody() {
  const r = rnd();
  if (r < 0.1) return { raw: pick(["{", "[1,2", "nul", "{\"a\":}", "\uFEFF{}", "{}{}", ""]) };
  if (r < 0.15) return { raw: '{"__proto__":{"polluted":1},"constructor":{"prototype":{"polluted":1}},"user":"u"}' };
  if (r < 0.2) return { raw: JSON.stringify({ user: "u", pin: "9".repeat(3000) }) };
  if (r < 0.25) return { raw: JSON.stringify({ user: "u" }), type: pick(["text/plain", "application/x-www-form-urlencoded", "multipart/form-data"]) };
  return { body: value() };
}

const ROUTES = (sid) => [
  ["POST", "accounts"], ["DELETE", "accounts/" + encodeURIComponent(pick(ODD))], ["POST", "accounts/" + pick(ODD) + "/unlock"],
  ["POST", "sessions"], ["POST", "verify"], ["GET", "events?limit=" + encodeURIComponent(pick(ODD)) + "&starting_after=" + encodeURIComponent(pick(ODD))],
  ["GET", `step?s=${pick([sid, ...ODD])}&t=${encodeURIComponent(pick(ODD))}`], ["GET", `pad?s=${pick([sid, ...ODD])}&t=${encodeURIComponent(pick(ODD))}&i=${encodeURIComponent(pick(ODD))}`],
  ["POST", "tap"], ["POST", "confirm"], ["POST", "pair"], ["GET", `phone?s=${pick([sid, ...ODD])}&q=${encodeURIComponent(pick(ODD))}`],
  ["POST", "demo/enrol"], ["PUT", "sessions"], ["GET", pick(ODD).slice(0, 50)],
  ["POST", "dash/register/options"], ["POST", "dash/register/verify"], ["POST", "dash/login/options"], ["POST", "dash/login/verify"],
  ["POST", "dash/projects"], ["PUT", "dash/projects/prj_" + "A".repeat(22) + "/origins"], ["GET", "dash/me"],
];

test("fuzz: 3,000 malformed requests across every route get a 4xx in the error shape, never a 500", async () => {
  const env = makeEnv(), p = await seedProject(env);
  await setPin(env, p, "u", "4821");
  const sid = (await startSession(env, p, "u")).data.session;
  const seen = new Map();
  for (let i = 0; i < 3000; i++) {
    if (i % 200 === 0) _reset();                                          // keep the per-IP limiter out of the way
    const [m, path] = pick(ROUTES(sid)), b = m === "GET" || m === "DELETE" ? {} : rawBody();
    const headers = { ...(rnd() < 0.5 ? p.auth : rnd() < 0.5 ? { authorization: pick(["Bearer", "Bearer pv_secret_live_" + encodeURIComponent(pick(ODD)), "Basic x", encodeURIComponent(pick(ODD))]) } : {}),
      ...(path.startsWith("dash/") && rnd() < 0.8 ? { "x-pinveil-csrf": "1", cookie: "__Host-pv_dash=" + encodeURIComponent(pick(ODD)) + "; __Host-pv_chal=" + encodeURIComponent(pick(ODD)) } : {}) };
    let r;
    try { r = await call({ ...env, ip: freshIp() }, m, path, { ...b, headers }); }
    catch (e) { assert.fail(`${m} ${path} threw ${e && e.message}`); }
    assert.ok(r.status < 500, `${m} ${path} ${JSON.stringify(b).slice(0, 200)} -> ${r.status} ${r.text.slice(0, 200)}`);
    if (r.status >= 400) {
      assert.equal(typeof r.data.error.code, "string", `${m} ${path}`);
      assert.match(r.data.error.code, /^[a-z_]+$/);
      assert.equal(typeof r.data.error.message, "string");
    }
    seen.set(r.status, (seen.get(r.status) || 0) + 1);
  }
  assert.equal({}.polluted, undefined); assert.equal(Object.prototype.polluted, undefined);
  assert.ok(seen.size >= 5, "the fuzzer reached several kinds of answer: " + [...seen.keys()].join(","));
});

test("body and URL size caps: 2 KB bodies (16 KB for passkey answers), 1,000-character URLs, lying content-length", async () => {
  const env = makeEnv(), p = await seedProject(env);
  const fit = JSON.stringify({ user: "u", pin: "4821", pad: "x".repeat(2048 - 40) });
  assert.equal(Buffer.byteLength(fit) <= 2048, true);
  assert.notEqual((await call(env, "POST", "accounts", { headers: p.auth, raw: fit })).status, 413);
  const big = await call(env, "POST", "accounts", { headers: p.auth, raw: fit + " ".repeat(2049 - Buffer.byteLength(fit)) });
  assert.equal(big.status, 413); assert.equal(big.data.error.code, "body_too_large");
  assert.equal((await call(env, "POST", "accounts", { headers: { ...p.auth, "content-length": "999999" }, raw: "{}" })).status, 413);
  assert.equal((await call(env, "POST", "accounts", { headers: p.auth, raw: "{}", type: "text/plain" })).status, 415);
  assert.equal((await call(env, "GET", "step?s=" + "A".repeat(1000))).status, 414);
  assert.equal((await call(env, "POST", "dash/login/verify", { headers: { "x-pinveil-csrf": "1" }, raw: JSON.stringify({ response: { id: "x".repeat(15000) } }) })).status, 400);
  assert.equal((await call(env, "POST", "dash/login/verify", { headers: { "x-pinveil-csrf": "1" }, raw: JSON.stringify({ response: { id: "x".repeat(17000) } }) })).status, 413);
});

test("odd user ids in the path: broken % escapes, slashes and Unicode are refused, not crashed on", async () => {
  const env = makeEnv(), p = await seedProject(env);
  for (const u of ["%E0%A4%A", "%00", "a%2Fb", "%F0%9F%98%80", "x".repeat(65)]) {
    const r = await call(env, "DELETE", "accounts/" + u, { headers: p.auth });
    assert.equal(r.status, 400, u); assert.equal(r.data.error.code, "invalid_user");
  }
  assert.equal((await call(env, "DELETE", "accounts/cust%2E42", { headers: p.auth })).status, 204);
});
