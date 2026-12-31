// Photo rules added 25 Dec 2026 (each read on official pages; see sources in specs.json).
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { outputSize } from '../core.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
const { specs } = JSON.parse(fs.readFileSync(path.join(dir, '../specs.json'), 'utf8'));
const byId = Object.fromEntries(specs.map(s => [s.id, s]));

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
