#!/usr/bin/env node
/* Build src/names-checked.js: names whose spelling, English transliteration, gender and meaning each agree across at least
   two independent publishers (22 Dec 2026). Reproducible: same inputs, same output.
   Inputs (branch data/names-candidates, written by .github/workflows/names-candidates.yml through tools/wikidata_names.py and
   tools/name_evidence.py):
     wikidata-names.json       Wikidata (CC0 1.0): given-name items, Telugu labels and sex of Indian people by given name,
                               Hindi/Sanskrit/Telugu lexemes with English glosses; AI4Bharat Aksharantar pairs (CC0 mined /
                               CC-BY 4.0 manual); Wiktionary via kaikki.org (CC BY-SA, confirmation only, never printed)
     vishnu-sahasranama.jsonl  gnumanth/vishnu-sahasranama (MIT)
   Publishers counted as independent: Wikidata, AI4Bharat, the Sahasranama dataset, Wiktionary. Two facts from Wikidata
   (an item label and a lexeme) count once. A field is checked when 2+ publishers agree on it:
     Devanagari   the same word in 2+ publishers (Wikidata hi label or lexeme, Aksharantar hin, Sahasranama, Wiktionary)
     Telugu       the same Telugu word in 2+ publishers (Wikidata te label or te labels of people with the name, Aksharantar tel,
                  Wiktionary), and it must equal the Devanagari letter for letter (anusvara and final virama aside)
     English      the same spelling in 2+ publishers (Wikidata en label, Aksharantar pair, Sahasranama roman)
     gender       m or f from 2+ publishers (Wikidata given-name class or the sex of 3+ people with 80%+ one way, Sahasranama
                  names are male epithets, Wiktionary "male/female given name"); no publisher may say the other gender
     meaning      the printed line is a Wikidata lexeme gloss (CC0) of exactly this word, or "named after X, <description>"
                  from the given-name item's P138 (CC0), and the Sahasranama meaning or a Wiktionary gloss of the same word
                  shares a content word with it (the name's own spelling does not count); glosses about death, demons, weapons and
                  the like are dropped (names-datasets-2026-12-12.md section 4)
   It must also be a personal name somewhere (a Wikidata given-name item, people bearing it, a Sahasranama name, or a
   Wiktionary given name): a dictionary word alone is not a name.
   Output: src/names-checked.js (app + kit), research/name-checks-<date>.csv (evidence per row, for the native-speaker and
   priest review), coverage table on stdout. Nothing is made up: a field with one source fails the row.
   Usage: node tools/checked_names.js DIR_WITH_INPUTS [YYYY-MM-DD] > research/name-coverage-<date>.txt
   Rebuild today's list from the committed snapshot:
     node tools/checked_names.js research/name-evidence-2026-12-22 2026-12-22 > research/name-coverage-2026-12-22.txt
   Fresh data: run the names-candidates workflow (GitHub Actions), then use the files on branch data/names-candidates. */
'use strict';
const fs = require('fs'), path = require('path');
const J = require('../src/core.js'), D = require('../src/data.js');
const CURATED = require('../src/names.js');

const DIR = process.argv[2] || '.', DAY = process.argv[3] || new Date().toISOString().slice(0, 10);
// Plain files from the data branch, or the gzipped snapshot kept in research/name-evidence-<date>/.
const readIn = (name) => { const f = path.join(DIR, name); if (fs.existsSync(f)) return fs.readFileSync(f, 'utf8');
  if (fs.existsSync(f + '.gz')) return require('zlib').gunzipSync(fs.readFileSync(f + '.gz')).toString('utf8'); return null; };
const doc = JSON.parse(readIn('wikidata-names.json'));
const SAH = (readIn('vishnu-sahasranama.jsonl') || '').split('\n').filter((l) => l.trim()).map((l) => JSON.parse(l));

const DEV = /^[\u0900-\u097F]+$/, TEL = /^[\u0C00-\u0C7F]+$/;
const first = (s) => String(s || '').trim().split(/\s+/)[0];
const cleanDev = (s) => first(s).replace(/ः$/, '').replace(/म्$/, '').replace(/्$/, '');
const roman = (s) => first(s).replace(/[^A-Za-z]/g, '').toLowerCase();
// Telugu <-> Devanagari agreement: parallel Unicode blocks; anusvara and a nasal + virama before a consonant are one sound.
function teKey(te) {
  return [...te].map((ch) => { const c = ch.codePointAt(0); return c >= 0x0c00 && c <= 0x0c63 ? String.fromCodePoint(c - 0x300) : ch; }).join('')
    .replace(/[ङञणनम]्(?=[क-ह])/g, 'ं').replace(/्$/, '');
}
const devKey = (dev) => dev.replace(/[ङञणनम]्(?=[क-ह])/g, 'ं').replace(/्$/, '');

const STOP = new Set('the one who and of with a an he she is in to all his her that which as by for from being also name given male female form sanskrit hindi telugu word epithet who whom him it its are was be or on at this those these has have very great supreme'.split(' '));
const BAD = /\b(death|dead|die|kill|slay|destroy|destruct|demon|asura|poison|invisib|disease|sin|fear|enemy|enemies|war|weapon|anger|angry|grief|sorrow|corpse|cremat|dissolution|consum|terrible|fierce|cruel|curse|blind|evil|thief|ghost|violence|wound)/i;
const stem = (w) => w.replace(/(ies)$/, 'y').replace(/(es|s)$/, '');
const words = (s) => new Set(String(s || '').toLowerCase().match(/[a-z]{3,}/g)?.filter((w) => !STOP.has(w)).map(stem) || []);
// Two texts agree when they share a content word other than the name itself (a gloss naming the word proves nothing).
const shares = (a, b, skip) => { const x = words(a); for (const w of words(b)) if (x.has(w) && !(skip && skip.has(w))) return true; return false; };

/* ---------- index the evidence by word ---------- */
const ev = new Map(); // devKey -> evidence
const E = (k) => { if (!ev.has(k)) ev.set(k, { dev: new Set(), te: new Map(), en: new Map(), g: new Map(), gloss: [], confirm: [], sah: [], isName: new Set(), refs: new Set() }); return ev.get(k); };
const addTo = (m, key, pub) => { if (!m.has(key)) m.set(key, new Set()); m.get(key).add(pub); };
const devOfTe = (te) => teKey(te);

// Wikidata given-name items (native-label rows and label rows)
const gnById = new Map();
for (const r of [...(doc.rows || []), ...(doc.given || [])]) {
  if (!gnById.has(r.qid)) gnById.set(r.qid, { ...r }); else { const o = gnById.get(r.qid); for (const k of ['en', 'te', 'hi']) o[k] = o[k] || r[k]; }
}
const gnEn = doc.people_gn_en || {};
for (const [q, en] of Object.entries(gnEn)) if (!gnById.has(q)) gnById.set(q, { qid: q, type: '', en, te: '', hi: '' });
// people: Telugu spellings and sex by given name
const peopleTe = new Map(), sex = new Map(), namedAfter = new Map();
for (const na of doc.named_after || []) { if (!namedAfter.has(na.gn)) namedAfter.set(na.gn, []); namedAfter.get(na.gn).push(na); }
for (const p of doc.people_te || []) { const t = first(p.te); if (TEL.test(t)) addTo(peopleTe, p.gn, t); }
for (const s of doc.people_sex || []) { const o = sex.get(s.gn) || { m: 0, f: 0 }; o[s.sex] += s.n; sex.set(s.gn, o); }
for (const [q, r] of gnById) {
  const hi = DEV.test(first(r.hi)) ? first(r.hi) : '';
  const tes = new Set([...(TEL.test(first(r.te)) ? [first(r.te)] : []), ...(peopleTe.get(q) || [])]);
  const keys = new Set(); if (hi) keys.add(devKey(hi)); for (const t of tes) keys.add(devOfTe(t));
  for (const k of keys) {
    const e = E(k); e.isName.add('wikidata'); e.refs.add('wikidata:' + q);
    if (hi && devKey(hi) === k) e.dev.add('wikidata:' + hi);
    for (const t of tes) if (devOfTe(t) === k) addTo(e.te, t, 'wikidata');
    if (roman(r.en)) addTo(e.en, roman(r.en), 'wikidata');
    const s = sex.get(q), n = s ? s.m + s.f : 0;
    const g = r.type === 'm' || r.type === 'f' ? r.type : (n >= 3 && s.m / n >= 0.8 ? 'm' : n >= 3 && s.f / n >= 0.8 ? 'f' : '');
    if (g) addTo(e.g, g, 'wikidata');
    for (const na of namedAfter.get(q) || []) if (!BAD.test(na.desc + ' ' + na.label))
      e.gloss.push({ text: `named after ${na.label}${na.desc ? ', ' + na.desc : ''}`, ref: 'wikidata:' + q + '-P138-' + na.target });
    if (s && n >= 3 && r.type && r.type !== 'u' && ((r.type === 'm' && s.f / n >= 0.5) || (r.type === 'f' && s.m / n >= 0.5))) addTo(e.g, 'conflict', 'wikidata');
  }
}
// Wikidata lexemes: gloss of exactly this word
for (const l of doc.lexemes || []) {
  const lem = first(l.lemma);
  const k = l.lang === 'te' ? (TEL.test(lem) ? devOfTe(lem) : '') : (DEV.test(lem) ? devKey(cleanDev(lem)) : '');
  if (!k) continue;
  const e = E(k);
  if (l.lang !== 'te') e.dev.add('wikidata:' + cleanDev(lem)); else addTo(e.te, lem, 'wikidata');
  if (l.gloss) e.gloss.push({ text: l.gloss, ref: 'wikidata:' + l.lid });
}
// Aksharantar pairs
for (const a of doc.aksharantar || []) {
  const nw = first(a.native), en = roman(a.en);
  if (a.lang === 'tel' && TEL.test(nw)) { const e = E(devOfTe(nw)); addTo(e.te, nw, 'aksharantar'); if (en) addTo(e.en, en, 'aksharantar'); }
  if (a.lang === 'hin' && DEV.test(nw)) { const e = E(devKey(nw)); e.dev.add('aksharantar:' + nw); if (en) addTo(e.en, en, 'aksharantar'); }
}
// Vishnu Sahasranama (MIT): a divine name, so male; its meanings confirm a lexeme gloss
for (const s of SAH) {
  const dev = cleanDev(s.sanskrit || '');
  if (!DEV.test(dev) || dev.length > 10) continue;
  const e = E(devKey(dev));
  e.dev.add('sahasranama:' + dev); e.isName.add('sahasranama'); e.refs.add('vishnu-sahasranama:' + s.id);
  addTo(e.g, 'm', 'sahasranama');
  const en = roman(String(s.name || '').replace(/(h|m)$/, '')); if (en) addTo(e.en, en, 'sahasranama');
  e.sah.push(...(s.meanings || []).slice(0, 3));
}
// Wiktionary (confirmation only)
for (const w of doc.wiktionary_confirm_only || []) {
  const word = first(w.word);
  const k = TEL.test(word) ? devOfTe(word) : DEV.test(word) ? devKey(word) : '';
  if (!k) continue;
  const e = E(k);
  if (TEL.test(word)) addTo(e.te, word, 'wiktionary'); else e.dev.add('wiktionary:' + word);
  for (const g of w.glosses || []) {
    if (/\bmale given name\b/i.test(g) && !/\bfemale given name\b/i.test(g)) { addTo(e.g, 'm', 'wiktionary'); e.isName.add('wiktionary'); }
    else if (/\bfemale given name\b/i.test(g)) { addTo(e.g, 'f', 'wiktionary'); e.isName.add('wiktionary'); }
    else e.confirm.push(g);
  }
}

/* ---------- apply the two-publisher rule ---------- */
const pubs = (set) => new Set([...set].map((x) => x.split(':')[0]));
const best = (m) => [...m.entries()].map(([k, s]) => [k, s]).sort((a, b) => b[1].size - a[1].size || a[0].localeCompare(b[0]))[0];
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

const curatedEn = new Set(CURATED.map((r) => r.en.toLowerCase())), curatedDev = new Set(CURATED.map((r) => devKey(r.hi)));
const out = [], why = {}, near = [];
const fail = (k) => { why[k] = (why[k] || 0) + 1; };
for (const [k, e] of ev) {
  if (!e.isName.size) { fail('not a name in any source'); continue; }
  const devs = [...e.dev].map((x) => x.split(':').slice(1).join(':')).filter((d) => devKey(d) === k);
  const dev = devs.sort((a, b) => b.length - a.length)[0];
  if (!dev || pubs(e.dev).size < 2) { fail('Devanagari in < 2 publishers'); continue; }
  const enBest = best(e.en);
  if (!enBest || enBest[1].size < 2 || !/^[a-z]{2,}$/.test(enBest[0])) { fail('English spelling in < 2 publishers'); continue; }
  // The Telugu spelling must end the way the English one does: a final consonant takes a virama (Anand: ఆనంద్, not ఆనంద).
  const endsCons = !/[aeiouy]$/.test(enBest[0]);
  const teBest = [...e.te.entries()].filter(([t]) => devOfTe(t) === k && /్$/.test(t) === endsCons).sort((a, b) => b[1].size - a[1].size)[0];
  if (!teBest || teBest[1].size < 2) { fail('Telugu in < 2 publishers'); continue; }
  if (e.g.has('conflict') || (e.g.has('m') && e.g.has('f'))) { fail('gender sources disagree'); continue; }
  const g = e.g.has('m') ? 'm' : e.g.has('f') ? 'f' : '';
  if (!g || e.g.get(g).size < 2) { fail('gender in < 2 publishers'); continue; }
  const own = new Set([...e.en.keys()].map(stem));
  const nearRow = () => ({ en: cap(enBest[0]), hi: dev, te: teBest[0], g, src: [...e.refs].sort().slice(0, 4).join(' '),
    lexeme: e.gloss.filter((x) => !BAD.test(x.text)).map((x) => x.text).slice(0, 2).join(' / '), wiktionary_sense: e.confirm.length ? 'yes' : 'no',
    ev: { dev: [...pubs(e.dev)].join('+'), te: [...teBest[1]].join('+'), en: [...enBest[1]].join('+'), g: [...e.g.get(g)].join('+') } });
  const gloss = e.gloss.find((x) => !BAD.test(x.text) && (e.sah.some((s) => shares(x.text, s, own)) || e.confirm.some((c) => shares(x.text, c, own))));
  if (!gloss) {
    fail(e.gloss.length ? 'meaning not confirmed by a second publisher' : 'no reusable meaning (no Wikidata lexeme gloss)');
    if (!curatedEn.has(enBest[0]) && !curatedDev.has(k) && !e.sah.some((x) => BAD.test(x))) near.push(nearRow());
    continue;
  }
  if (e.gloss.some((x) => BAD.test(x.text)) || e.sah.some((s) => BAD.test(s))) { fail('meaning not suitable for a baby name'); continue; }
  const en = cap(enBest[0]);
  if (curatedEn.has(en.toLowerCase()) || curatedDev.has(k)) { fail('already in the curated list'); continue; }
  const meaning = gloss.text.replace(/\bhindu\b/g, 'Hindu').replace(/\s+/g, ' ').slice(0, 90).replace(/[.;:, ]{1,9}$/, '');
  out.push({ en, hi: dev, te: teBest[0], g, meaning, src: [...new Set([...e.refs, gloss.ref])].sort().slice(0, 4).join(' '),
    ev: { dev: [...pubs(e.dev)].join('+'), te: [...teBest[1]].join('+'), en: [...enBest[1]].join('+'), g: [...e.g.get(g)].join('+'),
      meaning: gloss.ref.split(':')[0] + '+' + (e.sah.some((s) => shares(gloss.text, s, own)) ? 'sahasranama' : 'wiktionary') } });
}
// One row per English spelling (keep the one with more evidence), stable order.
const byEn = new Map();
for (const r of out.sort((a, b) => a.en.localeCompare(b.en))) if (!byEn.has(r.en)) byEn.set(r.en, r);
const rows = [...byEn.values()];

/* ---------- write the app data, the evidence sheet, the coverage table ---------- */
const esc = (s) => String(s).replace(/\\/g, '\\\\').replace(/'/g, "\\'");
const js = `/* Kalpa Jyotish names checked against open sources (generated by tools/checked_names.js on ${DAY}; do not edit by hand).
   Each row's Devanagari, Telugu, English spelling, gender and meaning agree across at least two independent publishers.
   Meanings are Wikidata lexeme glosses (CC0 1.0). Sources: Wikidata (CC0 1.0); AI4Bharat Aksharantar (CC0 mined data,
   CC-BY 4.0 manual data); Vishnu Sahasranama dataset by Hemanth HM (MIT); Wiktionary used only to confirm, nothing copied.
   Evidence per row: research/name-checks-${DAY}.csv. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.JyotishCheckedNames = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  return [
${rows.map((r) => `    { en: '${esc(r.en)}', hi: '${esc(r.hi)}', te: '${esc(r.te)}', g: '${r.g}', meaning: '${esc(r.meaning)}', src: '${esc(r.src)}' },`).join('\n')}
  ];
});
`;
fs.writeFileSync(path.join(__dirname, '..', 'src', 'names-checked.js'), js);
const q = (v) => '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"';
const head = ['english', 'devanagari', 'telugu', 'gender', 'meaning', 'sources', 'devanagari_from', 'telugu_from', 'english_from', 'gender_from', 'meaning_from',
  'native_speaker_ok_Y_N', 'priest_ok_Y_N', 'reviewer', 'date'];
fs.writeFileSync(path.join(__dirname, '..', 'research', `name-checks-${DAY}.csv`), '\ufeff' + [head.join(',')].concat(rows.map((r) =>
  [r.en, r.hi, r.te, r.g, r.meaning, r.src, r.ev.dev, r.ev.te, r.ev.en, r.ev.g, r.ev.meaning, '', '', '', ''].map(q).join(','))).join('\n') + '\n');

// Names whose spelling, transliteration and gender already agree across two publishers but that have no reusable meaning:
// the best next rows for the native speaker and the priest, who write and sign the meaning (names-datasets section 4).
const nearByEn = new Map();
for (const r of near.sort((a, b) => a.en.localeCompare(b.en))) if (!nearByEn.has(r.en) && !byEn.has(r.en)) nearByEn.set(r.en, r);
const nearRows = [...nearByEn.values()];
const nhead = ['english', 'devanagari', 'telugu', 'gender', 'fits_pada', 'sources', 'devanagari_from', 'telugu_from', 'english_from', 'gender_from',
  'wikidata_gloss_hint_cc0', 'wiktionary_has_sense', 'meaning_by_kalpa', 'native_speaker_ok_Y_N', 'priest_ok_Y_N', 'reviewer', 'date'];
const padaOf = (dev) => { const key = J.syllableKey(dev), hits = []; D.NAKSHATRAS.forEach((nk, i) => nk.ak.forEach((a, p) => { if (J.syllableKey(a) === key) hits.push(nk.en + '-' + (p + 1)); })); return hits.join(' '); };
fs.writeFileSync(path.join(__dirname, '..', 'research', `name-review-next-${DAY}.csv`), '\ufeff' + [nhead.join(',')].concat(nearRows.map((r) =>
  [r.en, r.hi, r.te, r.g, padaOf(r.hi), r.src, r.ev.dev, r.ev.te, r.ev.en, r.ev.g, r.lexeme, r.wiktionary_sense, '', '', '', '', ''].map(q).join(','))).join('\n') + '\n');

const all = CURATED.concat(rows);
const K = require('../src/kit.js');
const before = K.coverage(J, D, CURATED), after = K.coverage(J, D, all);
console.log(`two-source checked names ${DAY}: ${rows.length} new (curated list: ${CURATED.length})`);
console.log('evidence words looked at:', ev.size, ' rejected by first failing rule:', JSON.stringify(why));
console.log('coverage, curated only (ready/thin/none of 108):', JSON.stringify(before), '  with checked names:', JSON.stringify(after));
const ifReviewed = K.coverage(J, D, all.concat(nearRows.map((r) => ({ ...r, meaning: 'pending review' }))));
console.log(`review queue: ${nearRows.length} names agree on spelling, transliteration and gender in 2+ publishers but lack a reusable meaning (research/name-review-next-${DAY}.csv); if reviewers approve all of them:`, JSON.stringify(ifReviewed));
for (const nk of D.NAKSHATRAS) nk.ak.forEach((a, p) => {
  const now = J.suggestNames(CURATED, a, {}).length, both = J.suggestNames(all, a, {}).length;
  console.log(`${(nk.en || '').padEnd(17)} ${p + 1} ${nk.ro[p].padEnd(16)} curated ${String(now).padStart(2)}  + checked ${String(both - now).padStart(3)}  = ${String(both).padStart(3)}${both >= K.MIN_NAMES ? '  ready' : ''}`);
});

// The curated list against the same evidence (report only; the curated names stay as the app's existing list).
let cTe = 0, cEn = 0, cDev = 0, cMean = 0, cAll = 0;
for (const r of CURATED) {
  const e = ev.get(devKey(r.hi)); if (!e) continue;
  const te = J.teluguName(r), tePub = e.te.get(te), enPub = e.en.get(r.en.toLowerCase());
  const okDev = pubs(e.dev).size >= 1, okTe = !!tePub && tePub.size >= 1, okEn = !!enPub && enPub.size >= 1;
  const okMean = e.gloss.some((x) => shares(x.text, r.meaning)) || e.sah.some((x) => shares(x, r.meaning)) || e.confirm.some((x) => shares(x, r.meaning));
  cDev += okDev; cTe += okTe; cEn += okEn; cMean += okMean; cAll += okDev && okTe && okEn && okMean;
}
console.log(`curated list (${CURATED.length}) seen in at least one open source: Devanagari ${cDev}, Telugu spelling ${cTe}, English spelling ${cEn}, meaning sense ${cMean}, all four ${cAll}`);
