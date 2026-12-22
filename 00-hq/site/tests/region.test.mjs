// Worldwide prices (22 Dec 2026): /api/region and /region.js. Run: node --test 00-hq/site/tests/region.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import handler, { config } from "../netlify/functions/region.mjs";
import { regionFor, regionFromTimeZone, EU_EEA_UK, INDIA_TZ, HOLD_EU_UK } from "../netlify/functions/_region/core.mjs";

const browser = (() => {
  const ctx = {};
  vm.runInNewContext(readFileSync(new URL("../region.js", import.meta.url), "utf8"), ctx);
  return ctx.KalpaRegion;
})();

test("India, abroad, EU/UK hold and unknown", () => {
  assert.deepEqual(regionFor("IN"), { country: "IN", region: "in", hold: false });
  assert.deepEqual(regionFor("us"), { country: "US", region: "intl", hold: false });
  assert.deepEqual(regionFor("AE"), { country: "AE", region: "intl", hold: false });
  assert.equal(regionFor("DE").hold, HOLD_EU_UK);
  assert.equal(regionFor("GB").hold, HOLD_EU_UK);
  assert.equal(regionFor("DE", { hold: false }).hold, false);
  for (const bad of [undefined, null, "", "X", "IND", "<s>", 42, "1N"]) assert.deepEqual(regionFor(bad), { country: "", region: "", hold: false });
});

test("time-zone fallback", () => {
  assert.equal(regionFromTimeZone("Asia/Kolkata"), "in");
  assert.equal(regionFromTimeZone("Asia/Calcutta"), "in");
  assert.equal(regionFromTimeZone("America/New_York"), "intl");
  assert.equal(regionFromTimeZone("UTC"), "");
  assert.equal(regionFromTimeZone(undefined), "");
  assert.equal(browser.fromTimeZone("Asia/Kolkata"), "in");
  assert.equal(browser.fromTimeZone("Europe/London"), "intl");
  assert.equal(browser.fromTimeZone("UTC"), "");
});

test("browser copy of the rules matches the server", () => {
  assert.deepEqual([...browser.EU_EEA_UK].sort(), [...EU_EEA_UK].sort());
  assert.deepEqual([...browser.INDIA_TZ].sort(), [...INDIA_TZ].sort());
  assert.equal(EU_EEA_UK.size, 31); // 27 EU + Iceland, Liechtenstein, Norway (EEA) + UK
});

test("GET /api/region answers from Netlify geo, never cached", async () => {
  assert.equal(config.path, "/api/region");
  const res = await handler(new Request("https://x/api/region"), { geo: { country: { code: "IN", name: "India" } } });
  assert.equal(res.status, 200);
  assert.deepEqual(await res.json(), { country: "IN", region: "in", hold: false });
  assert.match(res.headers.get("cache-control"), /no-store/);
  const fr = await handler(new Request("https://x/api/region"), { geo: { country: { code: "FR" } } });
  assert.deepEqual(await fr.json(), { country: "FR", region: "intl", hold: HOLD_EU_UK });
  for (const ctx of [undefined, {}, { geo: {} }, { geo: { country: null } }]) {
    const r = await handler(new Request("https://x/api/region"), ctx);
    assert.deepEqual(await r.json(), { country: "", region: "", hold: false });
  }
});

// A tiny DOM: enough for apply().
function fakeDoc(nodes) {
  const attrs = {};
  return {
    documentElement: { setAttribute: (k, v) => { attrs[k] = v; } }, attrs,
    querySelectorAll(sel) {
      const want = [...sel.matchAll(/\[([a-z-]+)/g)].map((m) => m[1]);
      return nodes.filter((n) => want.every((a) => a in n.a));
    },
  };
}
const node = (a, text = "") => ({ a, hidden: "data-hold-show" in a, textContent: text, getAttribute(k) { return this.a[k]; } });

test("apply(): India shows rupees, abroad shows dollars, EU/UK waits", () => {
  const mk = () => [node({ "data-region-only": "in" }), node({ "data-region-only": "intl" }),
    node({ "data-price-in": "₹299", "data-price-intl": "$9" }, "₹299 or $9"), node({ "data-hold-hide": "" }),
    node({ "data-hold-show": "" }), node({ "data-region-switch": "" })];
  let n = mk(); let d = fakeDoc(n);
  browser.apply(d, { region: "in", hold: false });
  assert.equal(d.attrs["data-region"], "in");
  assert.deepEqual(n.slice(0, 2).map((x) => x.hidden), [false, true]);
  assert.equal(n[2].textContent, "₹299");
  assert.equal(n[3].hidden, false); assert.equal(n[4].hidden, true);
  assert.match(n[5].textContent, /outside India/);

  n = mk(); d = fakeDoc(n);
  browser.apply(d, { region: "intl", hold: false });
  assert.deepEqual(n.slice(0, 2).map((x) => x.hidden), [true, false]);
  assert.equal(n[2].textContent, "$9");
  assert.equal(n[3].hidden, false); assert.equal(n[4].hidden, true);

  n = mk(); d = fakeDoc(n);
  browser.apply(d, { region: "intl", hold: true });
  assert.equal(n[3].hidden, true); assert.equal(n[4].hidden, false);

  n = mk(); d = fakeDoc(n);
  browser.apply(d, { region: "in", hold: true });   // an EU visitor who chose rupees (Indian card) is not held
  assert.equal(n[3].hidden, false); assert.equal(n[4].hidden, true);

  n = mk(); d = fakeDoc(n);
  browser.apply(d, { region: "", hold: false });    // unknown: page left as written, both prices visible
  assert.equal(d.attrs["data-region"], undefined);
  assert.equal(n[2].textContent, "₹299 or $9");
  assert.deepEqual(n.slice(0, 2).map((x) => x.hidden), [false, false]);
});

test("rate limit: 429 past the limit for one visitor, others unaffected", async () => {
  const { LIMIT } = await import("../netlify/functions/_region/core.mjs");
  const ctx = { ip: "203.0.113.9", geo: { country: { code: "US" } } };
  let last;
  for (let i = 0; i <= LIMIT; i++) last = await handler(new Request("https://x/api/region"), ctx);
  assert.equal(last.status, 429);
  const other = await handler(new Request("https://x/api/region"), { ip: "198.51.100.4", geo: { country: { code: "US" } } });
  assert.equal(other.status, 200);
});
