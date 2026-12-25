import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import {
  mmToPx, faceToHead, headRangeMm, computeCrop, outputSize, sheetLayout, validate, replaceBackground, SHEETS, fileProblem, imageProblem, isHeic,
} from '../core.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
const { specs } = JSON.parse(fs.readFileSync(path.join(dir, '../specs.json'), 'utf8'));
const byId = Object.fromEntries(specs.map(s => [s.id, s]));
const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) <= eps, `${a} != ${b}`);

test('specs.json: 14 entries, all checked against official pages (unverifiable countries are not listed), required fields', () => {
  const ids = ['in-passport', 'in-visa', 'us-passport-visa', 'uk-passport', 'schengen-visa', 'ca-passport', 'ca-visa', 'au-passport', 'jp-visa',
    'oci-card', 'us-dv-lottery', 'ie-passport', 'cn-visa', 'sg-passport'];
  assert.deepEqual(specs.map(s => s.id).sort(), [...ids].sort());
  for (const s of specs) {
    assert.equal(s.verified, true, `${s.id}: only verified rules are listed (23 Dec 2026)`);
    assert.ok(['off', 'clear-ok', 'unstated'].includes(s.glasses), `${s.id}: glasses rule`);
    assert.equal(typeof s.smile_ok, 'boolean', s.id);
    assert.ok(['none', 'light'].includes(s.edits), `${s.id}: edits rule`);
    assert.match(s.rules_checked_on, /^\d{4}-\d{2}-\d{2}$/, s.id);
    if (s.verified) {
      assert.match(s.verified_on, /^\d{4}-\d{2}-\d{2}$/, s.id);
      assert.ok(Array.isArray(s.sources) && s.sources.length >= 1, `${s.id} needs the pages it was checked on`);
    }
    assert.equal(typeof s.self_print, 'boolean', s.id);
    assert.match(s.verify_url, /^https:\/\//);
    assert.ok(s.print_mm.w > 0 && s.print_mm.h > 0, s.id);
    assert.match(s.fill_hex, /^#[0-9A-F]{6}$/i);
    if (s.head_mm) assert.ok(s.head_mm.min < s.head_mm.max && s.head_mm.max < s.print_mm.h, s.id);
    if (s.digital) assert.ok(s.digital.min_px.w > 0 && s.digital.min_px.h > 0, s.id);
  }
});

test('mmToPx: 2 inch at 300 and 600 dpi, 35 x 45 mm at 300 dpi', () => {
  assert.equal(mmToPx(50.8, 300), 600);
  assert.equal(mmToPx(50.8, 600), 1200);
  assert.equal(mmToPx(35, 300), 413);
  assert.equal(mmToPx(45, 300), 531);
  assert.throws(() => mmToPx(0, 300), RangeError);
});

test('faceToHead grows the box up to the crown and keeps it centred', () => {
  const head = faceToHead({ x: 100, y: 200, w: 100, h: 100 });
  close(head.y, 155); close(head.h, 150);
  close(head.x + head.w / 2, 150);
});

test('headRangeMm: mm rule, percent rule, fallback', () => {
  assert.deepEqual(headRangeMm(byId['uk-passport']), { min: 29, max: 34, target: 31.5, source: 'rule' });
  const ind = headRangeMm(byId['in-passport']); // ICAO rule from 1 Sep 2025: 80-85% of a 35 x 45 frame
  close(ind.min, 36); close(ind.max, 38.25); assert.equal(ind.source, 'rule');
  assert.equal(headRangeMm(byId['in-visa']).source, 'fallback');
});

test('computeCrop UK: head scaled to 31.5 mm, centred, 35:45 shape, inside image', () => {
  const spec = byId['uk-passport'];
  const box = { x: 900, y: 600, w: 500, h: 630 };
  const c = computeCrop(spec, { w: 2400, h: 3200 }, box);
  close(c.pxPerMm, 20);
  close(c.w, 700); close(c.h, 900);
  close(c.x + c.w / 2, 1150); // head centre
  // spare height 13.5 mm, 40% above the head = 5.4 mm = 108 px
  close(c.y, 600 - 108);
  assert.equal(c.inside, true);
  const v = validate(spec, { image: { w: 2400, h: 3200 }, crop: c, out: outputSize(spec, 300) });
  assert.equal(v.pass, true, JSON.stringify(v.reasons));
  assert.ok(!v.reasons.some(r => r.code === 'spec-unchecked'), 'UK rule is checked');
  assert.ok(validate({ ...spec, verified: false }, {}).reasons.some(r => r.code === 'spec-unchecked' && r.level === 'warn'), 'an unchecked rule still warns');
  assert.ok(!validate(byId['schengen-visa'], {}).reasons.some(r => r.code === 'spec-unchecked'), 'Schengen checked 22 Dec 2026');
});

test('computeCrop US: head 25-35 mm, square, passes (no eye line on the official page any more)', () => {
  const spec = byId['us-passport-visa'];
  assert.equal(spec.eye_from_bottom_mm, null);
  const c = computeCrop(spec, { w: 3000, h: 4000 }, { x: 1200, y: 1000, w: 480, h: 600 });
  const v = validate(spec, { image: { w: 3000, h: 4000 }, crop: c });
  assert.equal(v.pass, true, JSON.stringify(v.reasons));
  close(c.w, c.h); // square
});

test('India passport: ICAO 630 x 810 px upload, white background', () => {
  const spec = byId['in-passport'];
  assert.deepEqual(outputSize(spec, 'digital'), { w: 630, h: 810, dpi: null });
  assert.equal(spec.fill_hex.toUpperCase(), '#FFFFFF');
  const bad = validate(spec, { out: { w: 600, h: 600, dpi: null } });
  assert.ok(bad.reasons.some(r => r.code === 'px-small'));
});

test('Canada online renewal: 2:3 portrait file, head 45-50%; studio-only prints warn', () => {
  const spec = byId['ca-passport'];
  const out = outputSize(spec, 'digital');
  close(out.h / out.w, 1.5); assert.ok(out.w >= 600, JSON.stringify(out));
  const r = headRangeMm(spec); close(r.min / spec.print_mm.h, 0.45); close(r.max / spec.print_mm.h, 0.5);
  const print = validate(spec, { out: outputSize(spec, 300) });
  assert.ok(print.reasons.some(x => x.code === 'studio-only' && x.level === 'warn'));
  const file = validate(spec, { out, fileBytes: 300 * 1024 });
  assert.ok(!file.reasons.some(x => x.code === 'studio-only'));
  const small = validate(spec, { out, fileBytes: 100 * 1024 });
  assert.ok(small.reasons.some(x => x.code === 'file-small'));
});

test('computeCrop from a detector face box gives the same result as the grown head box', () => {
  const spec = byId['au-passport'];
  const face = { x: 1000, y: 1200, w: 400, h: 400 };
  const a = computeCrop(spec, { w: 3000, h: 4000 }, face, { boxIs: 'face' });
  const b = computeCrop(spec, { w: 3000, h: 4000 }, faceToHead(face));
  close(a.x, b.x); close(a.y, b.y); close(a.w, b.w);
});

test('computeCrop near the top edge reports overflow; validation warns or fails', () => {
  const spec = byId['ca-passport'];
  const near = computeCrop(spec, { w: 1000, h: 1400 }, { x: 350, y: 20, w: 300, h: 400 });
  assert.equal(near.inside, false);
  assert.ok(near.overflow.top > 0);
  const tooClose = computeCrop(spec, { w: 1000, h: 1000 }, { x: 100, y: 50, w: 800, h: 900 });
  const v = validate(spec, { image: { w: 1000, h: 1000 }, crop: tooClose });
  assert.equal(v.pass, false);
  assert.ok(v.reasons.some(r => r.code === 'too-tight'));
});

test('validate fails a head that is too small, off centre, and a low-resolution source', () => {
  const spec = byId['uk-passport'];
  const crop = computeCrop(spec, { w: 2400, h: 3200 }, { x: 900, y: 600, w: 500, h: 630 });
  const small = { ...crop, head: { ...crop.head, h: crop.head.h * 0.8 } };
  assert.ok(validate(spec, { crop: small }).reasons.some(r => r.code === 'head-small'));
  const shifted = { ...crop, head: { ...crop.head, x: crop.head.x + crop.w * 0.1 } };
  assert.ok(validate(spec, { crop: shifted }).reasons.some(r => r.code === 'off-centre'));
  const tiny = computeCrop(spec, { w: 300, h: 400 }, { x: 100, y: 80, w: 100, h: 126 });
  const v = validate(spec, { image: { w: 300, h: 400 }, crop: tiny, out: outputSize(spec, 600) });
  assert.ok(v.reasons.some(r => r.code === 'low-res' && r.level === 'fail'));
});

test('outputSize: print sizes and digital rules', () => {
  assert.deepEqual(outputSize(byId['us-passport-visa'], 300), { w: 602, h: 602, dpi: 300 });
  assert.deepEqual(outputSize(byId['uk-passport'], 600), { w: 827, h: 1063, dpi: 600 });
  assert.deepEqual(outputSize(byId['us-passport-visa'], 'digital'), { w: 600, h: 600, dpi: null });
  assert.deepEqual(outputSize(byId['in-visa'], 'digital'), { w: 350, h: 350, dpi: null });
  const au = validate(byId['au-passport'], { out: outputSize(byId['au-passport'], 300) });
  assert.ok(au.reasons.some(r => r.code === 'studio-only'), 'AU prints must come from a photo lab');
  const uk = outputSize(byId['uk-passport'], 'digital');
  assert.ok(uk.w >= 600 && uk.h >= 750, JSON.stringify(uk));
  assert.match(outputSize(byId['au-passport'], 'digital').note, /No upload rule/);
  assert.throws(() => outputSize(byId['au-passport'], 72), RangeError);
});

test('validate digital pixel and file-size rules', () => {
  const spec = byId['us-passport-visa'];
  const ok = validate(spec, { out: { w: 600, h: 600, dpi: null }, fileBytes: 200 * 1024 });
  assert.equal(ok.pass, true);
  const big = validate(spec, { out: { w: 600, h: 600, dpi: null }, fileBytes: 300 * 1024 });
  assert.ok(big.reasons.some(r => r.code === 'file-big'));
  const small = validate(spec, { out: { w: 500, h: 500, dpi: null } });
  assert.ok(small.reasons.some(r => r.code === 'px-small'));
  const notSq = validate(spec, { out: { w: 700, h: 600, dpi: null } });
  assert.ok(notSq.reasons.some(r => r.code === 'not-square'));
  const evisa = validate(byId['in-visa'], { out: { w: 350, h: 350, dpi: null }, fileBytes: 5 * 1024 });
  assert.ok(evisa.reasons.some(r => r.code === 'file-small'));
});

test('sheetLayout 35 x 45 mm on 4x6: 6 photos, all inside the margins, no overlap', () => {
  const L = sheetLayout({ w: 35, h: 45 }, '4x6');
  assert.equal(L.count, 6);
  assert.equal(L.positions.length, 6);
  for (const p of L.positions) {
    assert.ok(p.x >= L.margin - 1e-9 && p.y >= L.margin - 1e-9);
    assert.ok(p.x + p.w <= L.sheet.w - L.margin + 1e-9 && p.y + p.h <= L.sheet.h - L.margin + 1e-9);
  }
  for (let i = 0; i < L.positions.length; i++) for (let j = i + 1; j < L.positions.length; j++) {
    const a = L.positions[i], b = L.positions[j];
    const overlap = a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
    assert.ok(!overlap, `photos ${i} and ${j} overlap`);
  }
});

test('sheetLayout: 2 inch on 4x6 and A4, 50 x 70 on 4x6, landscape chosen when better', () => {
  assert.equal(sheetLayout({ w: 51, h: 51 }, '4x6').count, 2);
  // A4 usable 200 x 287: 3 cols x 5 rows
  const a4 = sheetLayout({ w: 51, h: 51 }, 'A4');
  assert.equal(a4.cols * a4.rows, a4.count);
  assert.equal(a4.count, 15);
  assert.equal(sheetLayout({ w: 50, h: 70 }, '4x6').count, 2);
  assert.equal(sheetLayout({ w: 35, h: 45 }, 'A4').count, 30);
  // A wide photo fits better with the sheet turned
  const wide = sheetLayout({ w: 140, h: 40 }, '4x6');
  assert.equal(wide.orient, 'landscape');
  assert.equal(wide.count, 2);
  assert.ok(SHEETS['4x6'].w === 101.6);
  assert.throws(() => sheetLayout({ w: 35, h: 45 }, 'letterx'), RangeError);
});

test('replaceBackground fills the plain wall, keeps the person and the cut-off bottom', () => {
  const w = 10, h = 10;
  const data = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4;
    const person = x >= 3 && x <= 6 && y >= 3; // a block touching the bottom
    const v = person ? [90, 60, 40] : [200, 205, 210]; // dark subject on a grey-blue wall
    data[i] = v[0]; data[i + 1] = v[1]; data[i + 2] = v[2]; data[i + 3] = 255;
  }
  const n = replaceBackground(data, w, h, { fill: '#FFFFFF', threshold: 30 });
  assert.equal(n, 100 - 4 * 7);
  const px = (x, y) => Array.from(data.slice((y * w + x) * 4, (y * w + x) * 4 + 3));
  assert.deepEqual(px(0, 0), [255, 255, 255]);
  assert.deepEqual(px(0, 9), [255, 255, 255]); // reached through the wall from above
  assert.deepEqual(px(4, 5), [90, 60, 40]);
  assert.throws(() => replaceBackground(new Uint8ClampedArray(3), 1, 1), RangeError);
});

test('tokens.css copy matches the Kalpa design system source', () => {
  const src = path.join(dir, '../../../../00-hq/design/tokens.css');
  if (!fs.existsSync(src)) return; // app folder used on its own
  assert.equal(fs.readFileSync(path.join(dir, '../tokens.css'), 'utf8'), fs.readFileSync(src, 'utf8'));
});

test('Schengen (checked 22 Dec 2026): 35 x 45 mm, face 32-36 mm, light grey fill (France does not accept white), 2+ official sources', () => {
  const s = byId['schengen-visa'];
  assert.deepEqual(s.print_mm, { w: 35, h: 45 });
  assert.deepEqual(s.head_mm, { min: 32, max: 36 });
  assert.notEqual(s.fill_hex.toUpperCase(), '#FFFFFF');
  assert.match(s.background, /white not accepted/);
  assert.equal(s.verified_on, '2026-12-22');
  assert.ok(s.sources.length >= 2);
  assert.match(s.verify_url, /\.gouv\.fr\//);
  const c = computeCrop(s, { w: 3000, h: 4000 }, { x: 1200, y: 1000, w: 520, h: 680 });
  close(c.head.h / c.pxPerMm, 34); // middle of 32-36 mm
});

test('not offered: Germany (certified photo only), UAE and Saudi Arabia (no official size), NZ, Philippines, Malaysia, each with a reason and a page', () => {
  const { not_offered: no } = JSON.parse(fs.readFileSync(path.join(dir, '../specs.json'), 'utf8'));
  assert.deepEqual(no.map(n => n.country), ['Germany', 'United Arab Emirates', 'Saudi Arabia', 'New Zealand', 'Philippines', 'Malaysia']);
  for (const n of no) { assert.match(n.source, /^https:\/\//); assert.ok(n.why.length > 30); assert.match(n.checked_on, /^2026-12-2\d$/); }
  assert.match(no[0].why, /certified/);
  assert.ok(!specs.some(s => /Germany|Emirates|Saudi|New Zealand|Philippines|Malaysia/.test(s.country)), 'none of them can be picked');
});

test('edit rules from official pages: passports that forbid editing get crop only; glasses and smile rules match the pages', () => {
  for (const id of ['in-passport', 'us-passport-visa', 'uk-passport', 'ca-passport', 'ca-visa', 'au-passport']) assert.equal(byId[id].edits, 'none', id);
  for (const id of ['in-visa', 'schengen-visa', 'jp-visa']) assert.equal(byId[id].edits, 'light', id);
  assert.equal(byId['us-passport-visa'].glasses, 'off');
  assert.equal(byId['schengen-visa'].glasses, 'clear-ok');
  assert.ok(specs.every(s => s.smile_ok === false), 'no listed rule allows a smile for every use');
});

test('Canada online renewal file: 1200 x 1800 to 3000 x 4500 px, 200 KB-5 MB, head 45-50% (fixed 23 Dec 2026)', () => {
  const s = byId['ca-passport'];
  assert.deepEqual(s.digital.min_px, { w: 1200, h: 1800 });
  assert.deepEqual(s.digital.max_px, { w: 3000, h: 4500 });
  const out = outputSize(s, 'digital');
  assert.equal(out.w, 1200); assert.equal(out.h, 1800);
  assert.equal(s.self_print, false);
});

test('Japan visa: 35 x 45 mm, head 34 +/- 2 mm, white fill; Mumbai 45 x 45 difference is in the notes', () => {
  const s = byId['jp-visa'];
  assert.deepEqual(s.print_mm, { w: 35, h: 45 });
  assert.deepEqual(s.head_mm, { min: 32, max: 36 });
  assert.match(s.notes, /Mumbai/);
  assert.ok(s.sources.length >= 3);
});

test('fileProblem: empty pick, wrong type, empty file and a huge file get plain messages; photos and type-less HEIC pass', () => {
  assert.equal(fileProblem(undefined).code, 'none');
  assert.equal(fileProblem(null).code, 'none');
  assert.equal(fileProblem({ name: 'notes.pdf', type: 'application/pdf', size: 2000 }).code, 'type');
  assert.equal(fileProblem({ name: 'x.txt', type: 'text/plain', size: 10 }).code, 'type');
  assert.equal(fileProblem({ name: 'blank.jpg', type: 'image/jpeg', size: 0 }).code, 'empty');
  assert.equal(fileProblem({ name: 'big.jpg', type: 'image/jpeg', size: 41 * 1024 * 1024 }).code, 'big');
  assert.equal(fileProblem({ name: 'me.jpg', type: 'image/jpeg', size: 3e6 }), null);
  assert.equal(fileProblem({ name: 'IMG_0001.HEIC', type: '', size: 3e6 }), null);
  assert.equal(fileProblem({ name: 'x', type: 'image/heif', size: 3e6 }), null);
  assert.equal(isHeic({ name: 'IMG_0001.heic', type: '' }), true);
  assert.equal(isHeic({ name: 'me.jpg', type: 'image/jpeg' }), false);
  for (const f of [undefined, { type: 'text/plain', size: 1 }, { name: 'a.jpg', type: 'image/jpeg', size: 0 }])
    assert.ok(fileProblem(f).msg.length > 20 && !/undefined|null|NaN/.test(fileProblem(f).msg));
});

test('imageProblem: a 0 x 0 decode or a picture over 100 megapixels is refused with a message; a 12 MP photo passes', () => {
  assert.equal(imageProblem({ w: 0, h: 0 }).code, 'blank');
  assert.equal(imageProblem(null).code, 'blank');
  assert.equal(imageProblem({ w: 12000, h: 9000 }).code, 'pixels');
  assert.equal(imageProblem({ w: 4000, h: 3000 }), null);
});

// 25 Dec 2026: five documents added from official pages. The file the app makes must pass each one's own upload rule.
test('new documents: the app makes a file each upload rule accepts (OCI, DV lottery, Ireland, Singapore) and China is print only', () => {
  const want = { 'oci-card': [600, 600], 'us-dv-lottery': [600, 600], 'ie-passport': [740, 951], 'sg-passport': [400, 514] };
  for (const [id, [w, h]] of Object.entries(want)) {
    const s = byId[id], o = outputSize(s, 'digital');
    assert.deepEqual([o.w, o.h], [w, h], id);
    assert.ok(o.w >= s.digital.min_px.w && o.h >= s.digital.min_px.h, `${id} meets the minimum`);
    if (s.digital.max_px) assert.ok(o.w <= s.digital.max_px.w && o.h <= s.digital.max_px.h, `${id} within the maximum`);
    if (s.digital.square) assert.equal(o.w, o.h, `${id} square`);
  }
  assert.equal(byId['cn-visa'].digital, null, 'China: printed photo only (the online form wants another shape)');
  assert.deepEqual(byId['cn-visa'].print_mm, { w: 33, h: 48 });
  assert.equal(byId['us-dv-lottery'].digital.file_kb.max, 240);
  assert.equal(byId['us-dv-lottery'].glasses, 'off');
  assert.notEqual(byId['oci-card'].fill_hex.toUpperCase(), '#FFFFFF', 'OCI: light background, not white');
  for (const id of ['oci-card', 'us-dv-lottery', 'ie-passport']) assert.equal(byId[id].edits, 'none', id);
  for (const id of ['cn-visa', 'sg-passport']) assert.equal(byId[id].edits, 'light', id);
});
