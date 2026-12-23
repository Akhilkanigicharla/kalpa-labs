import test from "node:test";
import assert from "node:assert/strict";
import { createRenderer, credits, DATA_CREDIT } from "../src/render/frame.js";
import { subSize, wordIndex, wrap } from "../src/render/text.js";
import { classify, worldCopies } from "../src/render/map.js";
import { compile } from "../src/story/compile.js";
import { clean } from "../src/story/schema.js";
import { fromTemplate, TEMPLATES } from "../src/story/templates.js";
import { world, fakeCtx, FakePath } from "./helpers.js";

const SIZES = { "9:16": [1080, 1920], "1:1": [1080, 1080], "16:9": [1920, 1080] };

function draw(story, t, aspect, opts = {}) {
  const [W, H] = SIZES[aspect];
  const ctx = fakeCtx(W, H);
  const render = createRenderer({ world: world(), makePath: () => new FakePath() });
  render(ctx, compile(clean({ ...story, aspect }), world()), t, { W, H, ...opts });
  return { ctx, W, H };
}

test("every template draws in every aspect with all text inside the frame", () => {
  for (const tp of TEMPLATES) for (const aspect of Object.keys(SIZES)) {
    const story = fromTemplate(tp.id), c = compile(clean({ ...story, aspect }), world());
    for (const t of [0.5, c.total / 2, c.total - 0.1]) {
      const { ctx, W, H } = draw(story, t, aspect);
      for (const x of ctx.texts) assert.ok(x.y >= 0 && x.y <= H && x.x >= -1 && x.x <= W, `${tp.id} ${aspect} t=${t}: "${x.text}" at ${x.x},${x.y}`);
      assert.ok(ctx.counts.fill >= 2, `${tp.id} ${aspect}: land is filled`);
    }
  }
});

test("free tier shows the mark; Pro does not", () => {
  const s = fromTemplate("salt-march");
  assert.ok(draw(s, 1, "9:16", { watermark: true }).ctx.texts.some((x) => x.text === "Made with Kalpa Map Story"));
  assert.ok(!draw(s, 1, "9:16", { watermark: false }).ctx.texts.some((x) => /Kalpa Map Story/.test(x.text)));
});

test("subtitles: big enough to read on every aspect, current word in order", () => {
  for (const [W, H] of Object.values(SIZES)) assert.ok(subSize(Math.min(W, H) / 100) >= 0.022 * H, `${W}x${H}`);
  assert.equal(wordIndex(10, 0, 5), 0);
  assert.equal(wordIndex(10, 5, 5), 9);
  assert.ok(wordIndex(10, 2.5, 5) > 2 && wordIndex(10, 2.5, 5) < 8);
  const ctx = fakeCtx();
  ctx.font = "600 50px x";
  const lines = wrap(ctx, "one two three four five six seven eight nine ten eleven twelve".split(" "), 300);
  assert.ok(lines.length > 2 && lines.flat().length === 12);
});

test("Telugu subtitles are drawn as words (canvas shapes them)", () => {
  const { ctx } = draw(fromTemplate("telangana-te"), 3.5, "9:16");
  assert.ok(ctx.texts.some((x) => /[\u0C00-\u0C7F]/.test(x.text)));
});

test("live data: legend drawn and source credit added with the year", () => {
  const story = { scenes: [{ duration: 4, view: "world", choropleth: { ind: "SP.POP.TOTL", label: "Population", year: "2024", values: { IND: 1.45e9, CHN: 1.41e9, USA: 3.4e8, BRA: 2.1e8, NGA: 2.2e8, FRA: 6.8e7 } } }] };
  const { ctx } = draw(story, 3, "16:9");
  assert.ok(ctx.texts.some((x) => x.text.startsWith("Population (2024)")));
  assert.ok(ctx.texts.some((x) => x.text.includes(DATA_CREDIT + ", 2024")));
  assert.equal(credits(clean({ credit: "Sources: NCERT", scenes: [{}] })), "Sources: NCERT");
  const cl = classify({ A: 1, B: 2, C: 3, D: 4, E: 5, F: 6, G: 7, H: 8, I: 9, J: 10 });
  assert.equal(cl.cls(1), 0); assert.equal(cl.cls(10), 4); assert.equal(cl.cls(NaN), -1);
});

test("a camera over the Pacific draws the world twice", () => {
  assert.deepEqual(worldCopies([150, -10, 230, 40]), [0, 360]);
  assert.deepEqual(worldCopies([-10, -10, 30, 40]), [0]);
});

test("a frame of the 9:16 template draws fast enough for live preview", () => {
  const story = fromTemplate("salt-march"), c = compile(story, world());
  const render = createRenderer({ world: world(), makePath: () => new FakePath() });
  const ctx = fakeCtx();
  render(ctx, c, 1, { W: 1080, H: 1920 });
  const t0 = performance.now();
  for (let i = 0; i < 60; i++) render(ctx, c, (i / 60) * c.total, { W: 1080, H: 1920 });
  assert.ok((performance.now() - t0) / 60 < 25, "under 25 ms a frame (fake canvas, cached paths)");
});
