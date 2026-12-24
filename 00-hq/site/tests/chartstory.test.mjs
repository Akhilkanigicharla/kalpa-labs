// Chart Story live data proxy + Pro skill download + catalog (23 Dec 2026). No network: upstream fetch is faked.
// node --test 00-hq/site/tests/chartstory.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import CATALOG from "../netlify/functions/_apps/catalog.json" with { type: "json" };
import { unlockKey, unlockSig } from "../netlify/functions/_apps/pay-core.mjs";
import { _reset } from "../netlify/functions/_apps/sales.mjs";
import { plan, dataRequest, upstream, wbToCsv, owidCheck, sheetCheck, okRedirectHost, _cache, MAX_BYTES, PER_MINUTE } from "../netlify/functions/_chartdata/core.mjs";
import { skillZip } from "../netlify/functions/_chartdata/skill.mjs";

const RZ = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: "u".repeat(40) };
let n = 0;
const ip = () => `10.9.0.${++n}`;
const get = (q) => new Request(`https://kalpalabs.dpdns.org/chart-story/api/data?${q}`);
const qs = (s) => new URLSearchParams(s);
const WB = JSON.stringify([{ page: 1, pages: 1, total: 2 }, [
  { indicator: { id: "SP.POP.TOTL", value: "Population, total" }, country: { id: "IN", value: "India" }, countryiso3code: "IND", date: "2023", value: 1438069596 },
  { indicator: { id: "SP.POP.TOTL", value: "Population, total" }, country: { id: "CN", value: "China" }, countryiso3code: "CHN", date: "2023", value: null },
]]);
const okFetch = (body, { status = 200, type = "application/json" } = {}) => {
  const calls = [];
  const f = async (url, init) => { calls.push({ url, init }); return new Response(body, { status, headers: { "content-type": type } }); };
  f.calls = calls;
  return f;
};

beforeEach(() => { _cache.clear(); _reset(); });

test("plan: the upstream address is built from checked parts; only three hosts", () => {
  const wb = plan(qs("src=wb&ind=SP.POP.TOTL&c=IND;CHN&from=1990&to=2020"));
  assert.equal(wb.url, "https://api.worldbank.org/v2/country/IND;CHN/indicator/SP.POP.TOTL?format=json&per_page=20000&date=1990:2020");
  const ow = plan(qs("src=owid&slug=life-expectancy&c=India~United States&from=1950&to=2020"));
  assert.equal(ow.url, "https://ourworldindata.org/grapher/life-expectancy.csv?csvType=filtered&useColumnShortNames=false&country=India~United%20States&time=1950..2020");
  const sh = plan(qs("src=sheet&id=2PACX-" + "a".repeat(40) + "&gid=7"));
  assert.equal(sh.url, `https://docs.google.com/spreadsheets/d/e/2PACX-${"a".repeat(40)}/pub?gid=7&single=true&output=csv`);
  for (const p of [wb, ow, sh]) assert.ok(["api.worldbank.org", "ourworldindata.org", "docs.google.com"].includes(new URL(p.url).hostname));
});

test("plan: hostile or wrong parts are refused (SSRF, path tricks, header injection, huge lists)", () => {
  const bad = [
    "src=url&u=http://169.254.169.254/", "src=wb&ind=../../admin&c=IND", "src=wb&ind=SP.POP.TOTL&c=IND;../x", "src=wb&ind=SP.POP.TOTL&c=ind",
    "src=wb&ind=SP.POP.TOTL&c=" + Array.from({ length: 41 }, (_, i) => "A" + String.fromCharCode(65 + (i % 26)) + String.fromCharCode(65 + Math.floor(i / 26))).join(";"),
    "src=wb&ind=SP.POP.TOTL&c=IND&from=2020&to=1990", "src=wb&ind=SP.POP.TOTL&c=IND&from=99999",
    "src=owid&slug=Life_Expectancy&c=India", "src=owid&slug=life-expectancy&c=India%0d%0aHost:%20evil", "src=owid&slug=a/b&c=India",
    "src=owid&slug=x--y&c=India", "src=sheet&id=https://evil.example/x", "src=sheet&key=short", "src=sheet&id=2PACX-" + "a".repeat(40) + "&gid=1;2", "",
  ];
  for (const q of bad) assert.ok(plan(qs(q)).error, `refused: ${q}`);
});

test("redirects: only https and Google's own hosts; at most 2 hops", async () => {
  assert.equal(okRedirectHost("doc-0s-4c-sheets.googleusercontent.com"), true);
  assert.equal(okRedirectHost("googleusercontent.com.evil.com"), false);
  assert.equal(okRedirectHost("evil.com"), false);
  const to = (loc) => async () => new Response(null, { status: 302, headers: { location: loc } });
  assert.equal((await upstream("https://docs.google.com/x", to("http://doc-1.googleusercontent.com/y"))).status, 502, "http refused");
  assert.equal((await upstream("https://docs.google.com/x", to("https://127.0.0.1/admin"))).status, 502, "internal refused");
  assert.equal((await upstream("https://evil.com/x", okFetch("a"))).status, 502, "first host must be on the list");
  let hops = 0;
  const loop = async () => { hops++; return new Response(null, { status: 302, headers: { location: "https://a.googleusercontent.com/z" } }); };
  assert.equal((await upstream("https://docs.google.com/x", loop)).status, 502);
  assert.equal(hops, 3);
  const twoHop = async (url) => url.includes("googleusercontent") ? new Response("Name,2020\nA,1", { status: 200 }) : new Response(null, { status: 307, headers: { location: "https://doc-0.googleusercontent.com/pub" } });
  const r = await upstream("https://docs.google.com/x", twoHop);
  assert.equal(r.status, 200); assert.equal(r.text, "Name,2020\nA,1");
});

test("fetch: manual redirects, a timeout signal and no cookies or credentials sent", async () => {
  const f = okFetch(WB);
  await dataRequest(get("src=wb&ind=SP.POP.TOTL&c=IND;CHN"), { ip: ip(), fetchImpl: f });
  assert.equal(f.calls.length, 1);
  assert.equal(f.calls[0].init.redirect, "manual");
  assert.ok(f.calls[0].init.signal instanceof AbortSignal);
  assert.equal(f.calls[0].init.headers.cookie, undefined);
});

test("World Bank JSON becomes a long CSV with the source line; nulls stay empty", async () => {
  const r = await dataRequest(get("src=wb&ind=SP.POP.TOTL&c=IND;CHN&from=2023&to=2023"), { ip: ip(), fetchImpl: okFetch(WB) });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.csv, "Country,Year,\"Population, total\"\nIndia,2023,1438069596\nChina,2023,");
  assert.equal(j.source, "World Bank, Population, total (SP.POP.TOTL), CC BY 4.0");
  assert.match(r.headers.get("netlify-cdn-cache-control"), /s-maxage=3600/);
  assert.deepEqual(wbToCsv(JSON.stringify([{ message: [{ id: "120", value: "Invalid value" }] }]), "X.Y").error.length > 0, true);
  assert.ok(wbToCsv("<html>", "X").error);
});

test("OWID and sheet answers are checked before they reach the app", () => {
  assert.ok(owidCheck("Entity,Code,Year,Life expectancy\nIndia,IND,2020,70.1", "life-expectancy").csv);
  assert.ok(owidCheck("<!doctype html>", "x").error);
  assert.ok(sheetCheck("<html><body>Sign in</body></html>", "text/html").error);
  assert.equal(sheetCheck("\ufeffName,2020\nA,1", "text/csv").csv, "Name,2020\nA,1");
});

test("answers over 2 MB are cut and refused (413), never passed on", async () => {
  const big = "Entity,Code,Year,v\n" + "x".repeat(MAX_BYTES + 10);
  const r = await dataRequest(get("src=owid&slug=life-expectancy&c=India"), { ip: ip(), fetchImpl: okFetch(big, { type: "text/csv" }) });
  assert.equal(r.status, 413);
});

test("cache: a second identical call does not reach the source", async () => {
  const f = okFetch(WB);
  const who = ip();
  await dataRequest(get("src=wb&ind=SP.POP.TOTL&c=IND"), { ip: who, fetchImpl: f });
  const r2 = await dataRequest(get("src=wb&ind=SP.POP.TOTL&c=IND"), { ip: who, fetchImpl: f });
  assert.equal(f.calls.length, 1);
  assert.equal(r2.headers.get("x-cache-hit"), "true");
});

test("rate limit: 30 a minute per visitor, then 429 with retry-after", async () => {
  const who = ip(), f = okFetch(WB);
  let last;
  for (let i = 0; i <= PER_MINUTE; i++) last = await dataRequest(get("src=wb&ind=SP.POP.TOTL&c=IND"), { ip: who, fetchImpl: f });
  assert.equal(last.status, 429);
  assert.equal(last.headers.get("retry-after"), "60");
});

test("errors: timeouts, upstream failures, wrong method and long queries say what to do", async () => {
  const slow = async () => { throw Object.assign(new Error("t"), { name: "TimeoutError" }); };
  assert.equal((await dataRequest(get("src=wb&ind=SP.POP.TOTL&c=IND"), { ip: ip(), fetchImpl: slow })).status, 504);
  assert.equal((await dataRequest(get("src=owid&slug=nope&c=India"), { ip: ip(), fetchImpl: okFetch("", { status: 404 }) })).status, 404);
  assert.equal((await dataRequest(get("src=owid&slug=nope&c=India"), { ip: ip(), fetchImpl: okFetch("", { status: 403 }) })).status, 403);
  assert.equal((await dataRequest(get("src=wb&ind=SP.POP.TOTL&c=IND"), { ip: ip(), fetchImpl: okFetch("", { status: 500 }) })).status, 502);
  assert.equal((await dataRequest(new Request("https://k/chart-story/api/data?src=wb", { method: "POST" }), { ip: ip() })).status, 405);
  assert.equal((await dataRequest(get("src=wb&ind=" + "A".repeat(1200)), { ip: ip() })).status, 414);
  const e = await (await dataRequest(get("src=zzz"), { ip: ip() })).json();
  assert.match(e.error, /World Bank/);
});

const post = (body) => new Request("https://kalpalabs.dpdns.org/chart-story/api/skill", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
const rzp = async (url) => new Response(JSON.stringify(url.includes("/payments/") ? { id: "pay_X", status: "captured", amount_refunded: 0 } : {}), { status: 200 });
function unlock(item, pid = "pay_CSPRO0001") { const u = { item, pid, exp: 0 }; u.sig = unlockSig(u, unlockKey(RZ)); return u; }
function memStore(zip) { return { async get(k) { return k === "chart:zip" ? zip : null; } }; }

test("Pro skill download: only a signed chartstory-pro unlock gets the zip", async () => {
  const opts = { env: RZ, ip: ip(), fetchImpl: rzp };
  assert.equal((await skillZip(post({ unlock: unlock("chartstory-pro") }), { ...opts, store: memStore(null) })).status, 503);
  const ok = await skillZip(post({ unlock: unlock("chartstory-pro") }), { ...opts, ip: ip(), store: memStore("PK\u0003\u0004z") });
  assert.equal(ok.status, 200); assert.equal(ok.headers.get("content-type"), "application/zip");
  for (const item of ["chartstory", "photo", "mapstory"]) {
    assert.equal((await skillZip(post({ unlock: unlock(item) }), { ...opts, ip: ip(), store: memStore("PK") })).status, 402, item);
  }
  const forged = { ...unlock("chartstory-pro"), sig: "0".repeat(64) };
  assert.equal((await skillZip(post({ unlock: forged }), { ...opts, ip: ip(), store: memStore("PK") })).status, 402, "edited unlock refused");
  assert.equal((await skillZip(new Request("https://k/x"), { ...opts, ip: ip() })).status, 405);
});

test("catalog: Chart Story Pro is a proposal (₹999 / $19 one-time), off sale until Akhil's yes; old skill prices unchanged", () => {
  const c = CATALOG.items;
  for (const [k, amt, cur] of [["chartstory-pro-in", 99900, "INR"], ["chartstory-pro-intl", 1900, "USD"]]) {
    assert.equal(c[k].amount, amt); assert.equal(c[k].currency, cur);
    assert.equal(c[k].on_sale, false, `${k} waits for Akhil`);
    assert.equal(c[k].unlocks, "chartstory-pro"); assert.equal(c[k].days, 0); assert.equal(c[k].app, "/chart-story/");
    assert.ok(c[k].off && c[k].what && c[k].next);
  }
  assert.equal(c["chartstory-in"].amount, 29900); assert.equal(c["chartstory-intl"].amount, 900);
});
