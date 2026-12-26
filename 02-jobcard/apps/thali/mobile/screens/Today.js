// Kalpa Thali store app: the Today screen (date nav, macro bars, meals, delete with undo).
import { Pressable, Text, View } from 'react-native';
import { BY_ID } from '../../src/foods.js';
import { targets } from '../../src/nutrition.js';
import { MEALS, entryNutrients, totals, byMeal, localDate, addDays } from '../../src/log.js';
import { planStatus, isPro, FREE_HISTORY_DAYS } from '../../src/pricing.js';
import { foodName } from '../../src/i18n.js';
import { Btn, Card, Bar } from '../parts.js';

export function Today({ state, update, t, s, c, date, setDate, go, say, now }) {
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
