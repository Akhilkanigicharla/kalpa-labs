// Tab Lifeboat visit counter (00-hq/site/netlify/functions/_tlb/count.mjs): what is counted, what never is, and the totals.
// Run: node --test 00-hq/site/tests/tl_count.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { hit, hitKey, prune, stats, summarise, tag, KEEP_DAYS } from "../netlify/functions/_tlb/count.mjs";

const NOW = Date.UTC(2026, 11, 24, 9, 0, 0);
const memStore = () => {
  const m = new Map();
  return { m, set: async (k) => { m.set(k, ""); }, list: async (p) => [...m.keys()].filter((k) => k.startsWith(p)), del: async (k) => { m.delete(k); } };
};
const post = (body, headers = {}) => new Request("https://kalpalabs.dpdns.org/tab-lifeboat/api/hit",
  { method: "POST", body: typeof body === "string" ? body : JSON.stringify(body), headers: { "user-agent": "Mozilla/5.0 Chrome/131", ...headers } });

test("tags are cleaned, never free text", () => {
  assert.equal(tag("Reddit"), "reddit");
  assert.equal(tag(""), "direct");
  assert.equal(tag(undefined, "none"), "none");
  assert.equal(tag("<script>"), "other");
  assert.equal(tag("a@b.com"), "other");
  assert.equal(tag("x".repeat(80)).length, 32);
});

test("a view becomes a key with day, event, page, source, campaign and nothing else", () => {
  assert.equal(hitKey({ e: "view", p: "home", s: "producthunt", c: "launch" }, { now: NOW }), "d/2026-12-24/view/home/producthunt/launch");
  assert.equal(hitKey({ e: "store", p: "nope", s: "" }, { now: NOW }), "d/2026-12-24/store/other/direct/none");
  assert.equal(hitKey({ e: "buy", p: "home" }, { now: NOW }), null);
  assert.equal(hitKey([], { now: NOW }), null);
  assert.equal(hitKey({ e: "view", p: "home" }, { now: NOW, ua: "Googlebot/2.1" }), null);
});

test("hit stores one blob per counted visit; GPC, DNT, bots, junk and floods store nothing", async () => {
  const st = memStore();
  assert.equal((await hit(post({ e: "view", p: "home", s: "reddit" }), { store: st, now: NOW, rnd: () => 1 })).status, 204);
  assert.equal(st.m.size, 1);
  assert.match([...st.m.keys()][0], /^d\/2026-12-24\/view\/home\/reddit\/none\/[a-z0-9]+$/);
  for (const h of [{ "sec-gpc": "1" }, { dnt: "1" }, { "user-agent": "facebookexternalhit/1.1" }]) {
    assert.equal((await hit(post({ e: "view", p: "home" }, h), { store: st, now: NOW })).status, 204);
  }
  assert.equal((await hit(post("not json"), { store: st, now: NOW })).status, 400);
  assert.equal((await hit(post("x".repeat(500)), { store: st, now: NOW })).status, 413);
  assert.equal((await hit(post({ e: "view" }), { store: st, now: NOW, limited: () => true })).status, 429);
  assert.equal((await hit(new Request("https://x/", { method: "GET" }), { store: st })).status, 405);
  assert.equal(st.m.size, 1);
});

test("a broken store never breaks the page", async () => {
  const bad = { set: async () => { throw new Error("down"); } };
  assert.equal((await hit(post({ e: "view", p: "home" }), { store: bad, now: NOW })).status, 204);
});

test("stats add up views and store clicks per day, source and page", async () => {
  const st = memStore();
  const send = (b, now = NOW) => hit(post(b), { store: st, now, rnd: () => 1 });
  await send({ e: "view", p: "home", s: "reddit" });
  await send({ e: "view", p: "home", s: "reddit" });
  await send({ e: "store", p: "home", s: "reddit" });
  await send({ e: "view", p: "compare", s: "telegram" });
  await send({ e: "view", p: "home", s: "x" }, NOW - 86_400_000);
  await send({ e: "view", p: "home", s: "old" }, NOW - 40 * 86_400_000);
  const res = await stats(new Request("https://k/tab-lifeboat/api/stats?days=2"), { store: st, now: NOW });
  const j = await res.json();
  assert.equal(j.days.length, 2);
  assert.equal(j.days[0].day, "2026-12-24");
  assert.deepEqual([j.days[0].view, j.days[0].store], [3, 1]);
  assert.deepEqual(j.days[0].sources.reddit, { view: 2, store: 1 });
  assert.deepEqual(j.days[0].pages.compare, { view: 1, store: 0 });
  assert.deepEqual(j.total, { view: 4, store: 1 });
  assert.equal(JSON.stringify(j).includes("old"), false);
});

test("stats days are capped and a missing store says so", async () => {
  const j = summarise([], 3, NOW);
  assert.deepEqual(j.days.map((d) => d.day), ["2026-12-24", "2026-12-23", "2026-12-22"]);
  assert.equal((await stats(new Request("https://k/s?days=999"), { store: null })).status, 503);
  const st = memStore();
  const r = await (await stats(new Request("https://k/s?days=999"), { store: st, now: NOW })).json();
  assert.equal(r.days.length, 31);
});

test("counts older than 12 months are deleted", async () => {
  const st = memStore();
  const old = NOW - KEEP_DAYS * 86_400_000;
  await hit(post({ e: "view", p: "home" }), { store: st, now: old, rnd: () => 1 });
  await hit(post({ e: "view", p: "home" }), { store: st, now: NOW, rnd: () => 1 });
  assert.equal(await prune(st, NOW), 1);
  assert.equal(st.m.size, 1);
});

test("Map Story and Chart Story pages are counted by page, buy clicks as store", async () => {
  const { hitKey } = await import("../netlify/functions/_tlb/count.mjs");
  const k = hitKey({ e: "store", p: "map-story", s: "telegram" }, { now: Date.UTC(2027, 0, 1) });
  assert.equal(k, "d/2027-01-01/store/map-story/telegram/none");
  assert.match(hitKey({ e: "view", p: "chart-story" }, { now: Date.UTC(2027, 0, 1) }), /\/view\/chart-story\/direct\//);
});
