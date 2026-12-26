// Chart Story web app: project, timeline, history, XLSX, live-data links, export plan and unlock, in node.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as fflate from '../web/vendor/fflate.min.js';
import { defaultProject, sanitize, timeline, sceneAt, captionWords, exportSeconds, moveScene, FREE_SECONDS, MAX_TOTAL } from '../web/js/project.js';
import { History, debounce } from '../web/js/store.js';
import { readXlsx, unescapeXml, colIndex, blocks, dateStyles, excelDate, sheetRows } from '../web/js/xlsx.js';
import { sheetFromUrl, query, fetchLive, PRESETS, RX } from '../web/js/live.js';
import { frameSize, codecsFor, plan, fileName } from '../web/js/export.js';
import { readStored, checkUnlock, restoreUnlock, ITEM } from '../web/js/unlock.js';
import { fromRows } from '../web/js/data.js';
import { autoCard } from '../web/js/draw.js';

test('project: stored or imported projects are cleaned before use', () => {
  const p = sanitize({ title: 'x'.repeat(500), style: { chart: 'pie', aspect: '4:3', brand: 'red', top: 99, unit: { style: 'evil', decimals: 9 } },
    scenes: [{ type: 'chart', duration: 999, caption: 'hi', chart: 'line' }, { type: '<script>' }], data: { names: ['A'], periods: ['1', '2'], values: [[1, 'x']] }, extra: 1 });
  assert.equal(p.title.length, 120);
  assert.deepEqual([p.style.chart, p.style.aspect, p.style.brand, p.style.top, p.style.unit.style, p.style.unit.decimals], ['race', '9:16', '', 15, 'indian', 4]);
  assert.equal(p.scenes.length, 1); assert.equal(p.scenes[0].duration, 60); assert.equal(p.scenes[0].chart, 'line');
  assert.deepEqual(p.data.values, [[1, null]]);
  assert.equal(p.extra, undefined);
  assert.deepEqual(sanitize(null).scenes.length, 3);
  assert.equal(sanitize({ style: { __proto__: { chart: 'line' } } }).style.chart, 'race');
});

test('timeline: one clock for scenes and subtitles; free tier stops at 10 s; 3 min cap', () => {
  const p = defaultProject();
  const tl = timeline(p);
  assert.equal(tl.total, 22);
  assert.equal(sceneAt(tl, 0).scene.type, 'title');
  assert.equal(sceneAt(tl, 3).scene.type, 'chart'); assert.equal(sceneAt(tl, 3).local, 0);
  assert.equal(sceneAt(tl, 99).scene.type, 'card', 'past the end shows the last scene');
  assert.equal(exportSeconds(tl, false), FREE_SECONDS); assert.equal(exportSeconds(tl, true), 22);
  const long = { ...p, scenes: Array.from({ length: 12 }, (_, i) => ({ id: 's' + i, type: 'card', duration: 60, caption: '' })) };
  assert.equal(timeline(long).total, MAX_TOTAL);
  assert.deepEqual(captionWords('one two three four', 0, 10), ['one']);
  assert.deepEqual(captionWords('one two three four', 7, 10), ['one', 'two', 'three', 'four']);
  assert.deepEqual(captionWords('', 3, 10), []);
  const moved = moveScene(p, p.scenes[0].id, 1);
  assert.equal(moved.scenes[1].type, 'title'); assert.equal(p.scenes[0].type, 'title', 'original unchanged');
});

test('closing card is written from the data', () => {
  const p = defaultProject(fromRows([['Name', '2000', '2024'], ['A', '10', '15'], ['B', '20', '30']]));
  p.style.unit = { style: 'western', prefix: '$', suffix: ' bn', decimals: 0 };
  assert.equal(autoCard(p), 'B leads in 2024: $30 bn (+50% since 2000)');
});

test('undo / redo history: 100 steps, redo cleared by a new edit', () => {
  const h = new History(3);
  for (const s of ['a', 'b', 'c', 'd', 'e']) h.push(s);
  assert.equal(h.push('e'), false, 'same state is no new step');
  assert.equal(h.undo(), 'd'); assert.equal(h.undo(), 'c'); assert.equal(h.undo(), 'b'); assert.equal(h.undo(), null, 'limit kept');
  assert.equal(h.redo(), 'c');
  h.push('x'); assert.equal(h.canRedo, false);
});

test('debounce waits for the pause and flush runs at once', async () => {
  let n = 0;
  const d = debounce(() => n++, 20);
  d(); d(); d();
  assert.equal(n, 0);
  await new Promise((r) => setTimeout(r, 40));
  assert.equal(n, 1);
  d(); d.flush(); assert.equal(n, 2);
});

test('xlsx: a date cell is read as its date, not as the number Excel keeps', () => {
  const styles = dateStyles('<styleSheet><numFmts count="3"><numFmt numFmtId="164" formatCode="mmm\\-yy"/><numFmt numFmtId="165" formatCode="&quot;day &quot;0.0"/><numFmt numFmtId="166" formatCode="[Red]#,##0"/></numFmts>'
    + '<cellStyleXfs><xf numFmtId="14"/></cellStyleXfs><cellXfs><xf numFmtId="0"/><xf numFmtId="14"><alignment/></xf><xf numFmtId="164"/><xf numFmtId="165"/><xf numFmtId="166"/></cellXfs></styleSheet>');
  assert.deepEqual([...styles], ['1', '2'], 'only real date formats');
  const xml = '<row r="1"><c r="A1" s="1"><v>45292</v></c><c r="B1" s="2"><v>45323</v></c><c r="C1" s="0"><v>45292</v></c><c r="D1" s="1" t="s"><v>0</v></c></row>';
  assert.deepEqual(sheetRows(xml, ['Name'], { styles, from1904: false })[0], ['2024-01-01', '2024-02-01', '45292', 'Name']);
  assert.equal(excelDate('43830', true), '2024-01-01', 'old Mac files count from 1904');
  assert.deepEqual([...dateStyles('')], []);
});

test('xlsx: first sheet by its relationship, shared and rich strings, inline strings, entities, gaps', () => {
  const rows = readXlsx(new Uint8Array(readFileSync(new URL('./fixtures/sample.xlsx', import.meta.url))), fflate);
  assert.deepEqual(rows[0], ['Country', '2000', '', '2001']);
  assert.deepEqual(rows[1], ['India & Co', '10.5', '', '20']);
  assert.deepEqual(rows[2], ['China', '30', '', 'TRUE']);
  assert.deepEqual(rows[3], ['తెలుగు', '7']);
  assert.deepEqual(rows[4], ['=CMD()'], 'formula-looking text stays text');
  assert.equal(unescapeXml('&lt;b&gt; &#x41; &unknown; &'), '<b> A &unknown; &');
  assert.equal(colIndex('A1'), 0); assert.equal(colIndex('BC12'), 54);
  assert.equal(blocks('<rows><row r="1"/><row r="2">x</row>', 'row').length, 2);
  assert.throws(() => readXlsx(new Uint8Array([1, 2, 3]), fflate), /not a readable/);
  assert.throws(() => readXlsx(new Uint8Array(3 * 1024 * 1024), fflate), /over 2 MB/);
});

test('live: Google Sheets links are recognised; anything else is refused before any request', () => {
  const id = '2PACX-1vT' + 'a'.repeat(40);
  assert.deepEqual(sheetFromUrl(`https://docs.google.com/spreadsheets/d/e/${id}/pub?gid=12&single=true&output=csv`), { id, gid: '12' });
  assert.deepEqual(sheetFromUrl('https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz0123456789/edit#gid=5'), { key: '1AbCdEfGhIjKlMnOpQrStUvWxYz0123456789', gid: '5' });
  for (const bad of ['http://docs.google.com/spreadsheets/d/e/' + id + '/pub', 'https://docs.google.com.evil.com/spreadsheets/d/e/' + id, 'https://evil.com/?u=docs.google.com',
    'javascript:alert(1)', 'not a url', 'https://docs.google.com/document/d/abc/edit']) assert.equal(sheetFromUrl(bad), null, bad);
  assert.equal(query({ src: 'wb', ind: 'SP.POP.TOTL', c: 'IND;CHN', empty: '' }), '/chart-story/api/data?src=wb&ind=SP.POP.TOTL&c=IND%3BCHN');
  for (const p of PRESETS) {
    if (p.src === 'wb') { assert.ok(RX.ind.test(p.ind)); assert.ok(p.c.split(';').every((c) => RX.iso3.test(c))); }
    else { assert.ok(RX.slug.test(p.slug)); assert.ok(p.c.split('~').every((c) => RX.entity.test(c))); }
  }
});

test('live: plain-language results for every answer', async () => {
  const f = (status, body) => async () => new Response(JSON.stringify(body), { status });
  assert.equal((await fetchLive({ src: 'wb' }, { fetchImpl: f(200, { csv: 'a,b', source: 'World Bank' }) })).ok, true);
  assert.match((await fetchLive({}, { fetchImpl: f(429, {}) })).message, /Too many/);
  assert.match((await fetchLive({}, { fetchImpl: f(400, { error: 'That World Bank code' }) })).message, /World Bank code/);
  assert.match((await fetchLive({}, { fetchImpl: async () => { throw new TypeError('offline'); } })).message, /saved/);
});

test('export: even sizes per aspect, free = 720p with watermark and 10 s, Pro = chosen size', () => {
  assert.deepEqual(frameSize('9:16', 720), [720, 1280]);
  assert.deepEqual(frameSize('16:9', 1080), [1920, 1080]);
  assert.deepEqual(frameSize('1:1', 2160), [2160, 2160]);
  assert.deepEqual(frameSize('9:16', 2160), [2160, 3840]);
  assert.equal(codecsFor(2160, 3840)[0], 'avc1.640033');
  const p = defaultProject();
  const free = plan(p, { size: 2160, pro: false });
  assert.deepEqual([free.w, free.h, free.seconds, free.watermark, free.frames], [720, 1280, 10, true, 300]);
  const pro = plan(p, { size: 1080, pro: true });
  assert.deepEqual([pro.w, pro.h, pro.seconds, pro.watermark], [1080, 1920, 22, false]);
  assert.equal(fileName({ title: 'GDP: Top 10 — 2024!' }, { w: 720, h: 1280, type: 'mp4' }), 'gdp-top-10-2024-720x1280.mp4');
  assert.equal(fileName({ title: 'తెలుగు' }, { w: 1, h: 1, type: 'webm' }), 'chart-story-1x1.webm');
});

test('unlock: shape alone is never paid; the server must say yes for this item', async () => {
  const mem = (v) => ({ getItem: () => v, setItem() {} });
  const good = { item: ITEM, pid: 'pay_ABCDEF123', exp: 0, sig: 'a'.repeat(64) };
  assert.equal(readStored(mem(JSON.stringify(good))).pid, 'pay_ABCDEF123');
  assert.equal(readStored(mem(JSON.stringify({ ...good, item: 'photo' }))), null);
  assert.equal(readStored(mem('{bad json')), null);
  const yes = async () => new Response(JSON.stringify({ ok: true, item: ITEM, exp: 0 }), { status: 200 });
  const no = async () => new Response(JSON.stringify({ ok: false }), { status: 200 });
  assert.equal((await checkUnlock(mem(JSON.stringify(good)), { fetchImpl: yes })).paid, true);
  assert.equal((await checkUnlock(mem(JSON.stringify(good)), { fetchImpl: no })).why, 'refused');
  assert.equal((await checkUnlock(mem(null), { fetchImpl: yes })).why, 'none');
  assert.equal((await checkUnlock(mem(JSON.stringify(good)), { fetchImpl: async () => { throw new Error('x'); } })).why, 'offline');
  assert.match((await restoreUnlock(mem(null), 'hello')).message, /pay_/);
});
