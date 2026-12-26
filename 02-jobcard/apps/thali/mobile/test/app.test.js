// Store app tests: the real screens rendered with React Native Testing Library, tapped the way a customer would.
import { configure, fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { readFileSync } from 'fs';
import path from 'path';
import App from '../App';
import { openStore, KEY } from '../store';
import { COLORS } from '../theme';

jest.mock('@react-native-async-storage/async-storage', () => require('@react-native-async-storage/async-storage/jest/async-storage-mock'));
jest.mock('react-native-safe-area-context', () => require('react-native-safe-area-context/jest/mock').default);
jest.mock('expo-localization', () => ({ getCalendars: () => [{ timeZone: 'Asia/Kolkata' }], getLocales: () => [{ languageTag: 'en-IN' }] }));

configure({ asyncUtilTimeout: 5000 }); // the first render on a cold CI runner can take over the 1 s default

const NOW = () => new Date(2026, 11, 12, 8, 30); // local time, so the meal guess is breakfast in any time zone
const memStorage = (init = {}) => {
  const m = new Map(Object.entries(init));
  return { m, getItem: async (k) => (m.has(k) ? m.get(k) : null), setItem: async (k, v) => { m.set(k, v); }, removeItem: async (k) => { m.delete(k); } };
};
const PROFILE = { age: 34, sex: 'female', heightCm: 160, weightKg: 70, activity: 'light', goal: 'lose', glp1: false, pregnant: false };
const seeded = (extra = {}) => memStorage({ [KEY]: JSON.stringify({ schema: 1, profile: PROFILE, entries: [], weights: [], glp1: [], plan: {}, prefs: { lang: 'en', veg: false, theme: 'light' }, recent: [], ...extra }) });
const boot = (storage) => () => openStore(storage);

test('first run: setup shows errors, then a safe target, then Today', async () => {
  const storage = memStorage();
  render(<App storeFactory={boot(storage)} now={NOW} />);
  fireEvent.press(await screen.findByTestId('see-target'));
  expect(screen.getByText('Enter an age from 13 to 100.')).toBeTruthy();
  fireEvent.changeText(screen.getByTestId('age'), '34');
  fireEvent.changeText(screen.getByTestId('height'), '168');
  fireEvent.changeText(screen.getByTestId('weight'), '82');
  fireEvent.press(screen.getByTestId('seg-female'));
  fireEvent.press(screen.getByTestId('see-target'));
  const kcal = Number(screen.getByTestId('target-kcal').props.children[0].replace(/,/g, ''));
  expect(kcal).toBeGreaterThanOrEqual(1200);
  fireEvent.press(screen.getByTestId('start'));
  expect(await screen.findByTestId('kcal-left')).toBeTruthy();
  await waitFor(() => expect(JSON.parse(storage.m.get(KEY)).profile.age).toBe(34));
});

test('log a Tamil meal by typing, add all, and see it on Today', async () => {
  const storage = seeded({ prefs: { lang: 'ta', veg: false, theme: 'dark' } });
  render(<App storeFactory={boot(storage)} now={NOW} />);
  fireEvent.press(await screen.findByTestId('tab-log'));
  fireEvent.changeText(screen.getByTestId('say'), 'ரெண்டு இட்லி, ஒரு கிண்ணம் சாம்பார்');
  fireEvent.press(screen.getByTestId('read'));
  expect(screen.getByText('கிடைத்தவை')).toBeTruthy();
  fireEvent.press(screen.getByTestId('add-all'));
  expect((await screen.findByTestId('date-label')).props.children).toBe('இன்று');
  expect(screen.getAllByText('இட்லி').length).toBeGreaterThan(0);
  const saved = JSON.parse(storage.m.get(KEY));
  expect(saved.entries.map((e) => e.foodId)).toEqual(['idli', 'sambar']);
  expect(saved.entries.every((e) => e.meal === 'breakfast' && e.date === '2026-12-12')).toBe(true);
});

test('search, portion picker and delete with undo', async () => {
  const storage = seeded();
  render(<App storeFactory={boot(storage)} now={NOW} />);
  fireEvent.press(await screen.findByTestId('tab-log'));
  fireEvent.changeText(screen.getByTestId('search'), 'chapathi');
  fireEvent.press(screen.getByTestId('food-roti'));
  fireEvent.press(screen.getByTestId('plus'));
  expect(screen.getByTestId('qty').props.children).toBe(1.5);
  fireEvent.press(screen.getByTestId('add'));
  expect(await screen.findByText('Roti / chapati')).toBeTruthy();
  fireEvent.press(screen.getByTestId('del'));
  expect(screen.queryByText('Roti / chapati')).toBeNull();
  fireEvent.press(screen.getByText('Undo'));
  expect(screen.getByText('Roti / chapati')).toBeTruthy();
});

test('hostile custom food is shown as plain text and bad numbers are refused', async () => {
  const storage = seeded();
  render(<App storeFactory={boot(storage)} now={NOW} />);
  fireEvent.press(await screen.findByTestId('tab-log'));
  fireEvent.press(screen.getByTestId('custom'));
  fireEvent.changeText(screen.getByTestId('c-name'), '<b>x</b> 🍛');
  fireEvent.changeText(screen.getByTestId('c-kcal'), '999');
  fireEvent.changeText(screen.getByTestId('c-grams'), '200');
  fireEvent.press(screen.getByTestId('c-add'));
  expect(screen.getByText('Check the name, kcal (0 to 900) and grams.')).toBeTruthy();
  fireEvent.changeText(screen.getByTestId('c-kcal'), '210');
  fireEvent.press(screen.getByTestId('c-add'));
  expect(await screen.findByText('bx/b 🍛')).toBeTruthy(); // < and > are stripped by makeEntry, the rest is plain text
});

test('settings: India price, one trial only, language switch to Tamil, weight validation', async () => {
  const storage = seeded();
  render(<App storeFactory={boot(storage)} now={NOW} />);
  fireEvent.press(await screen.findByTestId('tab-settings'));
  expect(screen.getByText('₹149')).toBeTruthy();
  fireEvent.press(screen.getByTestId('trial'));
  expect(screen.getByTestId('plan').props.children.join('')).toMatch(/7 days left/);
  expect(screen.queryByTestId('trial')).toBeNull();
  fireEvent.press(screen.getByTestId('seg-ta'));
  expect(screen.getAllByText('அமைப்புகள்').length).toBe(2); // heading + tab
  fireEvent.press(screen.getByTestId('tab-progress'));
  fireEvent.changeText(screen.getByTestId('kg'), '999');
  fireEvent.press(screen.getByTestId('add-weight'));
  expect(screen.getByText('Enter weight in kg, 30 to 250.')).toBeTruthy(); // Tamil falls back to English for this line
  fireEvent.changeText(screen.getByTestId('kg'), '69.4');
  fireEvent.press(screen.getByTestId('add-weight'));
  expect(screen.getByText('69.4 kg')).toBeTruthy();
});

test('a damaged saved file does not crash the app', async () => {
  render(<App storeFactory={boot(memStorage({ [KEY]: '{"profile":{"age":"<script>"},"entries":"lots"' }))} now={NOW} />);
  expect(await screen.findByTestId('see-target')).toBeTruthy();
});

test('storage that throws still opens the app (memory only)', async () => {
  const bad = { getItem: async () => { throw new Error('disk'); }, setItem: async () => { throw new Error('disk'); }, removeItem: async () => {} };
  const b = await openStore(bad);
  expect(b.persistent).toBe(false);
  expect(b.store.load().entries).toEqual([]);
});

test('theme colours match the Kalpa tokens file', () => {
  const css = readFileSync(path.join(__dirname, '../../vendor/tokens.css'), 'utf8');
  const light = css.split('}')[0];
  for (const [k, v] of [['bg', 'bg'], ['panel', 'panel'], ['fg', 'fg'], ['accent', 'accent'], ['flame', 'flame'], ['world', 'l2']]) {
    expect(light).toContain(`--${v}:${COLORS.light[k]}`);
  }
});
