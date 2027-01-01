// Kalpa Thali store app: the Progress screen (7-day bars, weight log).
import { useState } from 'react';
import { Text, TextInput, View } from 'react-native';
import { targets } from '../../src/nutrition.js';
import { series, streak, localDate } from '../../src/log.js';
import { Btn, Card, Row } from '../parts.js';

export function Progress({ state, update, t, s, c, now }) {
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
