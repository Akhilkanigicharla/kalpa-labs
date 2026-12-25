// One photo, every country (25 Dec 2026): checkAll() sorts each rule into ready / fix / retake from the same checks.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { checkAll, checkOne, countLevels } from '../countries.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
const { specs } = JSON.parse(fs.readFileSync(path.join(dir, '../specs.json'), 'utf8'));
const byId = Object.fromEntries(specs.map(s => [s.id, s]));
// A large, sharp photo with one well-lit face in the middle: every rule can be cut from it.
const image = { w: 3000, h: 4000 };
const box = { x: 1100, y: 1300, w: 800, h: 1040 };
const good = { faces: 1, blend: { blink: 0.05, smile: 0.1, jawOpen: 0.02 }, light: { left: 150, right: 145 }, clip: { low: 0, high: 0.01 }, bg: { std: 4, mean: 235 }, sharp: 80 };

test('every rule is placed in exactly one group, and the counts add up', () => {
  const r = checkAll(specs, { image, box, metrics: good });
  assert.equal(r.length, specs.length);
  const n = countLevels(r);
  assert.equal(n.ready + n.fix + n.retake, specs.length);
  const order = r.map(x => ({ ready: 0, fix: 1, retake: 2 })[x.level]);
  assert.deepEqual(order, [...order].sort((a, b) => a - b), 'ready first, then fix, then retake');
});

test('a smile means a new photo for a rule that wants a neutral face, never "the app can fix it"', () => {
  const smiling = { ...good, blend: { ...good.blend, smile: 0.9 } };
  const r = checkOne(byId['in-passport'], { image, box, metrics: smiling });
  assert.equal(r.level, 'retake');
  assert.ok(r.retake.some(x => x.code === 'smile'));
});

test('a busy background is fixable only where the rule does not forbid edits', () => {
  const busy = { ...good, bg: { std: 60, mean: 200 } };
  const light = checkOne(byId['in-visa'], { image, box, metrics: busy });
  const none = checkOne(byId['in-passport'], { image, box, metrics: busy });
  if (light.retake.length === 0) assert.equal(light.level, 'fix');
  assert.ok(light.fixHere.some(x => x.code === 'bg-busy') || light.level === 'ready');
  assert.ok(none.retake.some(x => x.code === 'bg-busy'), 'India passport forbids edits, so a busy background needs a retake');
});

test('a tiny photo needs a retake for every rule', () => {
  const r = checkAll(specs, { image: { w: 120, h: 160 }, box: { x: 40, y: 40, w: 40, h: 52 }, metrics: good });
  assert.ok(r.every(x => x.level === 'retake'), r.filter(x => x.level !== 'retake').map(x => x.spec.id).join());
});
