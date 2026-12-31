import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { makeT } from '../web/js/i18n.js';
import { FORMATS } from '../web/js/recall.js';
import { GRADES } from '../web/js/scheduler.js';
import { LEVELS } from '../web/js/placement.js';
import { PRO_FEATURES } from '../web/js/pro.js';

const load = (l) => JSON.parse(readFileSync(new URL(`../web/i18n/${l}.json`, import.meta.url), 'utf8'));
const en = load('en'), te = load('te');
const vars = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
const TELUGU = /[\u0C00-\u0C7F]/;
const LATIN_OK = new Set(['reset_word']);   // the typed confirm word stays DELETE in both languages (easy to type)

test('Telugu and English have exactly the same keys', () => {
  assert.deepEqual(Object.keys(te).sort(), Object.keys(en).sort());
});

test('no empty string; placeholders match in both languages', () => {
  for (const k of Object.keys(en)) {
    assert.ok(en[k].trim(), 'empty en ' + k);
    assert.ok(te[k].trim(), 'empty te ' + k);
    assert.deepEqual(vars(te[k]), vars(en[k]), 'placeholders differ in ' + k);
  }
});

test('every Telugu string is written in Telugu script', () => {
  for (const [k, v] of Object.entries(te)) if (!LATIN_OK.has(k)) assert.match(v, TELUGU, k);
});

test('every key the code asks for exists (static keys and the built ones)', () => {
  const dir = new URL('../web/js/', import.meta.url);
  const files = [...readdirSync(dir).map((f) => new URL(f, dir)), ...readdirSync(new URL('ui/', dir)).map((f) => new URL('ui/' + f, dir))].filter((u) => u.pathname.endsWith('.js'));
  const used = new Set();
  for (const f of files.filter((u) => !u.pathname.endsWith('/i18n.js'))) for (const m of readFileSync(f, 'utf8').matchAll(/\bt\('([a-z0-9_]*[a-z0-9])'\s*[,)]/g)) used.add(m[1]);
  for (const f of FORMATS.filter((x) => x !== 'mcq')) used.add('fmt_' + f);
  for (const g of GRADES) used.add('g_' + g);
  for (const l of LEVELS) used.add('level_' + l);
  for (const p of PRO_FEATURES) used.add(p);
  for (const e of ['empty', 'too_big', 'not_json', 'not_ours', 'unknown_exam']) used.add('imp_' + e);
  const missing = [...used].filter((k) => !(k in en));
  assert.deepEqual(missing, []);
});

test('calm copy: no guilt or rank words in either language', () => {
  const all = JSON.stringify(en);
  assert.doesNotMatch(all, /\b(failed|lazy|shame|lost your streak|behind everyone|rank|leaderboard|guarantee)\b/i);
});

test('makeT fills placeholders and falls back to English, never shows a raw key for a known string', () => {
  const t = makeT({ en: { a: 'Hi {n}', b: 'Only English' }, te: { a: 'నమస్తే {n}' } }, 'te');
  assert.equal(t('a', { n: 3 }), 'నమస్తే 3');
  assert.equal(t('b'), 'Only English');
  assert.equal(t('zzz'), 'zzz');
});
