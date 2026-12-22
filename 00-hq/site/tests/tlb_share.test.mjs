// The 2.7 share page decoder (00-hq/site/tab-lifeboat/s/share.js), run in node with the same web APIs a browser has.
// Run: node --test 00-hq/site/tests/tlb_share.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { deflateRawSync } from "node:zlib";
import { link, payload, SAMPLE } from "./tlb_share_fixture.mjs";

const ctx = { atob, Blob, DecompressionStream, TextDecoder, URL, Uint8Array, JSON, Array, String, Error, Promise, console };
vm.runInNewContext(fs.readFileSync(new URL("../tab-lifeboat/s/share.js", import.meta.url), "utf8"), ctx);
const { LIM } = ctx.__tlbShare;
const decode = async (h) => JSON.parse(JSON.stringify(await ctx.__tlbShare.decode(h)));   // plain objects (the vm has its own Array)
const kind = async (hash) => { try { await ctx.__tlbShare.decode(hash); return "ok"; } catch (e) { return e.kind; } };

test("a real share decodes: name, groups, colours, titles; the javascript: link is dropped", async () => {
  const s = await decode(`#${link(SAMPLE)}`);
  assert.equal(s.name, "Goa trip plan 🏖️");
  assert.equal(s.tabs, 7); assert.equal(s.dropped, 1); assert.equal(s.cut, false);
  assert.deepEqual(s.groups.map((g) => [g.title, g.color, g.tabs.length]), [["Flights & stays", "blue", 3], ["Things to do", "orange", 2], ["", "", 2]]);
  assert.equal(s.groups[0].tabs[2].title, ""); assert.equal(s.groups[0].tabs[2].host, "irctc.co.in");
  assert.match(s.groups[1].tabs[1].title, /^Top 10 beaches/); assert.equal(s.groups[0].tabs[0].host, "makemytrip.com");
  assert.equal(s.ref, "K7M2QP9X"); assert.equal(s.link, link(SAMPLE));
  assert.ok(JSON.stringify(s).indexOf("javascript:") === -1);
});

test("only http and https links survive; user:password@ is stripped; bad colours become no group", async () => {
  const bad = ["javascript:alert(1)", "data:text/html,hi", "file:///etc/passwd", "chrome://settings", "vbscript:x", "ftp://x.org/", " ", 42, null, `https://a.com/${"x".repeat(2100)}`];
  const s = await decode(`#${link({ n: "x", g: [["G", "magenta", [...bad.map((u) => [u, "t"]), ["https://user:pw@bank.example/login", "ok"], "not-a-pair"]]] })}`);
  assert.equal(s.tabs, 1); assert.equal(s.dropped, bad.length + 1);
  assert.equal(s.groups[0].tabs[0].url, "https://bank.example/login"); assert.equal(s.groups[0].color, "");
});

test("titles lose control and direction-changing characters and are clipped to the spec's lengths", async () => {
  const s = await decode(`#${link({ n: `A\u202Egnp.exe${"n".repeat(200)}`, g: [[`G\u0000\u2066x${"g".repeat(200)}`, "red", [["https://a.com", `<img src=x onerror=alert(1)>${"t".repeat(300)}`]]]] })}`);
  assert.ok(!/[\u202E\u0000\u2066]/.test(s.name + s.groups[0].title));
  assert.equal([...s.name].length, LIM.name); assert.equal([...s.groups[0].title].length, LIM.group); assert.equal([...s.groups[0].tabs[0].title].length, LIM.title);
  assert.ok(s.groups[0].tabs[0].title.startsWith("<img"));   // shown as text by the page (textContent), never parsed
});

test("limits: 100 tabs and 20 groups shown at most; payload and inflated size caps; zip bombs stop early", async () => {
  const many = { n: "big", g: Array.from({ length: 30 }, (_, i) => [`g${i}`, "green", Array.from({ length: 6 }, (_, j) => [`https://e.com/${i}/${j}`, ""])]) };
  const s = await decode(`#${link(many)}`);
  assert.equal(s.tabs, 100); assert.equal(s.cut, true); assert.ok(s.groups.length <= 20);
  const g25 = await decode(`#${link({ n: "", g: Array.from({ length: 25 }, (_, i) => [`g${i}`, "", [["https://e.com", ""]]]) })}`);
  assert.equal(g25.groups.length, 20); assert.equal(g25.cut, true);
  assert.equal(await kind(`#v1.${"A".repeat(60001)}`), "too-big");
  const bomb = payload(JSON.stringify({ n: "x".repeat(300000), g: [] }));   // tiny link, 300 KB of JSON
  assert.ok(bomb.length < 2000);
  assert.equal(await kind(`#v1.${bomb}`), "too-big");
});

test("broken, empty, foreign and future links give a named error, never a crash", async () => {
  assert.equal(await kind(""), "empty"); assert.equal(await kind("#"), "empty");
  assert.equal(await kind("#hello"), "bad"); assert.equal(await kind("#v1."), "bad"); assert.equal(await kind("#v1.@@@"), "bad");
  assert.equal(await kind(`#v1.${payload(SAMPLE).slice(0, 40)}`), "bad");   // cut in half by a chat app
  assert.equal(await kind(`#v1.${deflateRawSync(Buffer.from("not json")).toString("base64url")}`), "bad");
  assert.equal(await kind(`#v1.${deflateRawSync(Buffer.from([0xff, 0xfe, 0x00])).toString("base64url")}`), "bad");   // not UTF-8
  assert.equal(await kind(`#${link([1, 2])}`), "bad"); assert.equal(await kind(`#${link({ n: "x" })}`), "bad");
  assert.equal(await kind("#v2.abc"), "newer");
  assert.equal(await kind("#v1.A"), "bad");   // impossible base64 length
  const none = await decode(`#${link({ n: "x", g: [["", "", [["javascript:void 0", ""]]]] })}`); assert.equal(none.tabs, 0);
  for (const r of ["k7m2qp9x", "K7M2QP90", "<script>", 5]) assert.equal((await decode(`#${link({ n: "", g: [], r })}`)).ref, "", String(r));
});
