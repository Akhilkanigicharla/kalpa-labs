// Kalpa Thali store app: the Log screen (type a meal, search, portion, custom food).
import { useMemo, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import { BY_ID, UNITS } from '../../src/foods.js';
import { MEALS, makeEntry, entryNutrients, mealForHour } from '../../src/log.js';
import { parseMeal } from '../../src/parse.js';
import { search } from '../../src/search.js';
import { foodName } from '../../src/i18n.js';
import { Btn, Seg, Field, Card, Row } from '../parts.js';

export function Log({ state, update, t, s, c, go, say, addEntries, now }) {
  const [meal, setMeal] = useState(mealForHour(now().getHours()));
  const [text, setText] = useState('');
  const [parsed, setParsed] = useState(null);
  const [q, setQ] = useState('');
  const [pick, setPick] = useState(null);
  const [custom, setCustom] = useState(null);
  const lang = state.prefs.lang;
  const results = useMemo(() => (q.trim() ? search(q, { veg: state.prefs.veg, vrat: state.prefs.vrat }) : state.recent.map((id) => BY_ID.get(id)).filter(Boolean)), [q, state.prefs, state.recent]);
  const done = (n, name) => { if (n) { say(`${t('added')}: ${name}`); go('today'); } };

  if (pick) return <Portion {...{ state, t, s, c, food: pick, meal, onBack: () => setPick(null), onAdd: (d) => done(addEntries([d], 'manual'), foodName(pick, lang)) }} />;
  if (custom) return <Custom {...{ t, s, meal, onBack: () => setCustom(null), onAdd: (d) => done(addEntries([d], 'custom'), d.name) }} />;

  return (
    <View>
      <Seg s={s} label={t('meal')} value={meal} onChange={setMeal} options={MEALS.map((m) => [m, t(m)])} />
      <Card s={s}>
        <Text style={s.h2}>{t('say_or_type')}</Text>
        <TextInput testID="say" style={[s.input, { minHeight: 88, textAlignVertical: 'top' }]} multiline maxLength={300} value={text}
          onChangeText={setText} placeholder={t('say_hint')} placeholderTextColor={c.muted} accessibilityLabel={t('say_or_type')} />
        <Text style={s.small}>{t('kb_mic')}</Text>
        <Btn s={s} kind="primary" label={t('read_meal')} testID="read" onPress={() => setParsed(parseMeal(text))} disabled={!text.trim()} />
        {parsed && (
          <View>
            <Text style={s.h2}>{t('found')}</Text>
            {parsed.items.map((it, i) => {
              const food = BY_ID.get(it.foodId);
              const n = entryNutrients({ foodId: it.foodId, qty: it.qty, unit: it.unit, oil: parsed.oil });
              return <Row key={`${it.foodId}-${i}`} s={s} k={`${foodName(food, lang)} · ${it.unit === 'g' ? `${it.qty} g` : `${it.qty} ${t(`unit_${it.unit}`)}`}`} v={`${n ? n.kcal : 0}`} />;
            })}
            {parsed.unknown.length > 0 && <Text style={s.note}>{t('not_found')} {parsed.unknown.join(', ')}</Text>}
            {parsed.items.length > 0 && (
              <Btn s={s} kind="primary" testID="add-all" label={t('add_all')}
                onPress={() => { const n = addEntries(parsed.items.map((it) => ({ foodId: it.foodId, qty: it.qty, unit: it.unit, oil: parsed.oil, meal })), 'voice'); setParsed(null); setText(''); done(n, `${n}`); }} />
            )}
          </View>
        )}
      </Card>
      <Card s={s}>
        <Text style={s.h2}>{t('add_food')}</Text>
        <TextInput testID="search" style={s.input} value={q} onChangeText={setQ} placeholder={t('search_food')} placeholderTextColor={c.muted}
          accessibilityLabel={t('search_food')} maxLength={60} autoCorrect={false} />
        {!q.trim() && results.length > 0 && <Text style={s.label}>{t('recent')}</Text>}
        {results.map((f) => (
          <Pressable key={f.id} testID={`food-${f.id}`} accessibilityRole="button" onPress={() => setPick(f)} style={({ pressed }) => [s.result, pressed && { backgroundColor: c.soft }]}>
            <View style={{ flex: 1 }}>
              <Text style={s.bodyB}>{foodName(f, lang)}</Text>
              {lang !== 'en' && <Text style={s.small}>{f.names.en}</Text>}
            </View>
            <Text style={s.small}>{Math.round((f.per100.kcal * (f.units[f.unit] ?? UNITS[f.unit])) / 100)} kcal / 1 {t(`unit_${f.unit}`)}</Text>
          </Pressable>
        ))}
        {q.trim() && results.length === 0 && <Text style={s.muted}>{t('no_results')}</Text>}
        <Btn s={s} kind="link" label={t('custom_food')} onPress={() => setCustom({})} testID="custom" />
      </Card>
    </View>
  );
}

function Portion({ state, t, s, c, food, meal, onBack, onAdd }) {
  const [qty, setQty] = useState(1);
  const [unit, setUnit] = useState(food.unit);
  const [oil, setOil] = useState('home');
  const units = [...new Set([food.unit, ...Object.keys(food.units).filter((u) => u !== 'g'), 'g'])];
  const step = unit === 'g' ? 10 : 0.5;
  const n = entryNutrients({ foodId: food.id, qty, unit, oil });
  return (
    <View>
      <Btn s={s} kind="link" label={`‹ ${t('back')}`} onPress={onBack} />
      <Card s={s}>
        <Text style={s.h1}>{foodName(food, state.prefs.lang)}</Text>
        <Text style={s.label}>{t('qty')}</Text>
        <View style={s.stepper}>
          <Btn s={s} label="−" testID="minus" onPress={() => setQty((x) => Math.max(step, Math.round((x - step) * 100) / 100))} />
          <Text style={s.big} testID="qty">{qty}</Text>
          <Btn s={s} label="+" testID="plus" onPress={() => setQty((x) => Math.min(unit === 'g' ? 3000 : 50, Math.round((x + step) * 100) / 100))} />
        </View>
        <Seg s={s} label={t('qty')} value={unit} onChange={(u) => { setUnit(u); setQty(u === 'g' ? 100 : 1); }} options={units.map((u) => [u, t(`unit_${u}`)])} />
        {food.tags.includes('oil') && <Seg s={s} label={t('oil')} value={oil} onChange={setOil} options={['less', 'home', 'restaurant'].map((k) => [k, t(`oil_${k}`)])} />}
        <Row s={s} k="kcal" v={`${n ? n.kcal : 0}`} />
        <Row s={s} k={t('protein')} v={`${n ? n.p : 0} g`} />
        <Text style={s.small}>{t('approx')}</Text>
        <Btn s={s} kind="primary" label={t('add')} testID="add" onPress={() => onAdd({ foodId: food.id, qty, unit, oil, meal })} />
      </Card>
    </View>
  );
}

function Custom({ t, s, meal, onBack, onAdd }) {
  const [f, setF] = useState({ name: '', kcal: '', grams: '' });
  const [err, setErr] = useState(null);
  const set = (k) => (v) => setF((x) => ({ ...x, [k]: v }));
  const add = () => {
    try { makeEntry({ name: f.name, per100: { kcal: Number(f.kcal) }, grams: Number(f.grams), meal }); } catch { setErr(t('err_custom')); return; }
    onAdd({ name: f.name, per100: { kcal: Number(f.kcal), p: 0, c: 0, f: 0, fib: 0 }, grams: Number(f.grams), meal });
  };
  return (
    <View>
      <Btn s={s} kind="link" label={`‹ ${t('back')}`} onPress={onBack} />
      <Card s={s}>
        <Text style={s.h1}>{t('custom_food')}</Text>
        <Field s={s} label={t('food_name')} value={f.name} onChangeText={set('name')} maxLength={60} testID="c-name" />
        <Field s={s} label={t('kcal_per100')} value={f.kcal} onChangeText={set('kcal')} keyboardType="number-pad" maxLength={3} testID="c-kcal" />
        <Field s={s} label={t('grams_eaten')} value={f.grams} onChangeText={set('grams')} keyboardType="number-pad" maxLength={4} testID="c-grams" />
        {err && <Text style={s.err}>{err}</Text>}
        <Btn s={s} kind="primary" label={t('add')} onPress={add} testID="c-add" />
      </Card>
    </View>
  );
}
