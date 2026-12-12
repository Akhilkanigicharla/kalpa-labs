// Kalpa Thali store app (Android + iPhone, Expo). Same food list, parser, targets, prices and languages as the
// web app: everything in ../src is shared, so a fix there reaches both. React Native Text never runs markup,
// so food names and imported files can't inject anything. No microphone or camera permission: people speak
// through their phone keyboard's mic, and the AI and photo helpers come to the store app with payments (A479).
import { useEffect, useMemo, useRef, useState } from 'react';
import { Alert, Pressable, ScrollView, Share, StyleSheet, Switch, Text, TextInput, View, useColorScheme } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import { getCalendars, getLocales } from 'expo-localization';
import { BY_ID, UNITS } from '../src/foods.js';
import { validateProfile, targets, bmi, bmiBand } from '../src/nutrition.js';
import { MEALS, makeEntry, entryNutrients, totals, byMeal, series, streak, mealForHour, localDate, addDays } from '../src/log.js';
import { parseMeal } from '../src/parse.js';
import { search } from '../src/search.js';
import { region, priceTable, formatMoney, planStatus, isPro, startTrial, PRO_FEATURES, FREE_HISTORY_DAYS } from '../src/pricing.js';
import { exportJson, emptyState } from '../src/storage.js';
import { makeT, foodName, LANGS } from '../src/i18n.js';
import { COLORS, TAP } from './theme.js';
import { openStore } from './store.js';

const TABS = [['today', '◉'], ['log', '＋'], ['progress', '▤'], ['settings', '⚙']];
const BMI_KEY = { under: 'bmi_under', healthy: 'bmi_healthy', over: 'bmi_over', obese: 'bmi_obese' };

export default function App({ storeFactory = openStore, now = () => new Date() }) {
  const [boot, setBoot] = useState(null);
  useEffect(() => { let live = true; storeFactory().then((b) => live && setBoot(b)); return () => { live = false; }; }, [storeFactory]);
  return (
    <SafeAreaProvider>
      {boot ? <Thali boot={boot} now={now} /> : <View style={{ flex: 1 }} accessibilityLabel="loading" />}
    </SafeAreaProvider>
  );
}

function Thali({ boot, now }) {
  const [state, setState] = useState(() => boot.store.load());
  const [view, setView] = useState(state.profile ? 'today' : 'setup');
  const [date, setDate] = useState(localDate(now()));
  const [toast, setToast] = useState(null);
  const scheme = useColorScheme();
  const mode = state.prefs.theme === 'auto' ? (scheme === 'dark' ? 'dark' : 'light') : state.prefs.theme;
  const c = COLORS[mode];
  const s = useMemo(() => styles(c), [c]);
  const t = useMemo(() => makeT(state.prefs.lang), [state.prefs.lang]);
  const reg = useMemo(() => region({ timeZone: getCalendars()[0]?.timeZone || '', locale: getLocales()[0]?.languageTag || '' }), []);

  const update = (fn) => setState((old) => { const next = fn(old); boot.store.save(next); return boot.store.load(); });
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);
  const say = (text, undo) => { clearTimeout(timer.current); setToast({ text, undo }); timer.current = setTimeout(() => setToast(null), 5000); };
  const addEntries = (drafts, source) => {
    let n = 0;
    update((st) => {
      const add = [];
      for (const d of drafts) { try { add.push(makeEntry({ ...d, date, source }, now())); n++; } catch { /* skip a bad item, keep the rest */ } }
      const recent = [...new Set([...add.filter((e) => e.foodId).map((e) => e.foodId), ...st.recent])].slice(0, 12);
      return { ...st, entries: [...st.entries, ...add], recent };
    });
    return n;
  };
  const ctx = { state, update, t, s, c, date, setDate, go: setView, say, addEntries, reg, now };

  return (
    <SafeAreaView style={s.app} edges={['top', 'left', 'right']}>
      <StatusBar style={mode === 'dark' ? 'light' : 'dark'} />
      <View style={s.header}>
        <Text style={s.brand}>{t('app')}</Text>
        <Text style={s.tagline}>{t('tagline')}</Text>
      </View>
      {!boot.persistent && <Text style={s.warn}>{t('storage_off')}</Text>}
      <ScrollView contentContainerStyle={s.main} keyboardShouldPersistTaps="handled">
        {view === 'setup' && <Setup {...ctx} />}
        {view === 'today' && <Today {...ctx} />}
        {view === 'log' && <Log {...ctx} />}
        {view === 'progress' && <Progress {...ctx} />}
        {view === 'settings' && <Settings {...ctx} />}
      </ScrollView>
      {toast && (
        <View style={s.toast} accessibilityLiveRegion="polite">
          <Text style={s.toastText}>{toast.text}</Text>
          {toast.undo && <Btn s={s} kind="link" label={t('undo')} onPress={() => { toast.undo(); setToast(null); }} />}
        </View>
      )}
      {view !== 'setup' && (
        <SafeAreaView edges={['bottom']} style={s.tabs}>
          {TABS.map(([k, icon]) => (
            <Pressable key={k} testID={`tab-${k}`} accessibilityRole="tab" accessibilityState={{ selected: view === k }}
              onPress={() => setView(k)} style={[s.tab, view === k && s.tabOn]}>
              <Text style={[s.tabIcon, view === k && s.tabIconOn]}>{icon}</Text>
              <Text style={[s.tabLabel, view === k && s.tabLabelOn]} numberOfLines={1}>{t(k)}</Text>
            </Pressable>
          ))}
        </SafeAreaView>
      )}
    </SafeAreaView>
  );
}

/* ---------- small parts ---------- */

function Btn({ s, label, onPress, kind = 'plain', testID, disabled }) {
  const box = kind === 'primary' ? s.btnPrimary : kind === 'link' ? s.btnLink : kind === 'danger' ? s.btnDanger : s.btn;
  const txt = kind === 'primary' ? s.btnPrimaryText : kind === 'danger' ? s.btnDangerText : s.btnText;
  return (
    <Pressable testID={testID} accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={onPress}
      style={({ pressed }) => [box, pressed && { opacity: 0.75, transform: [{ scale: 0.98 }] }, disabled && { opacity: 0.5 }]}>
      <Text style={txt}>{label}</Text>
    </Pressable>
  );
}

function Seg({ s, value, options, onChange, label }) {
  return (
    <View style={s.seg} accessibilityRole="radiogroup" accessibilityLabel={label}>
      {options.map(([k, text]) => (
        <Pressable key={k} testID={`seg-${k}`} accessibilityRole="radio" accessibilityState={{ checked: value === k }}
          onPress={() => onChange(k)} style={[s.segO, value === k && s.segOn]}>
          <Text style={[s.segText, value === k && s.segTextOn]}>{text}</Text>
        </Pressable>
      ))}
    </View>
  );
}

function Field({ s, label, error, ...rest }) {
  return (
    <View style={s.field}>
      <Text style={s.label}>{label}</Text>
      <TextInput style={[s.input, error && s.inputErr]} accessibilityLabel={label} placeholderTextColor={s.muted.color} {...rest} />
      {error ? <Text style={s.err}>{error}</Text> : null}
    </View>
  );
}

function Card({ s, children, style }) { return <View style={[s.card, style]}>{children}</View>; }

function Bar({ s, c, value, max, color }) {
  const pct = max > 0 ? Math.min(1, value / max) : 0;
  return <View style={s.barTrack}><View style={[s.barFill, { width: `${Math.round(pct * 100)}%`, backgroundColor: value > max ? c.flame : color || c.world }]} /></View>;
}

/* ---------- setup ---------- */

function Setup({ state, update, t, s, go }) {
  const p = state.profile || {};
  const [f, setF] = useState({ age: p.age ? String(p.age) : '', sex: p.sex || '', heightCm: p.heightCm ? String(p.heightCm) : '', weightKg: p.weightKg ? String(p.weightKg) : '',
    activity: p.activity || 'light', goal: p.goal || 'maintain', glp1: !!p.glp1, pregnant: !!p.pregnant });
  const [errors, setErrors] = useState({});
  const [result, setResult] = useState(null);
  const set = (k) => (v) => setF((x) => ({ ...x, [k]: v }));
  const submit = () => {
    const r = validateProfile(f);
    if (!r.ok) { setErrors(r.errors); setResult(null); return; }
    setErrors({}); setResult({ profile: r.profile, tg: targets(r.profile) });
  };
  const e = (k) => (errors[k] ? t(errors[k]) : null);
  return (
    <View>
      <Text style={s.h1}>{t('setup_title')}</Text>
      <Text style={s.muted}>{t('setup_intro')}</Text>
      <Card s={s}>
        <Field s={s} label={t('age')} value={f.age} onChangeText={set('age')} keyboardType="number-pad" maxLength={3} error={e('age')} testID="age" />
        <Text style={s.label}>{t('sex')}</Text>
        <Seg s={s} label={t('sex')} value={f.sex} onChange={set('sex')} options={[['female', t('female')], ['male', t('male')]]} />
        {e('sex') ? <Text style={s.err}>{e('sex')}</Text> : null}
        <Field s={s} label={t('height')} value={f.heightCm} onChangeText={set('heightCm')} keyboardType="decimal-pad" maxLength={5} error={e('heightCm')} testID="height" />
        <Field s={s} label={t('weight')} value={f.weightKg} onChangeText={set('weightKg')} keyboardType="decimal-pad" maxLength={5} error={e('weightKg')} testID="weight" />
        <Text style={s.label}>{t('activity')}</Text>
        <Seg s={s} label={t('activity')} value={f.activity} onChange={set('activity')} options={['sedentary', 'light', 'moderate', 'active'].map((k) => [k, t(k)])} />
        <Text style={s.label}>{t('goal')}</Text>
        <Seg s={s} label={t('goal')} value={f.goal} onChange={set('goal')} options={['lose', 'maintain', 'gain'].map((k) => [k, t(k)])} />
        <View style={s.switchRow}><Text style={s.body}>{t('glp1_q')}</Text><Switch accessibilityLabel={t('glp1_q')} value={f.glp1} onValueChange={set('glp1')} /></View>
        {f.sex === 'female' && <View style={s.switchRow}><Text style={s.body}>{t('pregnant_q')}</Text><Switch accessibilityLabel={t('pregnant_q')} value={f.pregnant} onValueChange={set('pregnant')} /></View>}
        <Btn s={s} kind="primary" label={t('see_target')} onPress={submit} testID="see-target" />
      </Card>
      {result && (
        <Card s={s} style={s.targetCard}>
          <Text style={s.big} testID="target-kcal">{result.tg.kcal.toLocaleString('en-IN')} <Text style={s.unit}>kcal</Text></Text>
          <Row s={s} k={t('protein')} v={`${result.tg.protein} g`} />
          <Row s={s} k={t('carbs')} v={`${result.tg.carbs} g`} />
          <Row s={s} k={t('fat')} v={`${result.tg.fat} g`} />
          <Row s={s} k={t('bmi')} v={`${bmi(result.profile).toFixed(1)} · ${t(BMI_KEY[bmiBand(bmi(result.profile))])}`} />
          {result.tg.notes.map((n) => <Text key={n} style={s.note}>{t(n)}</Text>)}
          <Btn s={s} kind="primary" label={t('start')} testID="start" onPress={() => { update((st) => ({ ...st, profile: result.profile })); go('today'); }} />
        </Card>
      )}
      <Text style={s.small}>{t('disclaimer')}</Text>
    </View>
  );
}

function Row({ s, k, v }) { return <View style={s.row}><Text style={s.body}>{k}</Text><Text style={s.num}>{v}</Text></View>; }

/* ---------- today ---------- */

function Today({ state, update, t, s, c, date, setDate, go, say, now }) {
  const today = localDate(now());
  const tg = targets(state.profile);
  const day = state.entries.filter((e) => e.date === date);
  const tot = totals(day);
  const left = tg.kcal - tot.kcal;
  const status = planStatus(state.plan, now().getTime());
  const oldest = addDays(today, -(FREE_HISTORY_DAYS - 1));
  const locked = !isPro(status) && date < oldest;
  const meals = byMeal(day);
  const remove = (e) => {
    update((st) => ({ ...st, entries: st.entries.filter((x) => x.id !== e.id) }));
    say(t('removed'), () => update((st) => ({ ...st, entries: [...st.entries, e] })));
  };
  return (
    <View>
      <View style={s.dateRow}>
        <Btn s={s} label="‹" onPress={() => setDate(addDays(date, -1))} testID="prev-day" />
        <Text style={s.h1} testID="date-label">{date === today ? t('today') : date}</Text>
        <Btn s={s} label="›" onPress={() => setDate(addDays(date, 1))} disabled={date >= today} testID="next-day" />
      </View>
      {locked ? <Card s={s}><Text style={s.body}>{t('history_locked')}</Text></Card> : (
        <>
          <Card s={s}>
            <Text style={[s.big, left < 0 && { color: c.flame }]} testID="kcal-left">{Math.abs(left).toLocaleString('en-IN')}</Text>
            <Text style={s.muted}>{left >= 0 ? t('kcal_left') : t('kcal_over')}</Text>
            <Bar s={s} c={c} value={tot.kcal} max={tg.kcal} color={c.accent} />
            <Text style={s.small}>{t('eaten')} {tot.kcal} · {t('target')} {tg.kcal} kcal</Text>
            {[['protein', 'p', tg.protein], ['carbs', 'c', tg.carbs], ['fat', 'f', tg.fat], ['fibre', 'fib', tg.fibre]].map(([k, key, max]) => (
              <View key={k} style={s.macro}>
                <View style={s.row}><Text style={s.body}>{t(k)}</Text><Text style={s.num}>{tot[key]} / {max} g</Text></View>
                <Bar s={s} c={c} value={tot[key]} max={max} />
              </View>
            ))}
          </Card>
          {state.profile.glp1 && <Text style={s.note}>{t('glp1_tip')}</Text>}
          {MEALS.map((m) => (
            <Card s={s} key={m}>
              <View style={s.row}>
                <Text style={s.h2}>{t(m)}</Text>
                <Text style={s.num}>{totals(meals[m]).kcal} kcal</Text>
              </View>
              {meals[m].length === 0 ? <Text style={s.muted}>{t('empty_meal')}</Text> : meals[m].map((e) => {
                const food = e.foodId ? BY_ID.get(e.foodId) : null;
                const n = entryNutrients(e);
                return (
                  <View key={e.id} style={s.entry}>
                    <View style={{ flex: 1 }}>
                      <Text style={s.body} numberOfLines={3}>{food ? foodName(food, state.prefs.lang) : e.name}</Text>
                      <Text style={s.small}>{e.unit === 'g' ? `${e.grams || e.qty} g` : `${e.qty} ${t(`unit_${e.unit}`)}`}{e.oil !== 'home' ? ` · ${t(`oil_${e.oil}`)}` : ''}</Text>
                    </View>
                    <Text style={s.num}>{n ? n.kcal : 0}</Text>
                    <Pressable accessibilityRole="button" accessibilityLabel={`${t('remove')} ${food ? foodName(food, state.prefs.lang) : e.name}`}
                      testID="del" onPress={() => remove(e)} style={s.del}><Text style={{ color: c.flame, fontSize: 18 }}>×</Text></Pressable>
                  </View>
                );
              })}
            </Card>
          ))}
          {day.length === 0 && <Btn s={s} kind="primary" label={t('add_food')} onPress={() => go('log')} />}
        </>
      )}
    </View>
  );
}

/* ---------- log ---------- */

function Log({ state, update, t, s, c, go, say, addEntries, now }) {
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

/* ---------- progress ---------- */

function Progress({ state, update, t, s, c, now }) {
  const today = localDate(now());
  const tg = targets(state.profile);
  const week = series(state.entries, today, 7);
  const max = Math.max(tg.kcal, ...week.map((d) => d.kcal)) || 1;
  const logged = week.filter((d) => d.logged);
  const avg = logged.length ? Math.round(logged.reduce((a, d) => a + d.kcal, 0) / logged.length) : 0;
  const [kg, setKg] = useState('');
  const [err, setErr] = useState(null);
  const addWeight = () => {
    const v = Number(String(kg).replace(',', '.'));
    if (!Number.isFinite(v) || v < 30 || v > 250) { setErr(t('err_weight')); return; }
    setErr(null); setKg('');
    update((st) => ({ ...st, weights: [...st.weights.filter((w) => w.date !== today), { date: today, kg: Math.round(v * 10) / 10 }] }));
  };
  return (
    <View>
      <Text style={s.h1}>{t('progress')}</Text>
      <Card s={s}>
        <Text style={s.h2}>{t('week')}</Text>
        <View style={s.chart} accessibilityLabel={`${t('week')}: ${week.map((d) => d.kcal).join(', ')} kcal`}>
          {week.map((d) => (
            <View key={d.date} style={s.col}>
              <View style={[s.colBar, { height: Math.max(2, Math.round((d.kcal / max) * 120)), backgroundColor: d.kcal > tg.kcal ? c.flame : c.world }]} />
              <Text style={s.small}>{d.date.slice(8)}</Text>
            </View>
          ))}
        </View>
        <Row s={s} k={t('avg')} v={`${avg} kcal`} />
        <Row s={s} k={t('streak')} v={`${streak(state.entries, today)}`} />
      </Card>
      <Card s={s}>
        <Text style={s.h2}>{t('weight_log')}</Text>
        <View style={s.rowGap}>
          <TextInput testID="kg" style={[s.input, { flex: 1 }]} value={kg} onChangeText={setKg} keyboardType="decimal-pad" maxLength={5}
            placeholder="kg" placeholderTextColor={c.muted} accessibilityLabel={t('weight')} />
          <Btn s={s} kind="primary" label={t('add_weight')} onPress={addWeight} testID="add-weight" />
        </View>
        {err && <Text style={s.err}>{err}</Text>}
        {state.weights.slice(-7).reverse().map((w) => <Row key={w.date} s={s} k={w.date} v={`${w.kg} kg`} />)}
      </Card>
    </View>
  );
}

/* ---------- settings ---------- */

function Settings({ state, update, t, s, reg, now, say, go }) {
  const pt = priceTable(reg);
  const status = planStatus(state.plan, now().getTime());
  const tg = targets(state.profile);
  const set = (k) => (v) => update((st) => ({ ...st, prefs: { ...st.prefs, [k]: v } }));
  const backup = () => Share.share({ title: 'Kalpa Thali backup', message: exportJson(state, now()) }).catch(() => {});
  const wipe = () => Alert.alert(t('delete_all'), t('delete_confirm'), [
    { text: t('cancel'), style: 'cancel' },
    { text: t('delete_all'), style: 'destructive', onPress: () => { update(() => emptyState()); say(t('deleted')); go('setup'); } },
  ]);
  return (
    <View>
      <Text style={s.h1}>{t('settings')}</Text>
      <Card s={s}>
        <Text style={s.h2}>{t('price_title')}</Text>
        <View style={s.rowGap}>
          <View style={s.price}><Text style={s.bigSm}>{formatMoney(pt.monthly, reg)}</Text><Text style={s.small}>{t('per_month')}</Text></View>
          <View style={[s.price, s.priceBest]}><Text style={s.bigSm}>{formatMoney(pt.yearly, reg)}</Text><Text style={s.small}>{t('per_year')} · {t('save_pct')} {pt.save}%</Text></View>
        </View>
        {PRO_FEATURES.map((k) => <Text key={k} style={s.body}>• {t(k)}</Text>)}
        <Text style={s.small}>{t('free_has')}</Text>
        <Text style={s.bodyB} testID="plan">{t('plan')}: {t(status.tier === 'trial' ? 'trial' : status.tier)}{status.daysLeft ? ` · ${status.daysLeft} ${t('days_left')}` : ''}</Text>
        {status.tier === 'free' && !status.trialUsed && <Btn s={s} kind="primary" label={t('start_trial')} testID="trial" onPress={() => update((st) => ({ ...st, plan: startTrial(st.plan, now()) }))} />}
        {status.trialUsed && <Text style={s.note}>{t('trial_used')}</Text>}
        <Text style={s.small}>{t('pay_soon')}</Text>
      </Card>
      <Card s={s}>
        <Text style={s.h2}>{t('language')}</Text>
        <Seg s={s} label={t('language')} value={state.prefs.lang} onChange={set('lang')} options={LANGS} />
        <Text style={s.h2}>{t('theme')}</Text>
        <Seg s={s} label={t('theme')} value={state.prefs.theme} onChange={set('theme')} options={[['auto', t('auto')], ['light', t('light_t')], ['dark', t('dark_t')]]} />
        <View style={s.switchRow}><Text style={s.body}>{t('veg_only')}</Text><Switch accessibilityLabel={t('veg_only')} value={!!state.prefs.veg} onValueChange={set('veg')} /></View>
        <View style={s.switchRow}><Text style={s.body}>{t('vrat_mode')}</Text><Switch accessibilityLabel={t('vrat_mode')} value={!!state.prefs.vrat} onValueChange={set('vrat')} /></View>
        <Btn s={s} label={t('setup_title')} onPress={() => go('setup')} />
      </Card>
      <Card s={s}>
        <Row s={s} k={t('target')} v={`${tg.kcal} kcal`} />
        <Row s={s} k={t('bmr')} v={`${tg.bmr} kcal`} />
        <Row s={s} k={t('maintain_kcal')} v={`${tg.maintain} kcal`} />
      </Card>
      <Card s={s}>
        <Btn s={s} label={t('backup')} onPress={backup} testID="backup" />
        <Btn s={s} kind="danger" label={t('delete_all')} onPress={wipe} testID="wipe" />
        <Text style={s.small}>{t('privacy')}</Text>
        <Text style={s.small}>{t('disclaimer')}</Text>
      </Card>
    </View>
  );
}

/* ---------- styles ---------- */

function styles(c) {
  const text = { color: c.fg, fontSize: 16, lineHeight: 23 };
  return StyleSheet.create({
    app: { flex: 1, backgroundColor: c.bg },
    header: { backgroundColor: c.world, paddingHorizontal: 16, paddingVertical: 10 },
    brand: { color: c.onWorld, fontSize: 22, fontWeight: '700' },
    tagline: { color: c.onWorld, opacity: 0.85, fontSize: 12, letterSpacing: 0.5 },
    warn: { backgroundColor: c.gold, color: '#1E2A1F', padding: 8, fontSize: 13 },
    main: { padding: 16, paddingBottom: 120, gap: 12, maxWidth: 560, width: '100%', alignSelf: 'center' },
    h1: { ...text, fontSize: 24, lineHeight: 32, fontWeight: '700', marginVertical: 4 },
    h2: { ...text, fontSize: 18, lineHeight: 26, fontWeight: '700', marginVertical: 4 },
    body: { ...text, flexShrink: 1 },
    bodyB: { ...text, fontWeight: '700' },
    muted: { color: c.muted, fontSize: 15, lineHeight: 22 },
    small: { color: c.muted, fontSize: 13, lineHeight: 19 },
    num: { color: c.fg, fontSize: 15, fontVariant: ['tabular-nums'], marginLeft: 8 },
    big: { color: c.fg, fontSize: 40, fontWeight: '700', fontVariant: ['tabular-nums'] },
    bigSm: { color: c.fg, fontSize: 24, fontWeight: '700' },
    unit: { fontSize: 16, color: c.muted },
    note: { color: c.fg, backgroundColor: c.soft, borderLeftWidth: 3, borderLeftColor: c.world, padding: 10, fontSize: 14, lineHeight: 20, marginVertical: 4 },
    err: { color: c.flame, fontSize: 14, marginTop: 4 },
    card: { backgroundColor: c.panel, borderColor: c.rule, borderWidth: 1, borderRadius: 14, padding: 16, gap: 8 },
    targetCard: { borderColor: c.world, borderWidth: 2 },
    field: { gap: 4 },
    label: { color: c.muted, fontSize: 14, fontWeight: '600', marginTop: 6 },
    input: { ...text, minHeight: TAP, borderWidth: 1, borderColor: c.rule, borderRadius: 10, paddingHorizontal: 12, paddingVertical: 10, backgroundColor: c.bg },
    inputErr: { borderColor: c.flame },
    btn: { minHeight: TAP, borderRadius: 999, borderWidth: 1, borderColor: c.rule, paddingHorizontal: 18, alignItems: 'center', justifyContent: 'center', backgroundColor: c.panel },
    btnText: { color: c.fg, fontSize: 16, fontWeight: '600' },
    btnPrimary: { minHeight: TAP, borderRadius: 999, paddingHorizontal: 18, alignItems: 'center', justifyContent: 'center', backgroundColor: c.accent, marginTop: 6 },
    btnPrimaryText: { color: c.accentFg, fontSize: 16, fontWeight: '700' },
    btnLink: { minHeight: TAP, justifyContent: 'center', alignSelf: 'flex-start', paddingHorizontal: 4 },
    btnDanger: { minHeight: TAP, borderRadius: 999, borderWidth: 1, borderColor: c.flame, paddingHorizontal: 18, alignItems: 'center', justifyContent: 'center' },
    btnDangerText: { color: c.flame, fontSize: 16, fontWeight: '600' },
    seg: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginVertical: 4 },
    segO: { minHeight: TAP, paddingHorizontal: 14, borderRadius: 999, borderWidth: 1, borderColor: c.rule, justifyContent: 'center', backgroundColor: c.panel },
    segOn: { backgroundColor: c.world, borderColor: c.world },
    segText: { color: c.fg, fontSize: 15 },
    segTextOn: { color: c.onWorld, fontWeight: '700' },
    switchRow: { minHeight: TAP, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
    row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', minHeight: 28 },
    rowGap: { flexDirection: 'row', gap: 8, alignItems: 'center' },
    dateRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
    barTrack: { height: 8, borderRadius: 4, backgroundColor: c.soft, overflow: 'hidden' },
    barFill: { height: 8, borderRadius: 4 },
    macro: { gap: 4 },
    entry: { flexDirection: 'row', alignItems: 'center', gap: 8, borderTopWidth: 1, borderTopColor: c.rule, paddingTop: 8 },
    del: { width: TAP, height: TAP, alignItems: 'center', justifyContent: 'center' },
    result: { flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 56, paddingVertical: 8, paddingHorizontal: 8, borderRadius: 10, borderWidth: 1, borderColor: c.rule },
    stepper: { flexDirection: 'row', alignItems: 'center', gap: 16 },
    chart: { flexDirection: 'row', alignItems: 'flex-end', justifyContent: 'space-between', height: 150, paddingTop: 8 },
    col: { alignItems: 'center', flex: 1, gap: 4 },
    colBar: { width: 22, borderRadius: 6 },
    price: { flex: 1, borderWidth: 1, borderColor: c.rule, borderRadius: 12, padding: 12, alignItems: 'center' },
    priceBest: { borderColor: c.gold, borderWidth: 2 },
    toast: { position: 'absolute', left: 16, right: 16, bottom: 96, backgroundColor: c.fg, borderRadius: 12, padding: 12, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
    toastText: { color: c.bg, fontSize: 15, flexShrink: 1 },
    tabs: { flexDirection: 'row', backgroundColor: c.panel, borderTopWidth: 1, borderTopColor: c.rule },
    tab: { flex: 1, minHeight: 60, alignItems: 'center', justifyContent: 'center', paddingVertical: 6 },
    tabOn: { backgroundColor: c.soft },
    tabIcon: { color: c.muted, fontSize: 20 },
    tabIconOn: { color: c.world },
    tabLabel: { color: c.muted, fontSize: 12 },
    tabLabelOn: { color: c.fg, fontWeight: '700' },
  });
}
