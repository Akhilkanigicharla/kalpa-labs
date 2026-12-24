// Table in -> Chart Story data model out. Reads the three shapes people paste:
//   wide        Country, 2000, 2001, ...   (one row per name)
//   wide by time Year, India, China, ...   (one row per period)
//   long        Entity, Code, Year, Value  (one row per name x period: Our World in Data, World Bank, databases)
// Model: { names: string[], periods: string[], values: (number|null)[name][period], notes: string[] }
import { parseNumber } from './fmt.js';

export const LIMITS = Object.freeze({ names: 60, periods: 200, bytes: 2 * 1024 * 1024, rows: 20000, cols: 260, label: 60 });

// Names and periods are shown as text only (never HTML). Control and bidi-override characters are removed so a name can't
// reorder what is drawn after it; long names are cut.
export function cleanLabel(v, max = LIMITS.label) {
  return String(v ?? '').normalize('NFC').replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069\ufeff]/g, ' ')
    .replace(/\s+/g, ' ').trim().slice(0, max);
}

const PERIOD = [/^\d{4}$/, /^\d{4}-\d{2}(-\d{2})?$/, /^\d{4} ?[qQ][1-4]$/, /^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}/];
export const looksLikePeriod = (s) => PERIOD.some((r) => r.test(String(s).trim()));
const PERIOD_HEAD = /^(year|years|date|period|time|day|month|quarter|వర్షం|సంవత్సరం|वर्ष|साल)$/i;
const NAME_HEAD = /^(entity|country|name|country name|region|state|team|company|item|label|series|देश|దేశం)$/i;
const SKIP_HEAD = /^(code|iso|iso3|iso code|country code|countryiso3code|unit|indicator|indicator name|indicator code)$/i;

export function emptyModel() { return { names: [], periods: [], values: [], notes: [] }; }

// rows: string[][] (first row = header). Returns a model; problems that stop reading go in notes.
export function fromRows(rowsIn) {
  const rows = rowsIn.filter((r) => Array.isArray(r) && r.some((c) => String(c ?? '').trim() !== '')).slice(0, LIMITS.rows + 1)
    .map((r) => r.slice(0, LIMITS.cols).map((c) => String(c ?? '')));
  const m = emptyModel();
  if (rows.length < 2) { m.notes.push('Add a header row and at least one row of numbers.'); return m; }
  const head = rows[0].map((h) => cleanLabel(h));
  const body = rows.slice(1);
  const pc = head.findIndex((h) => PERIOD_HEAD.test(h));
  if (pc >= 0 && head.length >= 3 && body.length > head.length - 1 && longShape(head, body, pc)) return fromLong(head, body, pc);
  const firstColPeriods = body.length > 0 && body.every((r) => looksLikePeriod(r[0]));
  if (pc === 0 || firstColPeriods) return fromWideByTime(head, body);
  return fromWide(head, body);
}

function longShape(head, body, pc) {
  const nameCols = head.map((h, i) => i).filter((i) => i !== pc && (NAME_HEAD.test(head[i]) || !SKIP_HEAD.test(head[i])));
  const seen = new Set(body.slice(0, 200).map((r) => r[pc]));
  return nameCols.length >= 2 && seen.size < Math.min(body.length, 200);   // periods repeat in long data
}

function valueColumn(head, body, skip) {
  let best = -1, score = -1;
  head.forEach((h, i) => {
    if (skip.has(i) || SKIP_HEAD.test(h)) return;
    const n = body.slice(0, 300).filter((r) => parseNumber(r[i]) !== null).length;
    if (n > score) { score = n; best = i; }
  });
  return best;
}

function fromLong(head, body, pc) {
  const m = emptyModel();
  let nc = head.findIndex((h, i) => i !== pc && NAME_HEAD.test(h));
  if (nc < 0) nc = head.findIndex((h, i) => i !== pc && !SKIP_HEAD.test(h));
  const vc = valueColumn(head, body, new Set([pc, nc]));
  if (nc < 0 || vc < 0) { m.notes.push('Could not find the name and value columns.'); return m; }
  const ni = new Map(), pi = new Map(), cells = [];
  let dupes = 0;
  for (const r of body) {
    const n = cleanLabel(r[nc]), p = cleanLabel(r[pc], 24);
    if (!n || !p) continue;
    if (!ni.has(n)) { if (ni.size >= LIMITS.names) { m.notes.push(`Only the first ${LIMITS.names} names were kept.`); continue; } ni.set(n, ni.size); }
    if (!pi.has(p)) { if (pi.size >= LIMITS.periods) continue; pi.set(p, pi.size); }
    cells.push([ni.get(n), pi.get(p), parseNumber(r[vc])]);
  }
  m.names = [...ni.keys()]; m.periods = [...pi.keys()];
  m.values = m.names.map(() => m.periods.map(() => null));
  for (const [a, b, v] of cells) {
    if (v === null) continue;
    if (m.values[a][b] !== null) { dupes++; m.values[a][b] += v; } else m.values[a][b] = v;
  }
  if (dupes) m.notes.push(`${dupes} repeated name and period pairs were added together.`);
  m.valueLabel = head[vc] || '';
  return sortPeriods(m);
}

function fromWide(head, body) {
  const m = emptyModel();
  m.periods = head.slice(1).map((h) => cleanLabel(h, 24)).slice(0, LIMITS.periods);
  if (head.length - 1 > LIMITS.periods) m.notes.push(`Only the first ${LIMITS.periods} periods were kept.`);
  for (const r of body) {
    if (m.names.length >= LIMITS.names) { m.notes.push(`Only the first ${LIMITS.names} names were kept.`); break; }
    m.names.push(cleanLabel(r[0]) || `Row ${m.names.length + 1}`);
    m.values.push(m.periods.map((_, j) => parseNumber(r[j + 1])));
  }
  return sortPeriods(m);
}

function fromWideByTime(head, body) {
  const m = emptyModel();
  m.names = head.slice(1).map((h, i) => cleanLabel(h) || `Series ${i + 1}`).slice(0, LIMITS.names);
  if (head.length - 1 > LIMITS.names) m.notes.push(`Only the first ${LIMITS.names} names were kept.`);
  const rows = body.slice(0, LIMITS.periods);
  if (body.length > LIMITS.periods) m.notes.push(`Only the first ${LIMITS.periods} periods were kept.`);
  m.periods = rows.map((r) => cleanLabel(r[0], 24));
  m.values = m.names.map((_, i) => rows.map((r) => parseNumber(r[i + 1])));
  return sortPeriods(m);
}

// Years and ISO dates sort as text; other labels keep the order they came in.
function sortPeriods(m) {
  if (!m.periods.every(looksLikePeriod)) return m;
  const order = m.periods.map((p, i) => [p, i]).sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0)).map((x) => x[1]);
  if (order.every((v, i) => v === i)) return m;
  m.periods = order.map((i) => m.periods[i]);
  m.values = m.values.map((row) => order.map((i) => row[i]));
  return m;
}

// Text (paste, CSV, TSV) -> model. Papa is passed in so this file stays testable without a browser.
export function parseText(text, Papa) {
  const t = String(text ?? '');
  if (t.length > LIMITS.bytes) { const m = emptyModel(); m.notes.push('That is more than 2 MB of text. Paste fewer rows.'); return m; }
  const r = Papa.parse(t.replace(/^\ufeff/, ''), { skipEmptyLines: 'greedy', delimitersToGuess: [',', '\t', ';', '|'] });
  return fromRows(r.data);
}

// Model -> CSV text (wide). Cells that a spreadsheet would run as a formula get a leading apostrophe.
export function toCsv(m) {
  const esc = (v) => {
    let s = String(v ?? '');
    if (/^[=+\-@\t\r]/.test(s) && !/^-?\d/.test(s)) s = "'" + s;
    return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const lines = [['Name', ...m.periods].map(esc).join(',')];
  m.names.forEach((n, i) => lines.push([n, ...m.values[i].map((v) => (v === null ? '' : String(v)))].map(esc).join(',')));
  return lines.join('\n');
}

export const cloneModel = (m) => ({ names: [...m.names], periods: [...m.periods], values: m.values.map((r) => [...r]),
  notes: [...(m.notes || [])], valueLabel: m.valueLabel || '' });
