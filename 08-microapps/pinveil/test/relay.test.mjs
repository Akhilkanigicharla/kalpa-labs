// Phone Veil across devices: browser-side encryption (src/relay.js) against the real relay function core
// (00-hq/site/netlify/functions/_pinveil/relay.mjs) with an in-memory store. No network.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { relay, _reset } from "../../../00-hq/site/netlify/functions/_pinveil/relay.mjs";
const require = createRequire(import.meta.url);
const P = require("../src/relay.js");

function server() {
  const m = new Map(), seen = [];
  const store = { async get(k) { return m.has(k) ? JSON.parse(m.get(k)) : null; }, async setJSON(k, v) { m.set(k, JSON.stringify(v)); } };
  const fetch = async (url, init = {}) => {
    seen.push(init.body || url);
    return relay(new Request(new URL(url, "https://kalpalabs.dpdns.org/pinveil/"), init), { ip: "10.1.1.1", store });
  };
  return { fetch, m, seen };
}
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

test("encrypt/decrypt round trip; a changed byte, another room or another sequence number all fail", async () => {
  const pair = await P.create();
  const ct = await P.encrypt(pair.key, pair.room, 3, { t: "layout", layout: ["1"] });
  assert.deepEqual(await P.decrypt(pair.key, pair.room, 3, ct), { t: "layout", layout: ["1"] });
  const bytes = P.unb64u(ct); bytes[20] ^= 1;
  await assert.rejects(P.decrypt(pair.key, pair.room, 3, P.b64u(bytes)));
  await assert.rejects(P.decrypt(pair.key, "b".repeat(32), 3, ct), "moved to another room");
  await assert.rejects(P.decrypt(pair.key, pair.room, 4, ct), "replayed as a newer message");
  const other = await P.create();
  await assert.rejects(P.decrypt(other.key, pair.room, 3, ct), "wrong key");
});

test("the QR link carries room and key only in the #fragment, and parse() reads it back", async () => {
  const pair = await P.create(), link = pair.link("https://kalpalabs.dpdns.org/pinveil/phone");
  const u = new URL(link);
  assert.equal(u.search, "");
  assert.match(u.hash, /^#r=[0-9a-f]{32}&k=[A-Za-z0-9_-]{43}$/);
  const back = await P.parse(u.hash);
  assert.equal(back.room, pair.room);
  assert.equal(await P.parse("#r=xyz&k=abc"), null);
  assert.equal(await P.parse(""), null);
});

test("sender to receiver through the relay: the phone gets the newest layout; the server never sees it in the clear", async () => {
  _reset();
  const srv = server(), pair = await P.create();
  const tx = new P.Sender(pair, { fetch: srv.fetch });
  const layout = ["7", "3", "0", "9", "1", "5", "2", "8", "6", "4"];
  tx.send({ t: "layout", layout, count: 0, length: 4 });
  const got = [];
  const phonePair = await P.parse("#" + pair.fragment);
  const rx = new P.Receiver(phonePair, (m) => got.push(m), { fetch: srv.fetch });
  for (let i = 0; i < 40 && !got.length; i++) await wait(50);
  assert.deepEqual(got[0].layout, layout);
  tx.send({ t: "layout", layout: [...layout].reverse(), count: 1, length: 4 });
  tx.send({ t: "done" });  // only the newest waiting message is sent next
  for (let i = 0; i < 60 && got.at(-1).t !== "done"; i++) await wait(50);
  assert.equal(got.at(-1).t, "done");
  rx.stop();
  const wire = srv.seen.join(" ") + [...srv.m.values()].join(" ");
  assert.doesNotMatch(wire, /"layout"|7309|"done"/, "only ciphertext crosses the server");
  assert.doesNotMatch(wire, new RegExp(pair.fragment.split("&k=")[1]), "the key never reaches the server");
});

test("a forged message on the relay is ignored by the phone (wrong key), and errors slow the polling down", async () => {
  _reset();
  const srv = server(), pair = await P.create(), evil = await P.create();
  const forged = await P.encrypt(evil.key, pair.room, 1, { t: "layout", layout: ["0","0","0","0","0","0","0","0","0","0"] });
  await srv.fetch("api/relay", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ r: pair.room, s: 1, c: forged }) });
  const got = [], errs = [];
  const rx = new P.Receiver(pair, (m) => got.push(m), { fetch: srv.fetch });
  rx.onerror = (e) => errs.push(e);
  for (let i = 0; i < 30 && !errs.length; i++) await wait(50);
  rx.stop();
  assert.equal(got.length, 0);
  assert.ok(errs.length >= 1);
  assert.ok(rx.wait > 500, "backs off after a failure");
});

test("a send that fails is tried again, and still arrives", async () => {
  _reset();
  const srv = server(), pair = await P.create();
  let fails = 2;
  const flaky = async (url, init) => (init && init.method === "POST" && fails-- > 0) ? new Response("busy", { status: 503 }) : srv.fetch(url, init);
  const tx = new P.Sender(pair, { fetch: flaky });
  tx.send({ t: "done" });
  const got = [];
  const rx = new P.Receiver(pair, (m) => got.push(m), { fetch: srv.fetch });
  for (let i = 0; i < 80 && !got.length; i++) await wait(50);
  rx.stop();
  assert.deepEqual(got[0], { t: "done" });
});
