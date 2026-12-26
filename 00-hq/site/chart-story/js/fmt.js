// Number formats for Chart Story (ported from the skill's chartstory/fmt.py, 22 Dec 2026).
// Indian: 12,34,567 · 1.2 L · 3.4 Cr. Western: 1,234,567 · 1.2M · 3.4B. Plain: 1234567.
export const STYLES = ['indian', 'western', 'plain', 'short', 'short-indian'];

export function groupIndian(digits) {
  const s = String(digits);
  if (s.length <= 3) return s;
  let head = s.slice(0, -3);
  const parts = [s.slice(-3)];
  while (head.length > 2) { parts.unshift(head.slice(-2)); head = head.slice(0, -2); }
  if (head) parts.unshift(head);
  return parts.join(',');
}

export function groupWestern(digits) {
  const s = String(digits), parts = [];
  for (let i = s.length; i > 0; i -= 3) parts.unshift(s.slice(Math.max(0, i - 3), i));
  return parts.join(',');
}

// 1234567.8 -> "12,34,568" (indian) | "1,234,568" (western) | "1234568" (plain); decimals 0-4.
export function number(v, decimals = 0, grouping = 'indian') {
  if (!Number.isFinite(v)) return '–';
  const d = Math.max(0, Math.min(4, decimals | 0));
  const neg = v < 0;
  const fixed = Math.abs(v).toFixed(d);
  const [whole, frac] = fixed.split('.');
  const g = grouping === 'indian' ? groupIndian(whole) : grouping === 'western' ? groupWestern(whole) : whole;
  const out = g + (frac ? '.' + frac : '');
  return (neg && Number(fixed) !== 0 ? '-' : '') + out;
}

const SHORT = {
  western: [[1e12, 'T'], [1e9, 'B'], [1e6, 'M'], [1e3, 'K']],
  indian: [[1e7, ' Cr'], [1e5, ' L'], [1e3, 'K']],
};

// Compact form: 1.2B / 3.4 Cr. Three significant figures at most.
export function short(v, system = 'western', decimals = 1) {
  if (!Number.isFinite(v)) return '–';
  const a = Math.abs(v);
  for (const [size, mark] of SHORT[system] || SHORT.western) {
    if (a >= size) {
      const x = v / size;
      const d = Math.abs(x) >= 100 ? 0 : decimals;
      return x.toFixed(d) + mark;
    }
  }
  return Number.isInteger(v) || a >= 100 ? v.toFixed(0) : v.toFixed(decimals);
}

// unit: {style, prefix, suffix, decimals, scale}
export function fmt(v, unit = {}) {
  if (v === null || v === undefined || !Number.isFinite(v)) return '–';
  const scale = Number(unit.scale) || 1;
  const x = v / scale;
  const style = STYLES.includes(unit.style) ? unit.style : 'indian';
  const dec = unit.decimals | 0;
  let body;
  if (style === 'short') body = short(x, 'western', dec || 1);
  else if (style === 'short-indian') body = short(x, 'indian', dec || 1);
  else body = number(x, dec, style);
  return `${unit.prefix || ''}${body}${unit.suffix || ''}`;
}

// A round tick step (1, 2, 2.5, 5 x 10^k) giving about `target` ticks over `span`.
export function niceStep(span, target = 4) {
  if (!(span > 0)) return 1;
  const raw = span / target;
  const mag = 10 ** Math.floor(Math.log10(raw));
  for (const m of [1, 2, 2.5, 5, 10]) if (raw <= m * mag) return m * mag;
  return 10 * mag;
}

export function ticks(max, target = 4) {
  const step = niceStep(max, target), out = [];
  for (let t = 0; t <= max + step * 1e-9 && out.length < 20; t += step) out.push(+t.toPrecision(12));
  return out;
}

// Commas and dots as people type them: 1,234.5 and 1,23,456 (groups), 1.234,5 and 2,5 (a comma for the decimals, as in much of
// Europe). Anything that fits neither, such as 1,2,3, gives '' so the cell is shown as "not a number" instead of a wrong one.
function plainDigits(s) {
  if (/^\d{1,3}(,\d{2,3})*,\d{3}(\.\d*)?$/.test(s) && !/^0,/.test(s)) return s.replace(/,/g, '');
  if (/^\d{1,3}(\.\d{3})+,\d+$/.test(s) || /^\d{1,3}(\.\d{3}){2,}$/.test(s)) return s.replace(/\./g, '').replace(',', '.');
  if (/^\d+,\d+$/.test(s)) return s.replace(',', '.');
  return /^(\d+(\.\d*)?|\.\d+)$/.test(s) ? s : '';
}

// Read a number a person typed or pasted: "1,23,456", "Rs. 500", "12%", "$3.4M", "3.4 Cr", "(1,200)", "−5", "2,5", "1.2e6".
// Returns null for empty / non-numbers. Never evaluates anything.
const MULT = { k: 1e3, m: 1e6, mn: 1e6, b: 1e9, bn: 1e9, t: 1e12, l: 1e5, lakh: 1e5, lakhs: 1e5, cr: 1e7, crore: 1e7, crores: 1e7 };
export function parseNumber(raw) {
  if (typeof raw === 'number') return Number.isFinite(raw) ? raw : null;
  if (raw === null || raw === undefined) return null;
  let s = String(raw).slice(0, 64).trim().toLowerCase().replace(/[\u2212\u2013]/g, '-');
  if (!s || s === '-' || s === 'na' || s === 'n/a' || s === '..' || s === 'null') return null;
  let neg = false;
  if (/^\(.*\)$/.test(s)) { neg = true; s = s.slice(1, -1); }
  if (/^[+-]/.test(s)) { neg = neg !== (s[0] === '-'); s = s.slice(1); }
  // the money word in front: a dot after letters ("Rs.") belongs to the word, not to the number
  s = s.replace(/^\s*(?:[a-z]{1,3}\.\s*(?=\d)|[^\d.\s]{0,3}\s*(?=[\d.]))/, '').replace(/[\s_']/g, '').replace(/%$/, '');
  const m = /^([\d.,]+)(e[+-]?\d+)?([a-z]{0,6})$/.exec(s), digits = m ? plainDigits(m[1]) : '';
  if (!digits) return null;
  let v = Number(digits + (m[2] || ''));
  if (m[3]) { if (!(m[3] in MULT)) return null; v *= MULT[m[3]]; }
  if (!Number.isFinite(v)) return null;
  return neg ? -v : v;
}
