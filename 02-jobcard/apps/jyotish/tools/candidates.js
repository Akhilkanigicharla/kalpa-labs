#!/usr/bin/env node
/* Build name CANDIDATES for the naming kit from open-licence lists (12 Dec 2026, Akhil: "Do debug and search again").
   Inputs (from the names-candidates workflow, branch data/names-candidates):
     wikidata-names.json      Wikidata given names with a te/hi/sa native label (CC0 1.0)
     vishnu-sahasranama.jsonl gnumanth/vishnu-sahasranama on Hugging Face (MIT per its card)
   Output: research/name-review-sheet.csv (one row per candidate: source, licence, the pada it fits, blank review columns)
   and a coverage table on stdout (save it as research/name-coverage-<date>.txt).
   Candidates are NOT used by the app or the kit: each needs a Telugu speaker and a priest/Sanskrit reader, and Kalpa writes
   its own meaning checked against two references (research/names-datasets-2026-12-12.md section 4).
   Usage: node tools/candidates.js DIR_WITH_INPUTS > coverage.txt */
'use strict';
const fs = require('fs'), path = require('path');
const J = require('../src/core.js'), D = require('../src/data.js'), N = require('../src/names.js');
const NAMES = N.NAMES || N;

const teToDev = (s) => [...s].map((ch) => { const c = ch.codePointAt(0); return c >= 0x0c00 && c <= 0x0c63 ? String.fromCodePoint(c - 0x300) : ch; }).join('');
const isDev = (s) => /^[ऀ-ॿ\s]+$/.test(s) && /[क-हअ-औ]/.test(s);
// Sanskrit nominative -> the form used as a given name: drop final visarga, drop final म् (neuter -am), drop a final halant.
function baseDev(s) {
  let w = s.trim().split(/\s+/)[0];
  w = w.replace(/ः$/, '').replace(/म्$/, '').replace(/्$/, '');
  return w;
}
function baseRoman(r, dev) {
  let w = String(r || '').trim().split(/\s+/)[0];
  if (/ः$/.test(dev)) w = w.replace(/h$/i, '');
  if (/म्$/.test(dev)) w = w.replace(/m$/i, '');
  return w;
}

function syllableOf(dev) {
  const key = J.syllableKey(dev);
  const hits = [];
  D.NAKSHATRAS.forEach((nk, i) => nk.ak.forEach((a, p) => { if (J.syllableKey(a) === key) hits.push({ nak: i, pada: p + 1, akshara: a }); }));
  return { key, hits };
}

function load(dir) {
  const out = [];
  const wf = path.join(dir, 'wikidata-names.json');
  if (fs.existsSync(wf)) {
    const w = JSON.parse(fs.readFileSync(wf, 'utf8'));
    for (const r of w.rows) {
      const dev = isDev(r.hi) ? r.hi.trim() : r.te ? teToDev(r.te.trim()) : '';
      if (!isDev(dev) || !r.en || /\s/.test(r.en.trim())) continue;
      out.push({ en: r.en.trim(), hi: dev, te: r.te ? r.te.trim() : J.devToTelugu(dev, !/[aeiouy]$/i.test(r.en)), g: r.type,
        source: 'wikidata:' + r.qid, licence: 'CC0-1.0', meaning: '' });
    }
  }
  const vf = path.join(dir, 'vishnu-sahasranama.jsonl');
  if (fs.existsSync(vf)) {
    for (const line of fs.readFileSync(vf, 'utf8').split('\n')) {
      if (!line.trim()) continue;
      const r = JSON.parse(line);
      const dev = baseDev(r.sanskrit || '');
      if (!isDev(dev) || dev.length > 10) continue; // long epithets are not baby names
      out.push({ en: baseRoman(r.name, r.sanskrit || ''), hi: dev, te: J.devToTelugu(dev), g: 'm',
        source: 'vishnu-sahasranama:' + r.id, licence: 'MIT (gnumanth/vishnu-sahasranama)',
        meaning: '', meaning_hint: (r.meanings && r.meanings[0] || '').slice(0, 160) });
    }
  }
  return out;
}

function main(dir) {
  const have = new Set(NAMES.map((r) => r.en.toLowerCase()));
  const seen = new Set();
  const rows = [];
  for (const r of load(dir)) {
    const k = r.en.toLowerCase();
    if (have.has(k) || seen.has(k)) continue;
    seen.add(k);
    const s = syllableOf(r.hi);
    rows.push({ ...r, key: s.key, fits: s.hits.map((h) => `${D.NAKSHATRAS[h.nak].en || h.nak}-${h.pada}`), status: 'candidate: needs Telugu speaker + priest check, and Kalpa meaning' });
  }
  // Review sheet for the Telugu speaker and the priest: one row per candidate, blank columns for their answers.
  const q = (v) => '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"';
  const head = ['english', 'devanagari', 'telugu_auto', 'fits_pada', 'gender', 'source', 'licence', 'meaning_hint_not_for_print',
    'ok_as_baby_name_Y_N', 'telugu_spelling_fix', 'meaning_by_kalpa', 'reviewer', 'date'];
  const csv = [head.join(',')].concat(rows.map((r) => [r.en, r.hi, r.te, r.fits.join(' '), r.g, r.source, r.licence, r.meaning_hint || '', '', '', '', '', ''].map(q).join(',')));
  fs.writeFileSync(path.join(__dirname, '..', 'research', 'name-review-sheet.csv'), '\ufeff' + csv.join('\n') + '\n');
  // coverage: current names vs current + candidates
  let before = { ready: 0, thin: 0, none: 0 }, after = { ready: 0, thin: 0, none: 0 };
  const table = [];
  for (const nk of D.NAKSHATRAS) nk.ak.forEach((a, p) => {
    const key = J.syllableKey(a), now = J.suggestNames(N, a, {}).length, add = rows.filter((r) => r.key === key).length;
    const b = now >= 10 ? 'ready' : now ? 'thin' : 'none', c = now + add >= 10 ? 'ready' : now + add ? 'thin' : 'none';
    before[b]++; after[c]++;
    table.push(`${(nk.en || '').padEnd(17)} ${p + 1} ${nk.ro[p].padEnd(16)} now ${String(now).padStart(2)}  +${String(add).padStart(3)}  = ${String(now + add).padStart(3)}`);
  });
  console.log(`candidates: ${rows.length} (wikidata ${rows.filter((r) => r.source.startsWith('wikidata')).length}, sahasranama ${rows.filter((r) => r.source.startsWith('vishnu')).length})`);
  console.log('before (ready/thin/none):', JSON.stringify(before), ' with candidates:', JSON.stringify(after));
  console.log(table.join('\n'));
}
main(process.argv[2] || '.');
