// Map Story Studio live data proxy (World Bank faked). Run: node --test 00-hq/site/tests/mapstory-data.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { liveData, parseRows, INDICATORS, SOURCE } from "../netlify/functions/_mapstory/live-data.mjs";

const WB = [{ page: 1, pages: 1, per_page: 400, total: 3 }, [
  { indicator: { id: "SP.POP.TOTL" }, country: { id: "IN", value: "India" }, countryiso3code: "IND", date: "2024", value: 1450935791 },
  { indicator: { id: "SP.POP.TOTL" }, country: { id: "US", value: "United States" }, countryiso3code: "USA", date: "2024", value: 340110988 },
  { countryiso3code: "", date: "2024", value: 5 }, { countryiso3code: "XXX", date: "20x4", value: 1 }, { countryiso3code: "CHN", date: "2024", value: null },
]];
const okFetch = (body = WB, calls = []) => async (url) => { calls.push(url); return new Response(JSON.stringify(body), { status: 200 }); };
const req = (q) => new Request(`https://kalpalabs.dpdns.org/map-story/api/data?${q}`);
let ip = 0; const nextIp = () => `10.0.0.${++ip}`;

test("parseRows keeps only well-formed country rows", () => {
  assert.deepEqual(parseRows(WB), { IND: { v: 1450935791, y: "2024" }, USA: { v: 340110988, y: "2024" } });
  assert.equal(parseRows({ message: "error" }), null);
  assert.equal(parseRows([{}]), null);
});

test("one country: value, year, source; CDN-cacheable; upstream URL is fixed and allow-listed", async () => {
  const calls = [];
  const r = await liveData(req("ind=SP.POP.TOTL&iso=ind"), { ip: nextIp(), fetchImpl: okFetch(WB, calls), store: new Map() });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.iso, "IND"); assert.equal(j.v, 1450935791); assert.equal(j.y, "2024"); assert.equal(j.source, SOURCE);
  assert.match(r.headers.get("cache-control"), /public/);
  assert.match(calls[0], /^https:\/\/api\.worldbank\.org\/v2\/country\/IND\/indicator\/SP\.POP\.TOTL\?format=json&mrnev=1&per_page=400$/);
});

test("all countries for colouring, served from cache the second time", async () => {
  const calls = [], store = new Map(), fetchImpl = okFetch(WB, calls);
  for (let i = 0; i < 2; i++) {
    const j = await (await liveData(req("ind=SP.POP.TOTL&iso=all"), { ip: nextIp(), fetchImpl, store })).json();
    assert.deepEqual(Object.keys(j.values).sort(), ["IND", "USA"]);
  }
  assert.equal(calls.length, 1);
});

test("refuses unknown indicators, bad codes, long URLs and floods", async () => {
  const f = okFetch();
  assert.equal((await liveData(req("ind=EVIL&iso=IND"), { ip: nextIp(), fetchImpl: f })).status, 400);
  assert.equal((await liveData(req("ind=constructor&iso=IND"), { ip: nextIp(), fetchImpl: f })).status, 400);
  assert.equal((await liveData(req("ind=SP.POP.TOTL&iso=../../x"), { ip: nextIp(), fetchImpl: f })).status, 400);
  assert.equal((await liveData(req("ind=SP.POP.TOTL&iso=IND&x=" + "a".repeat(400)), { ip: nextIp(), fetchImpl: f })).status, 414);
  const flood = nextIp(); let last;
  for (let i = 0; i < 61; i++) last = await liveData(req("ind=SP.POP.TOTL&iso=IND"), { ip: flood, fetchImpl: f, store: new Map() });
  assert.equal(last.status, 429);
});

test("World Bank down: stale answer if we have one, else a plain 502 that never caches", async () => {
  const store = new Map(), t = Date.UTC(2026, 11, 23);
  await liveData(req("ind=SP.DYN.LE00.IN&iso=IND"), { ip: nextIp(), fetchImpl: okFetch([{}, [{ countryiso3code: "IND", date: "2023", value: 72.0 }]]), store, now: t });
  const down = async () => { throw new Error("timeout"); };
  const stale = await liveData(req("ind=SP.DYN.LE00.IN&iso=IND"), { ip: nextIp(), fetchImpl: down, store, now: t + 7 * 3600_000 });
  assert.equal(stale.status, 200); assert.equal((await stale.json()).stale, true);
  const none = await liveData(req("ind=SP.DYN.LE00.IN&iso=USA"), { ip: nextIp(), fetchImpl: down, store, now: t });
  assert.equal(none.status, 502); assert.equal(none.headers.get("cache-control"), "no-store");
  const huge = async () => new Response("x".repeat(2_000_001), { status: 200 });
  assert.equal((await liveData(req("ind=SP.POP.TOTL&iso=USA"), { ip: nextIp(), fetchImpl: huge, store: new Map() })).status, 502);
  const missing = await liveData(req("ind=SP.POP.TOTL&iso=ATA"), { ip: nextIp(), fetchImpl: okFetch(), store: new Map() });
  assert.equal(missing.status, 404);
});

test("every indicator has a label and a unit the studio understands", () => {
  for (const v of Object.values(INDICATORS)) { assert.ok(v.label.length > 3); assert.ok(["", "$", "%", "years"].includes(v.unit)); }
});
