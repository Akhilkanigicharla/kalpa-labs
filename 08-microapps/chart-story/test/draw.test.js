// Every frame of every chart type, aspect and theme draws on a recording 2D context: no throw, no NaN coordinates,
// watermark only on the free tier, source line and subtitles burned in, and the last frame holds (research item 6).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { drawFrame, WATERMARK } from '../web/js/draw.js';
import { defaultProject, timeline, CHARTS, ASPECTS, sanitizeModel } from '../web/js/project.js';
import { frameSize } from '../web/js/export.js';

const ex = JSON.parse(readFileSync(new URL('../web/examples/gdp.json', import.meta.url), 'utf8'));
const gdp = { data: sanitizeModel(ex) };

function recorder() {
  const calls = [];
  let fontPx = 10;
  const bad = [];
  const ctx = new Proxy({}, {
    get(o, k) {
      if (k === 'calls') return calls;
      if (k === 'bad') return bad;
      if (k in o) return o[k];
      if (k === 'measureText') return (s) => ({ width: String(s).length * fontPx * 0.55 });
      return (...args) => {
        calls.push([k, ...args]);
        args.forEach((a) => { if (typeof a === 'number' && !Number.isFinite(a)) bad.push([k, ...args]); });
      };
    },
    set(o, k, v) {
      o[k] = v;
      if (k === 'font') { const m = /(\d+)px/.exec(v); fontPx = m ? Number(m[1]) : fontPx; }
      if (k === 'globalAlpha' && !Number.isFinite(v)) bad.push(['globalAlpha', v]);
      return true;
    },
  });
  return ctx;
}

function project(chart, aspect = '9:16', themeName = 'light') {
  const p = defaultProject(gdp.data);
  p.title = 'GDP of the biggest economies'; p.subtitle = 'Current US dollars'; p.source = 'World Bank, CC BY 4.0';
  p.style = { ...p.style, chart, aspect, theme: themeName, unit: { style: 'short', prefix: '$', suffix: '', decimals: 1 } };
  p.scenes[0].caption = 'Who grew the most in thirty years?';
  p.scenes[1].caption = 'Watch China close the gap';
  return p;
}

const texts = (ctx) => ctx.calls.filter((c) => c[0] === 'fillText').map((c) => String(c[1]));

test('every chart type, aspect and theme draws every frame with finite numbers', () => {
  assert.ok(gdp.data.names.length >= 10 && gdp.data.periods.length >= 10, 'example data loaded');
  for (const chart of CHARTS) for (const aspect of Object.keys(ASPECTS)) for (const th of ['light', 'dark']) {
    const p = project(chart, aspect, th), tl = timeline(p), [W, H] = frameSize(aspect, 720);
    for (let t = 0; t <= tl.total; t += 0.37) {
      const ctx = recorder();
      drawFrame(ctx, W, H, p, t, { tl });
      assert.deepEqual(ctx.bad, [], `${chart} ${aspect} ${th} t=${t.toFixed(2)}`);
    }
  }
});

test('watermark only on the free tier; source line and subtitles are burned in', () => {
  const p = project('race'), tl = timeline(p);
  const free = recorder(); drawFrame(free, 720, 1280, p, 5, { watermark: true, tl });
  const pro = recorder(); drawFrame(pro, 720, 1280, p, 5, { watermark: false, tl });
  assert.ok(texts(free).includes(WATERMARK));
  assert.ok(!texts(pro).includes(WATERMARK));
  assert.ok(texts(pro).some((s) => s.startsWith('Source: World Bank')));
  const sub = recorder(); drawFrame(sub, 720, 1280, p, 3 + 16 * 0.69, { tl });
  assert.ok(texts(sub).some((s) => s.includes('Watch China close the gap')), 'whole caption shown by 70% of the scene');
});

test('the race ends on a held final frame (same drawing for the last 1.5 s)', () => {
  const p = project('race'), tl = timeline(p), chart = tl.parts[1];
  const a = recorder(); drawFrame(a, 720, 1280, p, chart.end - 1.4, { tl });
  const b = recorder(); drawFrame(b, 720, 1280, p, chart.end - 0.05, { tl });
  const strip = (ctx) => JSON.stringify(ctx.calls.filter((c) => c[0] === 'fillText' || c[0] === 'fillRect'));
  assert.equal(strip(a), strip(b));
});

test('cards show the leader first with its change since the first period', () => {
  const p = project('cards'), tl = timeline(p), chart = tl.parts[1];
  const ctx = recorder(); drawFrame(ctx, 1080, 1080, { ...p, style: { ...p.style, aspect: '1:1' } }, chart.end - 0.1, { tl });
  const t = texts(ctx);
  const s = gdp.data, last = s.periods.length - 1;
  const leader = s.names[s.values.map((r) => r[last] ?? -1).indexOf(Math.max(...s.values.map((r) => r[last] ?? -1)))];
  assert.ok(t.includes(leader));
  assert.ok(t.some((x) => /since/.test(x)));
});

test('an empty project draws a prompt, not an error', () => {
  const p = defaultProject(), ctx = recorder();
  drawFrame(ctx, 720, 1280, p, 4, {});
  assert.ok(texts(ctx).includes('Add data to see your chart'));
});
