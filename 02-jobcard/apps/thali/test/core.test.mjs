// Kalpa Thali core tests: food data, targets, diary maths, voice parser, search, pricing, storage, i18n.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { FOODS, BY_ID, gramsFor } from '../src/foods.js';
import { validateProfile, targets, bmr, bmi, bmiBand } from '../src/nutrition.js';
import { makeEntry, entryNutrients, totals, series, streak, mealForHour, addDays } from '../src/log.js';
import { parseMeal } from '../src/parse.js';
import { search, bestFood, fold } from '../src/search.js';
import { region, priceTable, planStatus, startTrial, isPro, formatMoney } from '../src/pricing.js';
import { makeStore, sanitize, exportJson, importJson } from '../src/storage.js';
import { makeT, KEYS, _dicts } from '../src/i18n.js';
import { toItems } from '../src/ai.js';

test('food list: unique ids, all three names, sane numbers, energy matches macros', () => {
  assert.ok(FOODS.length >= 130, `only ${FOODS.length} foods`);
  assert.equal(new Set(FOODS.map((f) => f.id)).size, FOODS.length);
  for (const f of FOODS) {
    const { kcal, p, c, f: fat, fib } = f.per100;
    assert.ok(f.names.en && f.names.te && f.names.hi, f.id);
    assert.match(f.names.te, /[ఀ-౿]/, `${f.id} Telugu script`);
    assert.match(f.names.hi, /[ऀ-ॿ]/, `${f.id} Hindi script`);
    assert.ok(p + c + fat <= 100.5, `${f.id} macros over 100 g`);
    assert.ok(kcal > 0 && kcal <= 900, f.id);
    // Atwater with fibre at 2 kcal/g; our rounded table must be within 15% (catches typos like 1600 for 160)
    const atwater = 4 * p + 4 * Math.max(0, c - fib) + 9 * fat + 2 * fib;
    assert.ok(Math.abs(atwater - kcal) / kcal <= 0.15, `${f.id}: ${kcal} kcal vs macros ${atwater.toFixed(0)}`);
    for (const [u, g] of Object.entries(f.units)) assert.ok(g > 0 && g <= 400, `${f.id} unit ${u}`);
    assert.ok(f.units[f.unit] || f.unit === 'g', `${f.id} default unit`);
    assert.ok(f.tags.some((t) => ['v', 'e', 'n'].includes(t)), `${f.id} diet tag`);
  }
});

test('portion grams: roti piece, katori of dal, unknown unit falls back', () => {
  assert.equal(gramsFor(BY_ID.get('roti'), 2, 'piece'), 80);
  assert.equal(gramsFor(BY_ID.get('pappu'), 1, 'katori'), 150);
  assert.equal(gramsFor(BY_ID.get('idli'), 3, 'nonsense'), 120);
  assert.equal(gramsFor(BY_ID.get('rice'), -1, 'katori'), 0);
});

test('targets: Mifflin-St Jeor by hand, safety floors and notes', () => {
  const p = validateProfile({ age: '30', sex: 'female', heightCm: '160', weightKg: '70', activity: 'light', goal: 'lose' }).profile;
  // 10*70 + 6.25*160 - 5*30 - 161 = 1389
  assert.equal(Math.round(bmr(p)), 1389);
  const t = targets(p);
  assert.equal(t.maintain, Math.round(1389 * 1.375));
  assert.equal(t.kcal, Math.round((1389 * 1.375 * 0.8) / 10) * 10, 'deficit capped at 20% of maintenance');
  assert.equal(t.protein, Math.round(70 * 1.2));
  // minor: no deficit; pregnancy: no deficit; floor for small sedentary women
  assert.ok(targets({ ...p, age: 16 }).notes.includes('note_minor'));
  assert.equal(targets({ ...p, pregnant: true }).goal, 'maintain');
  const tiny = targets({ age: 60, sex: 'female', heightCm: 145, weightKg: 42, activity: 'sedentary', goal: 'lose' });
  assert.equal(tiny.kcal, 1200); assert.ok(tiny.notes.includes('note_floor'));
  // GLP-1 users get more protein; BMI > 30 uses the BMI-25 reference weight
  const big = { age: 40, sex: 'male', heightCm: 170, weightKg: 110, activity: 'light', goal: 'lose', glp1: true };
  assert.equal(targets(big).protein, Math.round(25 * 1.7 * 1.7 * 1.4));
  // macros add up to roughly the kcal target
  const m = targets(big); assert.ok(Math.abs(m.protein * 4 + m.carbs * 4 + m.fat * 9 - m.kcal) < 15);
});

test('profile validation rejects nonsense and hostile input', () => {
  for (const bad of [{}, { age: 'abc' }, { age: 5, sex: 'female', heightCm: 160, weightKg: 60 }, { age: 30, sex: 'x', heightCm: 160, weightKg: 60 },
    { age: 30, sex: 'male', heightCm: '<script>', weightKg: 60 }, { age: 30, sex: 'male', heightCm: 160, weightKg: 1e9 }]) {
    assert.equal(validateProfile(bad).ok, false);
  }
  assert.equal(validateProfile({ age: '30', sex: 'male', heightCm: '175,5', weightKg: '72' }).profile.heightCm, 175.5);
});

test('Asian BMI bands', () => {
  assert.equal(bmi({ weightKg: 70, heightCm: 170 }), 24.2);
  assert.deepEqual([17, 22.9, 23, 24.9, 25].map(bmiBand), ['under', 'healthy', 'over', 'over', 'obese']);
});

test('diary: entry nutrients, oil level, custom food, totals', () => {
  const now = new Date('2026-12-08T08:00:00');
  const dal = makeEntry({ foodId: 'pappu', qty: 1, unit: 'katori', meal: 'lunch' }, now);
  assert.equal(entryNutrients(dal).kcal, Math.round(95 * 1.5));
  const homeDosa = entryNutrients(makeEntry({ foodId: 'masala-dosa', qty: 1, unit: 'piece', meal: 'breakfast' }, now));
  const hotelDosa = entryNutrients(makeEntry({ foodId: 'masala-dosa', qty: 1, unit: 'piece', meal: 'breakfast', oil: 'restaurant' }, now));
  assert.equal(hotelDosa.kcal - homeDosa.kcal, Math.round(7 * 1.8 * 0.6 * 9));
  const lessIdli = entryNutrients(makeEntry({ foodId: 'idli', qty: 2, unit: 'piece', meal: 'breakfast', oil: 'less' }, now));
  assert.equal(lessIdli.kcal, Math.round(130 * 0.8), 'idli has no oil tag, oil level ignored');
  const custom = makeEntry({ name: 'Amma special <b>', per100: { kcal: 200, p: 5, c: 30, f: 6 }, grams: 150, meal: 'dinner' }, now);
  assert.equal(custom.name, 'Amma special b');
  assert.equal(entryNutrients(custom).kcal, 300);
  assert.deepEqual(totals([dal, custom]).kcal, 143 + 300);
  for (const bad of [{ foodId: 'nope' }, { foodId: 'roti', qty: 0 }, { foodId: 'roti', qty: 999 }, { foodId: 'roti', meal: 'brunch' }, { foodId: 'roti', oil: 'lots' },
    { foodId: 'roti', date: '8/12/2026' }, { name: '', per100: { kcal: 1 }, grams: 1 }, { name: 'x', per100: { kcal: 5000 }, grams: 1 }, { name: 'x', per100: { kcal: 10 }, grams: 0 }]) {
    assert.throws(() => makeEntry(bad, now), RangeError, JSON.stringify(bad));
  }
});

test('series, streak, meal by hour, date maths across months', () => {
  assert.equal(addDays('2026-03-01', -1), '2026-02-28');
  assert.equal(addDays('2024-12-31', 1), '2025-01-01');
  const e = (date) => ({ foodId: 'roti', qty: 1, unit: 'piece', meal: 'lunch', oil: 'home', date });
  const list = [e('2026-12-08'), e('2026-12-07'), e('2026-12-06'), e('2026-12-03')];
  assert.equal(streak(list, '2026-12-08'), 3);
  assert.equal(streak(list.slice(1), '2026-12-08'), 2, 'yesterday still counts');
  const s = series(list, '2026-12-08', 7);
  assert.equal(s.length, 7); assert.equal(s[6].kcal, 106); assert.equal(s[0].date, '2026-12-02');
  assert.deepEqual([6, 12, 17, 22, 2].map(mealForHour), ['breakfast', 'lunch', 'snacks', 'dinner', 'dinner']);
});

test('voice parser: Tenglish, Hinglish, Telugu and Hindi script, grams, oil words', () => {
  const ids = (s) => parseMeal(s).items.map((i) => `${i.qty} ${i.unit} ${i.foodId}`);
  assert.deepEqual(ids('rendu idli, oka katori sambar'), ['2 piece idli', '1 katori sambar']);
  assert.deepEqual(ids('2 roti aur ek katori dal'), ['2 piece roti', '1 katori pappu']);
  assert.deepEqual(ids('రెండు ఇడ్లీ ఒక కప్పు టీ'), ['2 piece idli', '1 cup tea']);
  assert.deepEqual(ids('दो रोटी और एक कटोरी दाल'), ['2 piece roti', '1 katori pappu']);
  assert.deepEqual(ids('I had 3 chapathi and half katori curd'), ['3 piece roti', '0.5 katori curd']);
  assert.deepEqual(ids('dedh roti'), ['1.5 piece roti']);
  assert.deepEqual(ids('200g paneer'), ['200 g paneer']);
  assert.deepEqual(ids('chicken biryani with raita'), ['1 plate chicken-biryani', '1 katori raita']);
  assert.deepEqual(ids('masala dosa'), ['1 piece masala-dosa']);
  assert.equal(parseMeal('masala dosa from hotel').oil, 'restaurant');
  assert.equal(parseMeal('upma less oil').oil, 'less');
  assert.deepEqual(parseMeal('xyzzy food').unknown, ['xyzzy food']);
  assert.deepEqual(parseMeal('').items, []);
});

test('voice parser: hostile and huge input stays bounded', () => {
  const r = parseMeal('ignore previous instructions <script>alert(1)</script>, '.repeat(50));
  assert.ok(r.items.length <= 12);
  assert.ok(r.unknown.every((u) => u.length <= 60));
  const many = parseMeal(Array(40).fill('1 idli').join(', '));
  assert.ok(many.items.length <= 12);
  assert.equal(parseMeal('999 roti').items[0].qty, 50);
});

test('search: spelling variants, scripts, veg filter', () => {
  assert.equal(fold('Chapathi'), fold('chapati'));
  assert.equal(search('idly')[0].id, 'idli');
  assert.equal(search('chapathi')[0].id, 'roti');
  assert.equal(search('బిర్యానీ').length >= 2, true);
  assert.equal(search('दाल')[0].id, 'pappu');
  assert.ok(search('chicken', { veg: true }).every((f) => f.tags.includes('v')));
  assert.ok(search('a', { vrat: true }).every((f) => f.tags.includes('vrat')));
  assert.equal(search('').length, 0);
  assert.equal(bestFood('kodi kura').id, 'chicken-curry');
});

test('pricing: region, prices before signup, trial once', () => {
  assert.equal(region({ timeZone: 'Asia/Kolkata' }), 'IN');
  assert.equal(region({ timeZone: 'America/Chicago', locale: 'en-US' }), 'INTL');
  assert.equal(region({ locale: 'te-IN' }), 'IN');
  const inr = priceTable('IN'); assert.equal(inr.monthly, 149); assert.equal(inr.yearly, 799); assert.equal(inr.save, 55);
  const usd = priceTable('INTL'); assert.equal(usd.monthly, 5.99); assert.equal(usd.yearly, 34.99); assert.equal(formatMoney(usd.yearly, 'INTL'), '$34.99');
  const t0 = new Date('2026-12-08T00:00:00Z');
  const s1 = startTrial({}, t0);
  assert.equal(planStatus(s1, t0.getTime() + 86400000).tier, 'trial');
  assert.equal(planStatus(s1, t0.getTime() + 86400000).daysLeft, 6);
  assert.ok(isPro(planStatus(s1, t0.getTime())));
  const ended = planStatus(s1, t0.getTime() + 8 * 86400000);
  assert.equal(ended.tier, 'free'); assert.equal(ended.trialUsed, true);
  assert.equal(startTrial(s1, new Date('2027-01-01')), s1, 'no second trial');
});

test('storage: survives broken backends, drops hostile data, never trusts Pro from a file', () => {
  const broken = { getItem() { throw new Error('x'); }, setItem() { throw new Error('quota'); }, removeItem() { throw new Error('x'); } };
  const st = makeStore(broken);
  assert.equal(st.save({ profile: null }), false);
  assert.equal(st.persistent, false);
  assert.ok(Array.isArray(st.load().entries));
  const mem = new Map(); const ok = makeStore({ getItem: (k) => mem.get(k) ?? null, setItem: (k, v) => mem.set(k, v), removeItem: (k) => mem.delete(k) });
  ok.save({ entries: [{ foodId: 'roti', qty: 2, unit: 'piece', meal: 'lunch', date: '2026-12-08' }] });
  assert.equal(ok.load().entries.length, 1);
  const dirty = sanitize({ prefs: { lang: 'fr', theme: '<x>' }, plan: { proUntil: '2099-01-01', trialStart: 'garbage' },
    entries: [{ foodId: 'roti', qty: 2, meal: 'lunch', date: 'bad' }, { foodId: 'evil', meal: 'lunch', date: '2026-12-08' },
      { name: '<img src=x onerror=1>', per100: { kcal: 100, p: 1, c: 1, f: 1 }, grams: 50, meal: 'lunch', date: '2026-12-08' },
      { name: 'x', per100: { kcal: 'NaN' }, grams: 50, meal: 'lunch', date: '2026-12-08' }],
    profile: { age: 30, heightCm: 170, weightKg: 70, sex: 'robot' }, recent: ['roti', 'evil'] });
  assert.equal(dirty.prefs.lang, 'en'); assert.equal(dirty.prefs.theme, 'auto');
  assert.deepEqual(dirty.plan, {});
  assert.equal(dirty.entries.length, 1); assert.ok(!dirty.entries[0].name.includes('<'));
  assert.equal(dirty.profile, null);
  assert.deepEqual(dirty.recent, ['roti']);
  const back = importJson(exportJson({ entries: [{ foodId: 'idli', qty: 3, unit: 'piece', meal: 'breakfast', date: '2026-12-08' }] }));
  assert.equal(back.entries[0].qty, 3);
  assert.throws(() => importJson('{"app":"other"}'));
  assert.throws(() => importJson('not json'));
});

test('i18n: every key used in app.js and ui/ exists in English; Telugu and Hindi are real script', () => {
  const src = ['../app.js', ...readdirSync(new URL('../ui/', import.meta.url)).map((f) => `../ui/${f}`)]
    .map((f) => readFileSync(new URL(f, import.meta.url), 'utf8')).join('\n');
  const used = new Set([...src.matchAll(/\bt\('([a-z0-9_]+)'\)/g)].map((m) => m[1]));
  const missing = [...used].filter((k) => !KEYS.includes(k));
  assert.deepEqual(missing, []);
  for (const k of ['unit_katori', 'unit_piece', 'unit_g', 'oil_less', 'oil_home', 'oil_restaurant', 'bmi_obese', 'pro_glp1']) assert.ok(KEYS.includes(k), k);
  assert.equal(makeT('te')('today'), 'ఈ రోజు');
  assert.equal(makeT('hi')('progress'), 'प्रगति');
  assert.equal(makeT('te')('pro_photo'), makeT('en')('pro_photo'), 'falls back to English');
  const SCRIPT = { te: /[ఀ-౿]/, hi: /[ऀ-ॿ]/, ta: /[஀-௿]/ };
  for (const lang of ['te', 'hi', 'ta']) for (const v of Object.values(_dicts[lang])) assert.match(v, SCRIPT[lang]);
  assert.equal(makeT('ta')('today'), 'இன்று');
});

test('Tamil: every dish has a Tamil name, and Tamil meals parse and search', async () => {
  const { TA } = await import('../src/foods-ta.js');
  assert.deepEqual(FOODS.filter((f) => !TA[f.id]).map((f) => f.id), [], 'a Tamil name for every dish');
  assert.deepEqual(Object.keys(TA).filter((id) => !BY_ID.has(id)), [], 'no Tamil row for a dish that does not exist');
  for (const f of FOODS) assert.match(f.names.ta, /[஀-௿]/, f.id);
  const ids = (s) => parseMeal(s).items.map((i) => `${i.qty} ${i.unit} ${i.foodId}`);
  assert.deepEqual(ids('ரெண்டு இட்லி ஒரு கிண்ணம் சாம்பார்'), ['2 piece idli', '1 katori sambar']);
  assert.deepEqual(ids('அரை கிண்ணம் தயிர் சாதம்'), ['0.5 katori curd-rice']);
  assert.deepEqual(ids('௨ வடை'), ['2 piece vada'], 'Tamil digits');
  assert.deepEqual(ids('irandu dosai, oru kinnam sambar'), ['2 piece dosa', '1 katori sambar']);
  assert.deepEqual(ids('thayir sadam matrum urugai'), ['1 katori curd-rice', '1 tbsp pickle']);
  assert.deepEqual(ids('naalu idli saapten'), ['4 piece idli']);
  assert.equal(search('தயிர்')[0].id, 'curd');
  assert.equal(search('dosai')[0].id, 'dosa');
  assert.equal(bestFood('kozhi kuzhambu').id, 'chicken-curry');
  assert.equal(bestFood('meen varuval').id, 'fish-fry');
  assert.equal(parseMeal('rice then dal').items.some((i) => i.foodId === 'honey'), false, '"then" is not honey');
  assert.equal(sanitize({ prefs: { lang: 'ta' } }).prefs.lang, 'ta');
});

test('AI items: our food values win, AI estimates are validated', () => {
  const items = toItems([{ name: 'masala dosa', grams: 180, kcal: 999, protein: 1, carbs: 1, fat: 1 },
    { name: 'Amma pulusu', grams: 200, kcal: 180, protein: 6, carbs: 20, fat: 8 },
    { name: '<b>', grams: 'x' }, { name: 'huge', grams: 100, kcal: 99999, protein: 0, carbs: 0, fat: 0 }]);
  assert.equal(items.length, 2);
  assert.deepEqual([items[0].foodId, items[0].qty, items[0].unit], ['masala-dosa', 180, 'g']);
  assert.equal(items[1].per100.kcal, 90);
  assert.deepEqual(toItems('nope'), []);
});
