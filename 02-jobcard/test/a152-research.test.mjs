// A152 check: 10 scored ideas, totals add up, evidence (a source URL or UNVERIFIED) for every idea.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const md = readFileSync(new URL('../research/a152-fresh-2026-12-08.md', import.meta.url), 'utf8');
const section = (h) => md.split(/^## /m).find((s) => s.startsWith(h)) || '';

test('score table has 10 ideas whose totals add up', () => {
  const rows = section('2.').split('\n').filter((l) => /^\| \d+ \|/.test(l));
  assert.equal(rows.length, 10);
  for (const r of rows) {
    const c = r.split('|').map((s) => s.trim());
    const parts = c.slice(3, 8).map(Number);
    parts.forEach((n) => assert.ok(n >= 1 && n <= 5, r));
    assert.equal(Number(c[8].replace(/\*/g, '')), parts.reduce((a, b) => a + b), r);
  }
});

test('every idea has evidence with a source or is marked UNVERIFIED', () => {
  const rows = section('3.').split('\n').filter((l) => /^\| \d+ \|/.test(l));
  for (let i = 1; i <= 10; i++) {
    const mine = rows.filter((r) => r.startsWith(`| ${i} |`));
    assert.ok(mine.some((r) => /https:\/\//.test(r)), `idea ${i} has no source URL`);
    mine.forEach((r) => assert.ok(/https:\/\/|UNVERIFIED/.test(r), r));
  }
});

test('Akhil picks (no choice made for him)', () => {
  assert.match(md, /Akhil picks/);
  assert.match(md, /C122/);
});
