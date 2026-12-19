// Spoken or typed meal -> diary items, offline and rule-based (₹0 per log).
// Handles English, Tenglish, Hinglish, Telugu script and Hindi script the way people say meals:
//   "rendu idli, oka katori sambar"  "2 roti aur ek katori dal"  "రెండు ఇడ్లీ ఒక కప్పు టీ"
// It never invents a food: anything it can't match comes back in `unknown` for the user (or the AI helper) to fix.
// Reuses the number-word approach of the JobCard voice-note reader (02-jobcard/lib/parse.mjs).
import { bestFood, fold } from './search.js';

const DIGITS = { '౦': 0, '౧': 1, '౨': 2, '౩': 3, '౪': 4, '౫': 5, '౬': 6, '౭': 7, '౮': 8, '౯': 9,
  '௦': 0, '௧': 1, '௨': 2, '௩': 3, '௪': 4, '௫': 5, '௬': 6, '௭': 7, '௮': 8, '௯': 9,
  '०': 0, '१': 1, '२': 2, '३': 3, '४': 4, '५': 5, '६': 6, '७': 7, '८': 8, '९': 9 };

// Keys are folded (see search.fold) so spelling variants meet: "teen"/"tin", "aadha"/"ada".
const NUMBER_WORDS = new Map(Object.entries({
  // English
  a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10,
  half: 0.5, quarter: 0.25, single: 1, double: 2, couple: 2,
  // Telugu (roman)
  oka: 1, okati: 1, rendu: 2, mudu: 3, nalugu: 4, naalugu: 4, aidu: 5, aaru: 6, edu: 7, enimidi: 8, tommidi: 9, padi: 10, ara: 0.5,
  // Hindi (roman)
  ek: 1, do: 2, tin: 3, teen: 3, char: 4, chaar: 4, panch: 5, paanch: 5, che: 6, chhe: 6, sat: 7, saat: 7, nau: 9, das: 10,
  ada: 0.5, adha: 0.5, aadha: 0.5, aadhi: 0.5, dedh: 1.5, dhai: 2.5, sava: 1.25,
  // Tamil (roman); "rendu" and "aaru" are the same as Telugu
  oru: 1, onnu: 1, irandu: 2, moonu: 3, munu: 3, naalu: 4, nalu: 4, anju: 5, ainthu: 5, ezhu: 7, ettu: 8, ombodhu: 9, onbathu: 9, pathu: 10, arai: 0.5,
  // Tamil script
  'ஒரு': 1, 'ஒன்று': 1, 'இரண்டு': 2, 'ரெண்டு': 2, 'மூன்று': 3, 'நான்கு': 4, 'நாலு': 4, 'ஐந்து': 5, 'அஞ்சு': 5, 'ஆறு': 6, 'ஏழு': 7, 'எட்டு': 8, 'ஒன்பது': 9, 'பத்து': 10, 'அரை': 0.5,
  // Telugu script
  'ఒక': 1, 'ఒకటి': 1, 'రెండు': 2, 'మూడు': 3, 'నాలుగు': 4, 'ఐదు': 5, 'ఆరు': 6, 'ఏడు': 7, 'ఎనిమిది': 8, 'తొమ్మిది': 9, 'పది': 10, 'అర': 0.5,
  // Hindi script
  'एक': 1, 'दो': 2, 'तीन': 3, 'चार': 4, 'पांच': 5, 'पाँच': 5, 'छह': 6, 'सात': 7, 'आठ': 8, 'नौ': 9, 'दस': 10, 'आधा': 0.5, 'आधी': 0.5, 'डेढ़': 1.5, 'ढाई': 2.5,
}).map(([k, v]) => [fold(k), v]));

// Unit words -> our unit keys. Plurals and Indian words included.
const UNIT_WORDS = new Map(Object.entries({
  katori: 'katori', katoris: 'katori', bowl: 'katori', bowls: 'katori', vati: 'katori', ginne: 'katori', cup: 'cup', cups: 'cup',
  kappu: 'cup', glass: 'glass', glasses: 'glass', glasu: 'glass', gilas: 'glass', lota: 'glass', plate: 'plate', plates: 'plate',
  piece: 'piece', pieces: 'piece', pc: 'piece', pcs: 'piece', mukka: 'piece', mukkalu: 'piece', tukda: 'piece', nos: 'piece',
  slice: 'slice', slices: 'slice', spoon: 'tbsp', spoons: 'tbsp', tbsp: 'tbsp', tablespoon: 'tbsp', chamcha: 'tbsp', chammach: 'tbsp',
  chencha: 'tbsp', tsp: 'tsp', teaspoon: 'tsp', handful: 'handful', gupedu: 'handful', mutthi: 'handful', scoop: 'scoop', scoops: 'scoop',
  g: 'g', gm: 'g', gms: 'g', gram: 'g', grams: 'g', ml: 'g', ladle: 'katori', karchi: 'katori', gareta: 'katori',
  'కటోరి': 'katori', 'గిన్నె': 'katori', 'కప్పు': 'cup', 'గ్లాసు': 'glass', 'గ్లాస్': 'glass', 'ప్లేట్': 'plate', 'ముక్క': 'piece', 'ముక్కలు': 'piece', 'చెంచా': 'tbsp', 'గుప్పెడు': 'handful',
  kinnam: 'katori', karandi: 'katori', tumbler: 'glass', dumbler: 'glass', thattu: 'plate', thundu: 'piece',
  'கிண்ணம்': 'katori', 'கரண்டி': 'katori', 'கப்': 'cup', 'டம்ளர்': 'glass', 'கிளாஸ்': 'glass', 'தட்டு': 'plate', 'பிளேட்': 'plate', 'துண்டு': 'piece', 'ஸ்பூன்': 'tbsp', 'கைப்பிடி': 'handful',
  'कटोरी': 'katori', 'कप': 'cup', 'गिलास': 'glass', 'प्लेट': 'plate', 'टुकड़ा': 'piece', 'पीस': 'piece', 'चम्मच': 'tbsp', 'मुट्ठी': 'handful',
}).map(([k, v]) => [fold(k), v]));

// Words that join items ("and", "with") in the three languages; also commas, "+" and full stops.
const SPLIT = /\s*(?:,|\+|&|\.|;|\band\b|\bwith\b|\bplus\b|\baur\b|\bor\b|\bmariyu\b|\btho\b|\bthoti\b|\bsaath\b|\bke saath\b|\bmatrum\b|మరియు|மற்றும்|और|के साथ)\s*/iu;
// Filler words that carry no food or amount ("I had", "tinnanu", "khaya").
const FILLER = new Set(['i', 'had', 'ate', 'have', 'eaten', 'my', 'for', 'breakfast', 'lunch', 'dinner', 'snack', 'snacks', 'today', 'of',
  'tinnanu', 'tinna', 'tagganu', 'tagina', 'khaya', 'khayi', 'piya', 'pi', 'liya', 'li', 'maine', 'mene', 'nenu', 'tiffin', 'lo', 'me', 'mein',
  'some', 'the', 'just', 'only', 'bas', 'konchem', 'thoda',
  'saapten', 'sapten', 'saapiten', 'saapitten', 'kudichen', 'konjam', 'சாப்பிட்டேன்', 'குடித்தேன்', 'குடிச்சேன்', 'கொஞ்சம்'].map(fold));
const OIL_WORDS = { less: /\b(less oil|low oil|no oil|takkuva nune|kam tel|kammi ennai|oil free)\b/i, restaurant: /\b(restaurant|hotel|outside|bayata|bahar ka|dhaba)\b/i };

const MAX_TEXT = 300;
const MAX_ITEMS = 12;

/** Parse one sentence. Returns { items: [{foodId, qty, unit, phrase}], unknown: [phrase], oil }. */
export function parseMeal(text) {
  const clean = String(text || '').slice(0, MAX_TEXT).replace(/[౦-౯०-९௦-௯]/g, (d) => DIGITS[d]);
  const oil = OIL_WORDS.less.test(clean) ? 'less' : OIL_WORDS.restaurant.test(clean) ? 'restaurant' : 'home';
  const chunks = clean.split(SPLIT).map((s) => s.trim()).filter(Boolean);
  const items = [];
  const unknown = [];
  for (const chunk of chunks.flatMap(splitAtNumbers)) {
    if (items.length >= MAX_ITEMS) break;
    const r = parseChunk(chunk);
    if (r.food) items.push({ foodId: r.food.id, qty: r.qty, unit: r.unit && (r.food.units[r.unit] || r.unit === 'g') ? r.unit : r.food.unit, phrase: chunk, ...(r.grams ? { grams: r.grams } : {}) });
    else if (r.rest) unknown.push(chunk.slice(0, 60));
  }
  // "2 roti" + a stray "unit only" chunk is fine; a grams amount becomes qty in grams.
  for (const it of items) if (it.grams) { it.qty = it.grams; it.unit = 'g'; delete it.grams; }
  return { items, unknown, oil };
}

/** "రెండు ఇడ్లీ ఒక కప్పు టీ" has no joining word: start a new item at each amount that follows a food word. */
function splitAtNumbers(chunk) {
  const out = [];
  let cur = [];
  let sawFood = false;
  for (const raw of chunk.split(/\s+/).filter(Boolean)) {
    const w = fold(raw);
    const isAmount = /^\d/.test(raw) || NUMBER_WORDS.has(w);
    if (isAmount && sawFood && w !== 'a') { out.push(cur.join(' ')); cur = []; sawFood = false; }
    cur.push(raw);
    if (!isAmount && !UNIT_WORDS.has(w) && !FILLER.has(w)) sawFood = true;
  }
  if (cur.length) out.push(cur.join(' '));
  return out;
}

function parseChunk(chunk) {
  const words = chunk.split(/\s+/).filter(Boolean);
  let qty = null; let unit = null; let grams = null;
  const rest = [];
  for (let i = 0; i < words.length; i++) {
    const raw = words[i];
    const w = fold(raw);
    const m = raw.match(/^(\d+(?:[.,]\d+)?)(g|gm|gms|ml|k)?$/i);
    if (m) {
      const v = Number(m[1].replace(',', '.'));
      if (m[2] && /^(g|gm|gms|ml)$/i.test(m[2])) grams = v; else qty = (qty ?? 0) + v;
      continue;
    }
    if (NUMBER_WORDS.has(w)) { qty = (qty && NUMBER_WORDS.get(w) < 1) ? qty + NUMBER_WORDS.get(w) : (qty ?? 0) + NUMBER_WORDS.get(w); continue; }
    if (UNIT_WORDS.has(w)) {
      const u = UNIT_WORDS.get(w);
      if (u === 'g' && qty) { grams = qty; qty = null; } else unit = u;
      continue;
    }
    if (FILLER.has(w)) continue;
    rest.push(raw);
  }
  const phrase = rest.join(' ');
  const food = phrase ? bestFood(phrase) : null;
  return { food, qty: clampQty(qty ?? 1), unit, grams: grams && grams > 0 && grams <= 3000 ? grams : null, rest: phrase };
}

function clampQty(q) { return Math.min(50, Math.max(0.25, Math.round(q * 100) / 100)); }
