// Kalpa Thali store app: first-run profile form and daily target.
import { useState } from 'react';
import { Switch, Text, View } from 'react-native';
import { validateProfile, targets, bmi, bmiBand } from '../../src/nutrition.js';
import { Btn, Seg, Field, Card, Row } from '../parts.js';

const BMI_KEY = { under: 'bmi_under', healthy: 'bmi_healthy', over: 'bmi_over', obese: 'bmi_obese' };


export function Setup({ state, update, t, s, go }) {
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
