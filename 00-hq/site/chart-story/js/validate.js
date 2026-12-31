// Data checks with plain-language messages and one-tap fixes. Every fix returns a NEW model (undo keeps the old one).
import { cloneModel, LIMITS } from './data.js';

// Issue: { id, level: 'error'|'warn', text, fixes: [{ id, label }] }
export function check(m, chartType = 'race') {
  const out = [];
  if (!m.names.length || !m.periods.length) {
    out.push({ id: 'empty', level: 'error', text: 'There is no data yet. Paste a table, open a file or pick live data.', fixes: [] });
    return out;
  }
  if (m.periods.length < 2 && chartType !== 'cards') {
    out.push({ id: 'one-period', level: 'error', text: 'A moving chart needs at least two periods (for example 2020 and 2021).', fixes: [] });
  }
  let missing = 0, gaps = 0, neg = 0, allEmpty = [];
  m.values.forEach((row, i) => {
    const filled = row.map((v) => v !== null);
    if (!filled.some(Boolean)) { allEmpty.push(m.names[i]); return; }
    const first = filled.indexOf(true), last = filled.lastIndexOf(true);
    row.forEach((v, j) => {
      if (v === null) { missing++; if (j > first && j < last) gaps++; }
      else if (v < 0) neg++;
    });
  });
  if (allEmpty.length) {
    out.push({ id: 'empty-rows', level: 'warn', text: `${allEmpty.length} ${allEmpty.length === 1 ? 'name has' : 'names have'} no numbers at all (${allEmpty.slice(0, 3).join(', ')}${allEmpty.length > 3 ? '…' : ''}).`,
      fixes: [{ id: 'drop-empty', label: 'Remove them' }] });
  }
  if (missing) {
    out.push({ id: 'missing', level: 'warn', text: `${missing} empty ${missing === 1 ? 'cell' : 'cells'}${gaps ? ` (${gaps} between two numbers)` : ''}. Empty cells are drawn as 0 in a race and as a gap in a line.`,
      fixes: [{ id: 'fill-between', label: 'Fill between numbers' }, { id: 'carry', label: 'Repeat the last number' }, { id: 'zero', label: 'Use 0' }] });
  }
  if (neg && (chartType === 'race' || chartType === 'columns')) {
    out.push({ id: 'negative', level: 'warn', text: `${neg} negative ${neg === 1 ? 'number' : 'numbers'}. Bars start at 0, so negatives are drawn as 0.`,
      fixes: [{ id: 'abs', label: 'Use the size (drop the minus)' }, { id: 'neg-zero', label: 'Use 0' }] });
  }
  const dup = duplicates(m.names);
  if (dup.length) {
    out.push({ id: 'duplicates', level: 'warn', text: `Repeated ${dup.length === 1 ? 'name' : 'names'}: ${dup.slice(0, 3).join(', ')}. Viewers can't tell them apart.`,
      fixes: [{ id: 'merge-sum', label: 'Add them together' }, { id: 'keep-first', label: 'Keep the first' }, { id: 'number-them', label: 'Number them (2), (3)' }] });
  }
  if (m.names.length > LIMITS.names || m.periods.length > LIMITS.periods) {
    out.push({ id: 'caps', level: 'error', text: `Chart Story takes up to ${LIMITS.names} names and ${LIMITS.periods} periods.`, fixes: [{ id: 'trim', label: 'Keep the first ones' }] });
  }
  return out;
}

function duplicates(names) {
  const seen = new Map();
  names.forEach((n) => seen.set(n.toLowerCase(), (seen.get(n.toLowerCase()) || 0) + 1));
  return names.filter((n, i) => seen.get(n.toLowerCase()) > 1 && names.findIndex((x) => x.toLowerCase() === n.toLowerCase()) === i);
}

export function applyFix(model, fixId) {
  const m = cloneModel(model);
  switch (fixId) {
    case 'drop-empty': return dropRows(m, (row) => !row.some((v) => v !== null));
    case 'fill-between': m.values = m.values.map(fillBetween); return m;
    case 'carry': m.values = m.values.map(carry); return m;
    case 'zero': m.values = m.values.map((r) => r.map((v) => (v === null ? 0 : v))); return m;
    case 'abs': m.values = m.values.map((r) => r.map((v) => (v === null ? v : Math.abs(v)))); return m;
    case 'neg-zero': m.values = m.values.map((r) => r.map((v) => (v !== null && v < 0 ? 0 : v))); return m;
    case 'merge-sum': return mergeDuplicates(m, true);
    case 'keep-first': return mergeDuplicates(m, false);
    case 'number-them': return numberDuplicates(m);
    case 'trim': m.names = m.names.slice(0, LIMITS.names); m.values = m.values.slice(0, LIMITS.names).map((r) => r.slice(0, LIMITS.periods));
      m.periods = m.periods.slice(0, LIMITS.periods); return m;
    default: return m;
  }
}

function dropRows(m, pred) {
  const keep = m.values.map((r) => !pred(r));
  m.names = m.names.filter((_, i) => keep[i]); m.values = m.values.filter((_, i) => keep[i]);
  return m;
}

// Straight-line fill between two known numbers; ends stay empty.
export function fillBetween(row) {
  const out = [...row];
  let last = -1;
  for (let j = 0; j < out.length; j++) {
    if (out[j] === null) continue;
    if (last >= 0 && j - last > 1) for (let k = last + 1; k < j; k++) out[k] = out[last] + ((out[j] - out[last]) * (k - last)) / (j - last);
    last = j;
  }
  return out;
}

export function carry(row) {
  const out = [...row];
  for (let j = 1; j < out.length; j++) if (out[j] === null && out[j - 1] !== null) out[j] = out[j - 1];
  return out;
}

function mergeDuplicates(m, sum) {
  const at = new Map(), names = [], values = [];
  m.names.forEach((n, i) => {
    const k = n.toLowerCase();
    if (!at.has(k)) { at.set(k, names.length); names.push(n); values.push([...m.values[i]]); return; }
    if (!sum) return;
    const row = values[at.get(k)];
    m.values[i].forEach((v, j) => { if (v !== null) row[j] = (row[j] ?? 0) + v; });
  });
  m.names = names; m.values = values;
  return m;
}

function numberDuplicates(m) {
  const count = new Map();
  m.names = m.names.map((n) => {
    const k = n.toLowerCase(), c = (count.get(k) || 0) + 1;
    count.set(k, c);
    return c === 1 ? n : `${n} (${c})`;
  });
  return m;
}
