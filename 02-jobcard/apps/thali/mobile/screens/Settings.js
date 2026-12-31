// Kalpa Thali store app: Settings (prices, trial, language, theme, filters, backup, delete all).
import { Alert, Share, Switch, Text, View } from 'react-native';
import { targets } from '../../src/nutrition.js';
import { priceTable, formatMoney, planStatus, startTrial, PRO_FEATURES } from '../../src/pricing.js';
import { exportJson, emptyState } from '../../src/storage.js';
import { LANGS } from '../../src/i18n.js';
import { Btn, Seg, Card, Row } from '../parts.js';

export function Settings({ state, update, t, s, reg, now, say, go }) {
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
