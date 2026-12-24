import test from "node:test";
import assert from "node:assert/strict";
import { INDICATORS, fetchLive, liveNumber, liveChoropleth, resetLiveCache } from "../src/data/live.js";
import { INDICATORS as SERVER } from "../../../../00-hq/site/netlify/functions/_mapstory/live-data.mjs";
import { clean } from "../src/story/schema.js";
import { credits } from "../src/render/frame.js";

test("the studio's data list matches the server allow-list exactly (labels and units too)", () => {
  assert.deepEqual(INDICATORS.map((x) => x.id).sort(), Object.keys(SERVER).sort());
  for (const x of INDICATORS) assert.deepEqual({ label: x.label, unit: x.unit }, SERVER[x.id]);
});

const res = (body, status = 200) => new Response(JSON.stringify(body), { status });

test("fetchLive: one call per indicator+country, cached; refuses bad input before the network", async () => {
  resetLiveCache();
  const calls = [];
  const f = async (url) => { calls.push(url); return res({ ind: "SP.POP.TOTL", iso: "IND", v: 1450935791, y: "2024" }); };
  assert.equal((await fetchLive("SP.POP.TOTL", "ind", { fetchImpl: f })).ok, true);
  assert.equal((await fetchLive("SP.POP.TOTL", "IND", { fetchImpl: f })).ok, true);
  assert.deepEqual(calls, ["/map-story/api/data?ind=SP.POP.TOTL&iso=IND"]);
  assert.equal((await fetchLive("EVIL", "IND", { fetchImpl: f })).ok, false);
  assert.equal((await fetchLive("SP.POP.TOTL", "../x", { fetchImpl: f })).ok, false);
  assert.equal(calls.length, 1);
});

test("fetchLive: retries once on a 502 or a dropped connection, not on a 404; errors come back in words", async () => {
  resetLiveCache();
  let n = 0;
  const flaky = async () => (++n === 1 ? res({ error: "Live data is not answering right now." }, 502) : res({ ind: "SP.DYN.LE00.IN", iso: "USA", v: 78.4, y: "2023" }));
  const r = await fetchLive("SP.DYN.LE00.IN", "USA", { fetchImpl: flaky, wait: async () => {} });
  assert.equal(r.ok, true); assert.equal(n, 2);
  let m = 0;
  const missing = async () => { m++; return res({ error: "The World Bank has no recent figure for that country." }, 404); };
  const r2 = await fetchLive("SP.POP.TOTL", "ATA", { fetchImpl: missing, wait: async () => {} });
  assert.deepEqual([r2.ok, m], [false, 1]); assert.match(r2.error, /no recent figure/);
  const down = async () => { throw new TypeError("Failed to fetch"); };
  const r3 = await fetchLive("SP.POP.TOTL", "CHN", { fetchImpl: down, wait: async () => {} });
  assert.equal(r3.ok, false); assert.match(r3.error, /typed numbers still work/);
});

test("live number: formatted in the story's style and language, with its source year kept for the credit", () => {
  const data = { ind: "SP.POP.TOTL", iso: "IND", v: 1450935791, y: "2024" };
  assert.equal(liveNumber(null, data).value, "1.45 billion");
  assert.equal(liveNumber(null, data, { numfmt: "indian" }).value, "145.1 crore");
  assert.equal(liveNumber({ label: "People" }, data).label, "People");
  const story = clean({ scenes: [{ number: liveNumber(null, data) }] });
  assert.deepEqual(story.scenes[0].number.live, { ind: "SP.POP.TOTL", iso: "IND", year: "2024" });
  assert.match(credits(story), /World Bank WDI \(CC BY 4\.0\), 2024/);
  assert.equal(liveNumber(null, { ind: "SP.URB.TOTL.IN.ZS", iso: "IND", v: 36.4, y: "2023" }).value, "36.4%");
});

test("live colouring: only real ISO codes and numbers survive; mixed years become a range", () => {
  const ch = liveChoropleth({ ind: "SP.DYN.LE00.IN", values: { IND: { v: 72, y: "2023" }, USA: { v: 78, y: "2022" }, bad: { v: 1, y: "2023" }, CHN: { v: null, y: "2023" } } });
  assert.deepEqual(ch.values, { IND: 72, USA: 78 });
  assert.equal(ch.year, "2022-2023"); assert.equal(ch.label, "Life expectancy");
  const story = clean({ scenes: [{ choropleth: ch }] });
  assert.equal(story.scenes[0].choropleth.year, "2022-2023");
});
