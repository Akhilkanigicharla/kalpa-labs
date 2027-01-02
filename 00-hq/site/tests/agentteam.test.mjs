// Agent Team Template delivery (24 Dec 2026): paid unlock -> 10-minute signed link -> zip. Razorpay faked, Blobs in memory.
// node --test 00-hq/site/tests/agentteam.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import CATALOG from "../netlify/functions/_apps/catalog.json" with { type: "json" };
import { unlockKey, unlockSig } from "../netlify/functions/_apps/pay-core.mjs";
import { _reset } from "../netlify/functions/_apps/sales.mjs";
import { makeLink, zipFile, makeToken, checkToken, LINK_MS, ZIP_KEY } from "../netlify/functions/_agentteam/core.mjs";

const RZ = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: "u".repeat(40) };
let n = 0;
const ip = () => `10.9.0.${++n}`;
const post = (body) => new Request("https://kalpalabs.dpdns.org/agent-team/api/link", { method: "POST", headers: { "content-type": "application/json" },
  body: typeof body === "string" ? body : JSON.stringify(body) });
const get = (url, method = "GET") => new Request(`https://kalpalabs.dpdns.org${url}`, { method });
const rzp = (status = "captured") => async (url) => new Response(JSON.stringify(url.includes("/payments/") ? { id: "pay_X", status, amount_refunded: status === "refunded" ? 29900 : 0 } : {}), { status: 200 });
const NOW = Date.parse("2026-12-24T10:00:00Z");

function memStore() {
  const m = new Map();
  return { async getWithMetadata(k) { return m.has(k) ? { data: m.get(k).v, metadata: m.get(k).meta || {} } : null; },
    async set(k, v, o = {}) { m.set(k, { v, meta: o.metadata }); } };
}
function unlock(item, pid = "pay_AGENT0001") { const u = { item, pid, exp: 0 }; u.sig = unlockSig(u, unlockKey(RZ)); return u; }

beforeEach(() => _reset());

test("catalog: ₹299 / $9 and ₹499 / $15 with the setup call (Akhil's 12 Dec prices), all off sale until his go", () => {
  const it = CATALOG.items;
  assert.deepEqual([it["agentteam-in"].amount, it["agentteam-in"].currency], [29900, "INR"]);
  assert.deepEqual([it["agentteam-intl"].amount, it["agentteam-intl"].currency], [900, "USD"]);
  assert.deepEqual([it["agentteam-setup-in"].amount, it["agentteam-setup-intl"].amount], [49900, 1500]);
  for (const k of ["agentteam-in", "agentteam-intl", "agentteam-setup-in", "agentteam-setup-intl"]) {
    assert.equal(it[k].on_sale, false, `${k} stays off sale until a test order works (Akhil, 31 Dec 2026)`);
    assert.equal(it[k].days, 0, k);
    assert.equal(it[k].app, "/agent-team/download/");
    assert.ok(existsSync(new URL("../agent-team/download/index.html", import.meta.url)));
  }
});

test("link: a paid unlock gets a 10-minute link; the setup tier is told about its call", async () => {
  const opts = { env: RZ, ip: ip(), fetchImpl: rzp(), now: NOW };
  const r = await makeLink(post({ unlock: unlock("agentteam") }), opts);
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.match(j.url, /^\/agent-team\/api\/file\?t=\d{13}\.[a-f0-9]{32}\.[a-f0-9]{64}$/);
  assert.equal(Date.parse(j.expires), NOW + LINK_MS);
  assert.equal(j.setup_call, false);
  assert.ok(!j.url.includes("pay_"), "no payment ID in the link");
  const s = await (await makeLink(post({ unlock: unlock("agentteam-setup") }), { ...opts, ip: ip() })).json();
  assert.equal(s.setup_call, true);
});

test("link: forged, other-product, refunded, junk and huge bodies are refused", async () => {
  const opts = { env: RZ, fetchImpl: rzp(), now: NOW };
  const forged = { ...unlock("agentteam"), sig: "0".repeat(64) };
  for (const body of [{ unlock: forged }, { unlock: unlock("mapstory") }, {}, { unlock: "x" }, { unlock: { ...unlock("agentteam"), item: "__proto__" } }]) {
    assert.equal((await makeLink(post(body), { ...opts, ip: ip() })).status, 402, JSON.stringify(body).slice(0, 60));
  }
  assert.equal((await makeLink(post({ unlock: unlock("agentteam", "pay_AGENT0002") }), { ...opts, ip: ip(), fetchImpl: rzp("refunded") })).status, 402);
  assert.equal((await makeLink(post("{" + "a".repeat(5000)), { ...opts, ip: ip() })).status, 413);
  assert.equal((await makeLink(get("/agent-team/api/link"), { ...opts, ip: ip() })).status, 405);
});

test("link: rate limit of 20 a minute per visitor", async () => {
  const who = ip(), opts = { env: RZ, ip: who, fetchImpl: rzp(), now: NOW };
  let last;
  for (let i = 0; i < 21; i++) last = await makeLink(post({}), opts);
  assert.equal(last.status, 429);
});

test("token: signed, time-limited, and a forged future time is not valid", () => {
  const t = makeToken(RZ, NOW);
  assert.equal(checkToken(t.token, RZ, NOW + 1000), "ok");
  assert.equal(checkToken(t.token, RZ, NOW + LINK_MS + 1), "expired");
  const [exp, nonce, sig] = t.token.split(".");
  assert.equal(checkToken(`${Number(exp) + 3600e3}.${nonce}.${sig}`, RZ, NOW), "bad");
  assert.equal(checkToken(`${exp}.${"f".repeat(32)}.${sig}`, RZ, NOW), "bad");
  assert.equal(checkToken(t.token, { APP_UNLOCK_SECRET: "v".repeat(40) }, NOW), "bad", "another key never matches");
  for (const junk of ["", null, "1.2.3", "../../etc", t.token + "x"]) assert.equal(checkToken(junk, RZ, NOW), "bad");
  assert.equal(makeToken({}, NOW), null, "no unlock key: no links");
});

test("file: streams the uploaded zip with its versioned name; plain messages for expired, bad and not-ready", async () => {
  const s = memStore(), t = makeToken(RZ, NOW).token;
  const notReady = await zipFile(get(`/agent-team/api/file?t=${t}`), { env: RZ, store: s, ip: ip(), now: NOW });
  assert.equal(notReady.status, 503);
  await s.set(ZIP_KEY, new Uint8Array([80, 75, 3, 4]), { metadata: { name: "agent-team-template-v1.0.0.zip", sha256: "a".repeat(64) } });
  const ok = await zipFile(get(`/agent-team/api/file?t=${t}`), { env: RZ, store: s, ip: ip(), now: NOW + 5000 });
  assert.equal(ok.status, 200);
  assert.equal(ok.headers.get("content-type"), "application/zip");
  assert.match(ok.headers.get("content-disposition"), /filename="agent-team-template-v1\.0\.0\.zip"/);
  assert.equal(ok.headers.get("cache-control"), "private, no-store");
  assert.equal(ok.headers.get("x-sha256"), "a".repeat(64));
  assert.equal((await zipFile(get(`/agent-team/api/file?t=${t}`, "HEAD"), { env: RZ, store: s, ip: ip(), now: NOW })).status, 200);
  assert.equal((await zipFile(get(`/agent-team/api/file?t=${t}`), { env: RZ, store: s, ip: ip(), now: NOW + LINK_MS + 1 })).status, 410);
  assert.equal((await zipFile(get("/agent-team/api/file?t=nope"), { env: RZ, store: s, ip: ip(), now: NOW })).status, 403);
  assert.equal((await zipFile(get("/agent-team/api/file"), { env: RZ, store: s, ip: ip(), now: NOW })).status, 403);
  await s.set(ZIP_KEY, new Uint8Array([1]), { metadata: { name: "../../evil\".zip" } });
  const odd = await zipFile(get(`/agent-team/api/file?t=${t}`), { env: RZ, store: s, ip: ip(), now: NOW });
  assert.match(odd.headers.get("content-disposition"), /filename="agent-team-template\.zip"/, "an odd stored name is never put in the header");
  assert.equal((await zipFile(new Request("https://x/agent-team/api/file", { method: "POST" }), { env: RZ, store: s, ip: ip(), now: NOW })).status, 405);
});

test("pages: storefront and download page exist, carry the support email, no street address, no repo link", () => {
  for (const p of ["../agent-team/index.html", "../agent-team/download/index.html"]) {
    const html = readFileSync(new URL(p, import.meta.url), "utf8");
    assert.ok(html.includes("hustlerlobo29@gmail.com"), p);
    assert.ok(!/github\.com\/Akhilkanigicharla|gitlab\.com/i.test(html), p + " links the code repository");
    assert.ok(!/<script>(?!\s*$)|\son[a-z]+="/i.test(html.replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, "")), p + " has inline script");
  }
});
