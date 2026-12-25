// Read the first sheet of an .xlsx file into rows of text. Unzip with fflate (MIT); the sheet XML is read here with plain
// string scanning (no regex backtracking, no entity expansion beyond the five XML ones and &#n;), so a hostile file can't
// hang the page or pull anything from outside (XXE does not apply: nothing is fetched). Not SheetJS: the npm build has
// unfixed advisories (research 23 Dec 2026).
export const XLSX_LIMITS = { fileBytes: 2 * 1024 * 1024, unzipped: 24 * 1024 * 1024, rows: 20001, cols: 260 };

const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
export function unescapeXml(s) {
  let out = '', i = 0;
  while (i < s.length) {
    const a = s.indexOf('&', i);
    if (a < 0) { out += s.slice(i); break; }
    out += s.slice(i, a);
    const b = s.indexOf(';', a);
    if (b < 0 || b - a > 10) { out += '&'; i = a + 1; continue; }
    const name = s.slice(a + 1, b);
    if (name in ENT) out += ENT[name];
    else if (name[0] === '#') {
      const code = name[1] === 'x' ? parseInt(name.slice(2), 16) : parseInt(name.slice(1), 10);
      out += Number.isInteger(code) && code > 0 && code < 0x110000 ? String.fromCodePoint(code) : '';
    } else out += s.slice(a, b + 1);
    i = b + 1;
  }
  return out;
}

// All <tag ...>inner</tag> blocks (and self-closed <tag .../>) under s, as [attrs, inner].
export function blocks(s, tag) {
  const out = [], open = '<' + tag, close = '</' + tag + '>';
  let i = 0;
  while ((i = s.indexOf(open, i)) >= 0) {
    const next = s[i + open.length];
    if (next !== ' ' && next !== '>' && next !== '/') { i += open.length; continue; }
    const end = s.indexOf('>', i);
    if (end < 0) break;
    const attrs = s.slice(i + open.length, end);
    if (attrs.endsWith('/')) { out.push([attrs, '']); i = end + 1; continue; }
    const c = s.indexOf(close, end);
    if (c < 0) break;
    out.push([attrs, s.slice(end + 1, c)]);
    i = c + close.length;
  }
  return out;
}

export function attr(attrs, name) {
  const k = ' ' + name + '="', a = (' ' + attrs).indexOf(k);
  if (a < 0) return null;
  const start = a + k.length - 1, b = attrs.indexOf('"', start);
  return b < 0 ? null : attrs.slice(start, b);
}

const textOf = (inner) => blocks(inner, 't').map(([, t]) => unescapeXml(t)).join('');

// "BC12" -> column index 54 (0-based).
export function colIndex(ref) {
  let n = 0;
  for (const ch of String(ref)) { const c = ch.charCodeAt(0); if (c < 65 || c > 90) break; n = n * 26 + (c - 64); }
  return n - 1;
}

// Which cell styles (cellXfs index) show a date: Excel's own date formats, or a custom one with y, m or d in it.
export function dateStyles(stylesXml) {
  const custom = new Map(blocks(stylesXml, 'numFmt').map(([a]) => [attr(a, 'numFmtId'), unescapeXml(attr(a, 'formatCode') || '')]));
  const isDate = (id) => { const n = Number(id); return (n >= 14 && n <= 17) || n === 22 || /[ymd]/i.test((custom.get(id) || '').replace(/"[^"]*"|\[[^\]]*\]|\\./g, '')); };
  const xfs = blocks(stylesXml, 'cellXfs')[0];
  return new Set(blocks(xfs ? xfs[1] : '', 'xf').flatMap(([a], i) => (isDate(attr(a, 'numFmtId') || '0') ? [String(i)] : [])));
}

// Excel keeps a date as days since 30 Dec 1899 (or 1 Jan 1904 in old Mac files): 45292 -> "2024-01-01".
export function excelDate(days, from1904) {
  const d = new Date(Math.round((Number(days) - 25569 + (from1904 ? 1462 : 0)) * 86400000));
  return isNaN(d) ? String(days) : d.toISOString().slice(0, 10);
}

export function sheetRows(sheetXml, shared, dates = { styles: new Set(), from1904: false }) {
  const rows = [];
  for (const [, rowInner] of blocks(sheetXml, 'row')) {
    if (rows.length >= XLSX_LIMITS.rows) break;
    const row = [];
    for (const [a, inner] of blocks(rowInner, 'c')) {
      const ci = colIndex(attr(a, 'r') || '');
      if (ci < 0 || ci >= XLSX_LIMITS.cols) continue;
      const t = attr(a, 't'), v = blocks(inner, 'v')[0];
      let val = '';
      if (t === 's') val = shared[Number(v && v[1])] ?? '';
      else if (t === 'inlineStr') val = textOf(inner);
      else if (t === 'b') val = v && v[1] === '1' ? 'TRUE' : 'FALSE';
      else val = v ? unescapeXml(v[1]) : '';
      if (!t && val && dates.styles.has(attr(a, 's'))) val = excelDate(val, dates.from1904);
      while (row.length < ci) row.push('');
      row[ci] = val;
    }
    rows.push(row);
  }
  return rows;
}

// bytes: Uint8Array of the .xlsx. fflate: { unzipSync, strFromU8 }. -> string[][] of the first sheet.
export function readXlsx(bytes, fflate) {
  if (bytes.length > XLSX_LIMITS.fileBytes) throw new Error('That file is over 2 MB. Save a smaller sheet and try again.');
  let total = 0;
  const want = (f) => /^xl\/(workbook\.xml|styles\.xml|sharedStrings\.xml|_rels\/workbook\.xml\.rels|worksheets\/sheet\d{1,3}\.xml)$/.test(f.name)
    && (total += f.originalSize) <= XLSX_LIMITS.unzipped;
  let files;
  try { files = fflate.unzipSync(bytes, { filter: want }); } catch { throw new Error('That file is not a readable .xlsx. In Excel or Sheets, use "Save as CSV" and open the CSV.'); }
  if (total > XLSX_LIMITS.unzipped) throw new Error('That spreadsheet is too large inside. Save just the table as CSV and try again.');
  const str = (n) => (files[n] ? fflate.strFromU8(files[n]) : '');
  const shared = blocks(str('xl/sharedStrings.xml'), 'si').map(([, inner]) => textOf(inner));
  const wb = str('xl/workbook.xml'), rels = str('xl/_rels/workbook.xml.rels');
  const first = blocks(wb, 'sheet')[0];
  let path = 'xl/worksheets/sheet1.xml';
  if (first) {
    const rid = attr(first[0], 'r:id');
    const rel = blocks(rels, 'Relationship').find(([a]) => attr(a, 'Id') === rid);
    const target = rel && attr(rel[0], 'Target');
    if (target && /^\/?(xl\/)?worksheets\/sheet\d{1,3}\.xml$/.test(target)) path = 'xl/' + target.replace(/^\/?(xl\/)?/, '');
  }
  if (!files[path]) throw new Error('No sheet was found in that file.');
  return sheetRows(str(path), shared, { styles: dateStyles(str('xl/styles.xml')), from1904: /date1904="(1|true)"/.test(wb) });
}
