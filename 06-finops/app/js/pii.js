// PII risk scan, run in the browser on the buyer's own files. Port of 06-finops/src/pii/recognizers.py (same patterns and
// checksums: Verhoeff for Aadhaar, Luhn for cards, the GSTN mod-36 check for GSTIN; tests/js/pii.test.mjs checks the two
// agree on the shared fixtures), plus three worldwide checks: IBAN (ISO 13616 mod-97), US SSN (SSA rules) and
// international phone numbers in +country form. Only counts, column names and row numbers are kept, never a value.
const VD = [[0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],[3,4,0,1,2,8,9,5,6,7],[4,0,1,2,3,9,5,6,7,8],
  [5,9,8,7,6,0,4,3,2,1],[6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],[8,7,6,5,9,3,2,1,0,4],[9,8,7,6,5,4,3,2,1,0]];
const VP = [[0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],[8,9,1,6,0,4,3,5,2,7],[9,4,5,3,1,2,6,8,7,0],
  [4,2,8,6,5,7,3,9,0,1],[2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8]];
const digits = (s) => s.replace(/\D/g, "");

export function verhoeffOk(d) {
  let c = 0;
  [...d].reverse().forEach((ch, i) => { c = VD[c][VP[i % 8][+ch]]; });
  return c === 0;
}

export function luhnOk(d) {
  let t = 0;
  [...d].reverse().forEach((ch, i) => { let x = +ch; if (i % 2) { x *= 2; if (x > 9) x -= 9; } t += x; });
  return t % 10 === 0;
}

const B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
export function gstinOk(g) {
  g = g.toUpperCase();
  const st = +g.slice(0, 2);
  if (g.length !== 15 || !(st >= 1 && st <= 99)) return false;
  let t = 0;
  for (let i = 0; i < 14; i++) { const p = B36.indexOf(g[i]) * (i % 2 ? 2 : 1); t += Math.floor(p / 36) + (p % 36); }
  return g[14] === B36[(36 - (t % 36)) % 36];
}

export function ibanOk(v) {
  const s = v.replace(/\s/g, "").toUpperCase();
  if (!/^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$/.test(s)) return false;
  const r = s.slice(4) + s.slice(0, 4);
  let m = 0;
  for (const ch of r) { const n = B36.indexOf(ch); m = (n > 9 ? m * 100 + n : m * 10 + n) % 97; }
  return m === 1;
}

const ssnOk = (v) => { const d = digits(v), a = +d.slice(0, 3); return a !== 0 && a !== 666 && a < 900 && d.slice(3, 5) !== "00" && d.slice(5) !== "0000"; };
const cardOk = (v) => { const d = digits(v); return d.length >= 13 && d.length <= 19 && new Set(d).size > 1 && "23456".includes(d[0]) && luhnOk(d); };
const aadhaarOk = (v) => { const d = digits(v); return d.length === 12 && !"01".includes(d[0]) && verhoeffOk(d); };

const UPI = ("okaxis okhdfcbank okicici oksbi ybl ibl axl paytm pthdfc ptaxis ptsbi ptyes upi apl yapl rapl abfspay axisbank axisb "
  + "hdfcbank icici sbi kotak kbl yesbank yesbankltd idfcbank idfcfirst federal fbl indus barodampay boi pnb unionbankofindia uboi "
  + "cnrb airtel jio freecharge mobikwik ikwik amazonpay waaxis wahdfcbank waicici wasbi slice jupiteraxis fam timecosmos naviaxis superyes").split(" ");
const yes = () => true;

// Order matters: an earlier recognizer wins an overlap (the PAN inside a GSTIN is not counted twice).
export const RECOGNIZERS = [
  ["EMAIL", /(?<![\w.+-])[A-Za-z0-9][A-Za-z0-9._%+-]{0,63}@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24}(?![\w-])/g, yes],
  ["GSTIN", /(?<![A-Za-z0-9])\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z](?![A-Za-z0-9])/g, gstinOk],
  ["IBAN", /(?<![A-Za-z0-9])[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?(?![A-Za-z0-9])/g, ibanOk],
  ["CARD", /(?<![\w-])\d{4}([ -]?)\d{4}\1\d{4}\1\d{1,7}(?![\w-])/g, cardOk],
  ["AADHAAR", /(?<![\w])(?<![0-9a-fA-F]-)[2-9]\d{3}([ -]?)\d{4}\1\d{4}(?![\w]|-\w)/g, aadhaarOk],
  ["IN_MOBILE", /(?<![\w+])(?:\+91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?![\w]|-\w)/g, yes],
  ["PHONE_INTL", /(?<![\w+])\+(?!91)[1-9]\d{0,2}[ -]?(?:\(?\d{1,4}\)?[ -]?){2,4}\d{2,4}(?![\w])/g, (v) => { const n = digits(v).length; return n >= 8 && n <= 15; }],
  ["US_SSN", /(?<![\w-])\d{3}-\d{2}-\d{4}(?![\w-])/g, ssnOk],
  ["PAN", /(?<![A-Za-z0-9])[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z](?![A-Za-z0-9])/g, yes],
  ["IFSC", /(?<![A-Za-z0-9])[A-Z]{4}0[A-Z0-9]{6}(?![A-Za-z0-9])/g, yes],
  ["UPI_ID", new RegExp(`(?<![\\w.+-])[A-Za-z0-9][A-Za-z0-9._-]{1,255}@(${UPI.join("|")})(?![\\w.@-])`, "gi"), yes],
];
export const ENTITIES = RECOGNIZERS.map((r) => r[0]);
export const MAX_CELL = 20000;

export function find(text) {
  const taken = [], out = [];
  for (const [entity, re, ok] of RECOGNIZERS) {
    re.lastIndex = 0;
    for (const m of text.matchAll(re)) {
      const s = m.index, e = s + m[0].length;
      if (taken.some(([a, b]) => s < b && a < e) || !ok(m[0])) continue;
      taken.push([s, e]);
      out.push({ entity, start: s, end: e });
    }
  }
  return out.sort((a, b) => a.start - b.start);
}

// rows: parsed source rows. Returns {cells, hits: {ENTITY: {count, columns: {col: n}, rows: [first 5 row numbers]}}}.
export function scanRows(rows, { maxCells = 5_000_000 } = {}) {
  const hits = {};
  let cells = 0;
  const visit = (col, v, row) => {
    if (cells >= maxCells || v === null || v === undefined) return;
    if (typeof v === "object") { for (const [k, x] of Object.entries(v)) visit(`${col}.${k}`.slice(0, 80), x, row); return; }
    const s = String(v);
    if (s.length < 5) return;
    cells++;
    for (const f of find(s.slice(0, MAX_CELL))) {
      const h = (hits[f.entity] ||= { count: 0, columns: {}, rows: [] });
      h.count++;
      const c = col.replace(/\.\d+(?=\.|$)/g, "[]");
      h.columns[c] = (h.columns[c] || 0) + 1;
      if (h.rows.length < 5 && !h.rows.includes(row)) h.rows.push(row);
    }
  };
  rows.forEach((r, i) => { if (r && typeof r === "object") for (const [k, v] of Object.entries(r)) visit(k, v, i + 1); });
  return { cells, hits };
}
