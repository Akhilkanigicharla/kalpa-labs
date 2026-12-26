// Kalpa Thali store app (Android + iPhone, Expo). Same food list, parser, targets, prices and languages as the
// web app: everything in ../src is shared, so a fix there reaches both. React Native Text never runs markup,
// so food names and imported files can't inject anything. No microphone or camera permission: people speak
// through their phone keyboard's mic, and the AI and photo helpers come to the store app with payments (A701).
import { useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, View, useColorScheme } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import { getCalendars, getLocales } from 'expo-localization';
import { makeEntry, localDate } from '../src/log.js';
import { region } from '../src/pricing.js';
import { makeT } from '../src/i18n.js';
import { COLORS } from './theme.js';
import { openStore } from './store.js';
import { Btn } from './parts.js';
import { styles } from './styles.js';
import { Setup } from './screens/Setup.js';
import { Today } from './screens/Today.js';
import { Log } from './screens/Log.js';
import { Progress } from './screens/Progress.js';
import { Settings } from './screens/Settings.js';

const TABS = [['today', '◉'], ['log', '＋'], ['progress', '▤'], ['settings', '⚙']];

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
      {/* A plain status toast lets taps through to the list under it; with Undo only the button takes taps. */}
      {toast && (
        <View style={s.toast} accessibilityLiveRegion="polite" pointerEvents={toast.undo ? 'box-none' : 'none'}>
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
