// Food search across English, Telugu script, Hindi script and roman spellings ("idly", "chapathi").
// Offline and instant: a small scored match, no library. Spelling variants are folded first.
import { FOODS } from './foods.js';

/** Fold common Indian-English spelling variants so "chapathi", "chappati" and "chapati" meet. */
export function fold(s) {
  return String(s || '').toLowerCase().normalize('NFC')
    .replace(/[^\p{L}\p{N}\s]/gu, ' ')
    .replace(/([a-z])\1+/g, '$1')      // doubled letters: idly/iddli, chappati
    .replace(/th/g, 't').replace(/dh/g, 'd').replace(/bh/g, 'b').replace(/kh/g, 'k').replace(/gh/g, 'g').replace(/ph/g, 'f')
    .replace(/ee/g, 'i').replace(/oo/g, 'u').replace(/aa/g, 'a')
    .replace(/y\b/g, 'i').replace(/w/g, 'v').replace(/z/g, 'j')
    .replace(/\s+/g, ' ').trim();
}

// A bare word means the everyday dish ("dal" = plain dal, not dal makhani). Folded keys.
const CANON = new Map(Object.entries({
  dal: 'pappu', pappu: 'pappu', curd: 'curd', dahi: 'curd', perugu: 'curd', paneer: 'paneer', chicken: 'chicken-curry',
  roti: 'roti', rice: 'rice', egg: 'egg-boiled', eggs: 'egg-boiled', fish: 'fish-curry', mutton: 'mutton-curry', dosa: 'dosa',
  chai: 'tea', tea: 'tea', coffee: 'coffee', milk: 'milk', biryani: 'chicken-biryani', paratha: 'paratha', curry: 'mixed-veg',
  sabji: 'mixed-veg', kura: 'mixed-veg', kuzhambu: 'mixed-veg', sadam: 'rice', soru: 'rice', thayir: 'curd', kozhi: 'chicken-curry', meen: 'fish-curry', muttai: 'egg-boiled', paruppu: 'pappu', dosai: 'dosa', vadai: 'vada', poriyal: 'mixed-veg', kootu: 'mixed-veg', chutney: 'coconut-chutney', pickle: 'pickle', halwa: 'gajar-halwa', laddu: 'laddu',
}).map(([k, v]) => [fold(k), v]));

// Aliases are stored space-separated, so phrases ("kodi kura") are rebuilt as 1- to 3-word windows.
function windows(words) {
  const out = [];
  for (let n = 1; n <= 3; n++) for (let i = 0; i + n <= words.length; i++) out.push(words.slice(i, i + n).join(' '));
  return out;
}

const INDEX = FOODS.map((f) => ({
  food: f,
  keys: [...new Set([f.names.en, ...windows(f.aliases), f.id.replace(/-/g, ' ')].map(fold))],
  script: [f.names.te, f.names.hi, f.names.ta].map((s) => s.normalize('NFC')),
}));

function scoreKey(q, key) {
  if (key === q) return 100;
  if (key.startsWith(q)) return 80 - Math.min(20, key.length - q.length);
  const words = key.split(' ');
  if (words.includes(q)) return 75;
  if (words.some((w) => w.startsWith(q))) return 60;
  if (q.length >= 3 && key.includes(q)) return 40;
  return 0;
}

/** Best matches for a typed query, most likely first. `prefs.veg` hides egg/non-veg foods. */
export function search(query, { limit = 12, veg = false, vrat = false } = {}) {
  const raw = String(query || '').trim().slice(0, 60);
  if (!raw) return [];
  const q = fold(raw);
  const qs = raw.normalize('NFC');
  const out = [];
  for (const row of INDEX) {
    const f = row.food;
    if (veg && !f.tags.includes('v')) continue;
    if (vrat && !f.tags.includes('vrat')) continue;
    let s = 0;
    for (const k of row.keys) s = Math.max(s, scoreKey(q, k));
    for (const k of row.script) {
      if (k === qs) s = Math.max(s, 100);
      else if (k.startsWith(qs)) s = Math.max(s, 85);
      else if (qs.length >= 2 && k.includes(qs)) s = Math.max(s, 50);
    }
    if (CANON.get(q) === f.id) s = 101; // a bare everyday word ("dosai") lists the everyday dish first
    if (s > 0) out.push({ food: f, score: s });
  }
  out.sort((a, b) => b.score - a.score || a.food.names.en.length - b.food.names.en.length);
  return out.slice(0, limit).map((r) => r.food);
}

/** Best single food for a phrase from voice or chat ("katori sambar", "chicken biryani"); null if unsure. */
export function bestFood(phrase, { strict = false } = {}) {
  const words = fold(phrase).split(' ').filter(Boolean);
  if (!words.length) return null;
  if (strict) {
    // AI names: only a whole-name match counts, so "Amma pulusu" doesn't become kadhi.
    const q = words.join(' ');
    if (CANON.has(q)) return FOODS.find((f) => f.id === CANON.get(q));
    const exact = INDEX.filter((row) => row.keys.includes(q));
    return exact.length ? exact.sort((a, b) => a.food.names.en.length - b.food.names.en.length)[0].food : null;
  }
  // Try the longest run of words first, so "masala dosa" wins over "dosa".
  for (let len = Math.min(4, words.length); len >= 1; len--) {
    if (len === 1 && words.length >= 1) {
      // a lone canonical word ("dal") only after longer phrases failed
      for (const w of words) if (CANON.has(w)) return FOODS.find((f) => f.id === CANON.get(w));
    }
    for (let i = 0; i + len <= words.length; i++) {
      const q = words.slice(i, i + len).join(' ');
      if (q.length < 2) continue;
      const exact = INDEX.filter((row) => row.keys.includes(q));
      if (exact.length) return exact.sort((a, b) => a.food.names.en.length - b.food.names.en.length)[0].food;
      if (len > 1) continue;
      const hits = INDEX.filter((row) => row.keys.some((k) => k.split(' ').includes(q)));
      if (hits.length) return hits.sort((a, b) => a.food.names.en.length - b.food.names.en.length)[0].food;
    }
  }
  const s = String(phrase).normalize('NFC');
  const script = INDEX.filter((row) => row.script.some((k) => s.includes(k)));
  if (script.length) return script.sort((a, b) => Math.max(...b.script.map((k) => (s.includes(k) ? k.length : 0))) - Math.max(...a.script.map((k) => (s.includes(k) ? k.length : 0))))[0].food;
  return null;
}
