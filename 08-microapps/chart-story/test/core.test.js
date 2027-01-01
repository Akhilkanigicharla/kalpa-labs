// Chart Story web app: the maths and data rules, run in node (no browser). cd 08-microapps/chart-story && npm test
import test from 'node:test';
import assert from 'node:assert/strict';
import Papa from '../web/vendor/papaparse.min.js';
import { fmt, number, short, groupIndian, parseNumber, niceStep, ticks } from '../web/js/fmt.js';
import { parseText, fromRows, toCsv, cleanLabel, LIMITS } from '../web/js/data.js';
import { check, applyFix, fillBetween, carry } from '../web/js/validate.js';
import { withData, editData, periodTitle, EXAMPLE, defaultProject } from '../web/js/project.js';
import { valuesAt, ranks, raceFrame, lineFrame, columnsFrame, posAt, summary, K } from '../web/js/interp.js';

test('Indian and Western number formats', () => {
  assert.equal(groupIndian('1234567'), '12,34,567');
  assert.equal(number(1234567.8, 0, 'indian'), '12,34,568');
  assert.equal(number(1234567.8, 0, 'western'), '1,234,568');
  assert.equal(number(1234567.8, 1, 'plain'), '1234567.8');
  assert.equal(number(-1000, 0, 'indian'), '-1,000');
  assert.equal(number(-0.001, 0, 'western'), '0', 'no "-0"');
  assert.equal(number(100000, 0, 'indian'), '1,00,000');
  assert.equal(number(999, 0, 'indian'), '999');
  assert.equal(short(34000000, 'indian'), '3.4 Cr');
  assert.equal(short(120000, 'indian'), '1.2 L');
  assert.equal(short(1.2e9, 'western'), '1.2B');
  assert.equal(short(345e9, 'western'), '345B', 'three figures, no decimal');
  assert.equal(short(42, 'western'), '42');
  assert.equal(fmt(29298, { style: 'western', prefix: '$', suffix: ' bn' }), '$29,298 bn');
  assert.equal(fmt(1438069596, { style: 'short-indian' }), '144 Cr');
  assert.equal(fmt(14380695, { style: 'short-indian' }), '1.4 Cr');
  assert.equal(fmt(null, {}), '–');
  assert.equal(fmt(NaN, {}), '–');
});

test('reading numbers people paste', () => {
  const cases = [['1,23,456', 123456], ['12%', 12], ['$3.4M', 3.4e6], ['3.4 Cr', 3.4e7], ['2 lakh', 2e5], ['(1,200)', -1200], ['\u22125', -5],
    ['1.2e6', 1.2e6], ['₹ 99', 99], ['', null], ['n/a', null], ['..', null], ['abc', null], ['=1+1', null], ['5 apples', null], ['.5', 0.5]];
  for (const [s, v] of cases) assert.equal(parseNumber(s), v, s);
  assert.ok(Number.isFinite(parseNumber('9'.repeat(400))), 'read only 64 characters, never Infinity');
});

test('money words and commas are read the way people mean them', () => {
  const cases = [['Rs. 500', 500], ['Rs.1,200', 1200], ['rs 75', 75], ['INR 500', 500], ['US$ 3.4M', 3.4e6], ['$.5', 0.5], ['-₹1,200', -1200], ['(Rs. 40)', -40],
    ['2,5', 2.5], ['12,75 %', 12.75], ['€ 1.234,5', 1234.5], ['1.234.567', 1234567], ['1 234,5', 1234.5],
    ['1,234', 1234], ['1,234,567.89', 1234567.89], ['12,34,567', 1234567], ['1,00,00,000', 1e7], ['0,125', 0.125], ['1.5', 1.5], ['1.234', 1.234],
    ['1,2,3', null], ['1,234,56', null], ['1.2.3', null], ['12.34,56.7', null], ['Team 5', null], ['week5', null]];
  for (const [s, v] of cases) assert.equal(parseNumber(s), v, s);
});

test('nice axis steps', () => {
  assert.equal(niceStep(100, 4), 25);
  assert.equal(niceStep(1000, 4), 250);
  assert.equal(niceStep(7, 4), 2);
  assert.deepEqual(ticks(100, 4), [0, 25, 50, 75, 100]);
});

test('three table shapes read the same', () => {
  const wide = parseText('Country,2000,2001\nIndia,10,20\nChina,30,"1,000"', Papa);
  assert.deepEqual(wide.names, ['India', 'China']); assert.deepEqual(wide.periods, ['2000', '2001']);
  assert.deepEqual(wide.values, [[10, 20], [30, 1000]]);
  const byTime = parseText('Year\tIndia\tChina\n2001\t20\t1000\n2000\t10\t30', Papa);
  assert.deepEqual(byTime.periods, ['2000', '2001'], 'sorted by year');
  assert.deepEqual(byTime.values, [[10, 20], [30, 1000]]);
  const long = parseText('Entity,Code,Year,Life expectancy\nIndia,IND,2000,62\nIndia,IND,2001,63\nChina,CHN,2000,71\nChina,CHN,2001,', Papa);
  assert.deepEqual(long.names, ['India', 'China']); assert.deepEqual(long.values, [[62, 63], [71, null]]);
  assert.equal(long.valueLabel, 'Life expectancy');
  const wb = parseText('Country,Year,"Population, total"\nIndia,2023,1438069596\nChina,2023,\nIndia,2022,1425423212', Papa);
  assert.deepEqual(wb.periods, ['2022', '2023']); assert.deepEqual(wb.values[0], [1425423212, 1438069596]);
});

test('hostile and messy input stays text and stays capped', () => {
  assert.equal(cleanLabel('<img src=x onerror=alert(1)>'), '<img src=x onerror=alert(1)>', 'kept as text; never parsed as HTML');
  assert.equal(cleanLabel('a\u202Eb\u0000c'), 'a b c', 'bidi override and control chars removed');
  assert.equal(cleanLabel('x'.repeat(500)).length, LIMITS.label);
  const rows = [['Name', ...Array.from({ length: 300 }, (_, i) => String(1800 + i))], ...Array.from({ length: 80 }, (_, i) => [`N${i}`, '1'])];
  const m = fromRows(rows);
  assert.equal(m.names.length, LIMITS.names); assert.equal(m.periods.length, LIMITS.periods);
  assert.ok(m.notes.length >= 2);
  assert.ok(parseText('x'.repeat(LIMITS.bytes + 1), Papa).notes[0].includes('2 MB'));
  assert.ok(fromRows([['only header']]).notes.length);
  const csv = toCsv({ names: ['=HYPERLINK("x")', 'Ok, "quoted"'], periods: ['2000'], values: [[1], [-2]] });
  assert.match(csv, /^Name,2000\n"'=HYPERLINK\(""x""\)",1\n"Ok, ""quoted""",-2$/);
});

test('checks find gaps, negatives, duplicates and empty rows, and each fix works', () => {
  const m = { names: ['A', 'a', 'B', 'C'], periods: ['1', '2', '3', '4'], values: [[1, null, 3, null], [5, 5, 5, 5], [-2, 4, 6, 8], [null, null, null, null]] };
  const ids = check(m, 'race').map((i) => i.id);
  assert.deepEqual(ids.sort(), ['duplicates', 'empty-rows', 'missing', 'negative']);
  assert.deepEqual(fillBetween([1, null, 3, null]), [1, 2, 3, null]);
  assert.deepEqual(carry([1, null, 3, null]), [1, 1, 3, 3]);
  assert.equal(applyFix(m, 'drop-empty').names.length, 3);
  assert.deepEqual(applyFix(m, 'merge-sum').values[0], [6, 5, 8, 5]);
  assert.deepEqual(applyFix(m, 'number-them').names, ['A', 'a (2)', 'B', 'C']);
  assert.deepEqual(applyFix(m, 'abs').values[2], [2, 4, 6, 8]);
  assert.deepEqual(applyFix(m, 'zero').values[3], [0, 0, 0, 0]);
  assert.deepEqual(m.values[0], [1, null, 3, null], 'fixes never change the original (undo)');
  assert.ok(!check(m, 'line').some((i) => i.id === 'negative'), 'negatives are fine in a line chart');
  assert.equal(check({ names: [], periods: [], values: [] })[0].id, 'empty');
  assert.equal(check({ names: ['A'], periods: ['1'], values: [[1]] }, 'race')[0].id, 'one-period');
});

test('race maths: linear values, smooth rank swaps, deterministic ties', () => {
  const v = [[10, 30], [20, 10], [5, 5]];
  assert.deepEqual(valuesAt(v, 0.5), [20, 15, 5]);
  assert.deepEqual(ranks([1, 1, 2]), [1, 2, 0]);
  let prev = null;
  for (let s = 0; s <= 100; s++) {
    const f = raceFrame(v, s / 100, 2);
    const a = f.bars.find((b) => b.i === 0);
    if (prev !== null) assert.ok(Math.abs(a.rank - prev) <= 1 / (100 / K) + 1e-9, 'rank moves a little each step, never jumps');
    prev = a.rank;
    assert.ok(f.max > 0);
  }
  assert.equal(raceFrame(v, 0, 2).bars[0].i, 1);
  assert.equal(raceFrame(v, 1, 2).bars[0].i, 0);
  assert.deepEqual(raceFrame(v, 0.37, 2), raceFrame(v, 0.37, 2), 'same time, same frame');
  assert.equal(raceFrame([[null, 5]], 0, 3).bars[0].value, 0, 'empty cell drawn as 0');
});

test('line, columns and timing maths', () => {
  const l = lineFrame([[0, 10, 20], [5, null, 15]], 1.5);
  assert.deepEqual(l.series[0], [[0, 0], [1, 10], [1.5, 15]]);
  assert.deepEqual(l.series[1], [[0, 5]], 'a gap stays a gap');
  assert.equal(l.ymax, 15);
  const c = columnsFrame([[1, 10], [1, 20]], 1, 1);
  assert.deepEqual(c.cols.map((x) => Math.round(x.value)), [10, 20]); assert.equal(c.max, 20);
  assert.ok(columnsFrame([[1, 10], [1, 20]], 1, 0).cols.every((x) => x.value === 0));
  assert.equal(posAt(0, 10, 5), 0);
  assert.equal(posAt(8.5, 10, 5), 4, 'reaches the end before the hold');
  assert.equal(posAt(10, 10, 5), 4, 'final frame held');
  const s = summary([[1, 2], [10, 30]], ['A', 'B']);
  assert.equal(s.name, 'B'); assert.equal(s.change, 2);
});

test("new numbers never go out under the example's words; what the customer typed stays", () => {
  const gdp = parseText('Country,2000,2024\nIndia,468,3900\nJapan,4968,4000', Papa), team = parseText('Team,2021,2023\nAsha,120,260\nRavi,200,230', Papa);
  const start = { ...defaultProject(gdp), title: EXAMPLE.title };
  EXAMPLE.captions.forEach((c, i) => { start.scenes[i].caption = c; });
  const own = withData(start, team);
  assert.equal(own.title, '2021 - 2023');
  assert.deepEqual(own.scenes.map((s) => s.caption), ['', '', '']);
  assert.equal(start.scenes[0].caption, EXAMPLE.captions[0], 'undo still has the old words');
  assert.equal(withData(own, gdp).title, '2000 - 2024', 'the years follow the numbers until a title is typed');
  assert.equal(withData(start, team, { title: 'Population' }).title, 'Population');
  assert.equal(withData({ ...own, title: 'Population' }, gdp, { ours: ['Population'] }).title, '2000 - 2024');
  const typed = { ...own, title: 'Team points', scenes: own.scenes.map((s) => ({ ...s, caption: 'Asha leads' })) };
  assert.equal(withData(typed, gdp).title, 'Team points');
  assert.equal(withData(typed, gdp).scenes[1].caption, 'Asha leads');
  const grown = editData(own, { ...own.data, periods: [...own.data.periods, '2024'] });
  assert.equal(grown.title, '2021 - 2024', 'a period added in the grid moves the years too');
  assert.equal(withData(grown, gdp).title, '2000 - 2024', 'and the next file still replaces them');
  assert.equal(editData(typed, gdp).title, 'Team points');
  assert.equal(withData({ ...own, scenes: [{ ...own.scenes[1], period: 1 }] }, gdp).scenes[0].period, undefined, 'a year chosen in the old numbers');
  assert.equal(periodTitle({ periods: ['2024'] }), '2024'); assert.equal(periodTitle({ periods: [] }), '');
});
