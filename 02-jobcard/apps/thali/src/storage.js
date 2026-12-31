// Device-only storage (DPDP: no data leaves the phone unless the user taps an AI helper).
// localStorage can throw (private mode, quota, disabled storage), so every call is wrapped and falls back
// to memory for the session. Data is validated on load so a damaged or hand-edited copy can't break the app.
import { MEALS, OIL } from './log.js';
import { BY_ID } from './foods.js';

const KEY = 'kalpa-thali-v1';
export const SCHEMA = 1;
const MAX_ENTRIES = 20000;   // ~10 years of daily logging; old entries are trimmed first
const MAX_WEIGHTS = 4000;

export function emptyState() {
  return { schema: SCHEMA, profile: null, entries: [], weights: [], glp1: [], plan: {}, prefs: { lang: 'en', veg: false, theme: 'auto' }, recent: [] };
}

export function makeStore(backend) {
  const mem = new Map();
  let ok = true;
  return {
    load() {
      let raw = mem.get(KEY);
      if (raw == null) { try { raw = backend?.getItem(KEY) ?? null; } catch { ok = false; raw = null; } }
      if (!raw) return emptyState();
      try { return sanitize(JSON.parse(raw)); } catch { return emptyState(); }
    },
    save(state) {
      const s = JSON.stringify(sanitize(state));
      mem.set(KEY, s);
      try { backend?.setItem(KEY, s); return true; } catch { ok = false; return false; }
    },
    clear() { mem.delete(KEY); try { backend?.removeItem(KEY); } catch { ok = false; } },
    get persistent() { return ok && !!backend; },
  };
}

export function browserBackend() { try { return globalThis.localStorage || null; } catch { return null; } }

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const str = (v, n) => String(v ?? '').replace(/[\u0000-\u001f<>]/g, '').slice(0, n);
const num = (v, lo, hi) => { const n = Number(v); return Number.isFinite(n) && n >= lo && n <= hi ? n : null; };

/** Keep only well-formed data. Used on load, on save and on import of a backup file. */
export function sanitize(input) {
  const s = emptyState();
  if (!input || typeof input !== 'object') return s;
  const prefs = input.prefs || {};
  s.prefs = { lang: ['en', 'te', 'hi', 'ta'].includes(prefs.lang) ? prefs.lang : 'en', veg: !!prefs.veg,
    theme: ['auto', 'light', 'dark'].includes(prefs.theme) ? prefs.theme : 'auto', vrat: !!prefs.vrat };
  if (input.profile && typeof input.profile === 'object') {
    const p = input.profile;
    const age = num(p.age, 13, 100), h = num(p.heightCm, 120, 230), w = num(p.weightKg, 30, 250);
    if (age && h && w && ['male', 'female'].includes(p.sex)) {
      s.profile = { age, heightCm: h, weightKg: w, sex: p.sex, activity: ['sedentary', 'light', 'moderate', 'active'].includes(p.activity) ? p.activity : 'light',
        goal: ['lose', 'maintain', 'gain'].includes(p.goal) ? p.goal : 'maintain', pregnant: !!p.pregnant && p.sex === 'female', glp1: !!p.glp1 };
    }
  }
  const entries = Array.isArray(input.entries) ? input.entries : [];
  for (const e of entries.slice(-MAX_ENTRIES)) {
    if (!e || !DATE.test(e.date) || !MEALS.includes(e.meal)) continue;
    const qty = num(e.qty, 0.01, 50);
    const base = { id: str(e.id, 40) || Math.random().toString(36).slice(2), date: e.date, meal: e.meal, qty: qty ?? 1,
      oil: e.oil in OIL ? e.oil : 'home', source: ['manual', 'voice', 'ai', 'photo', 'chat', 'custom'].includes(e.source) ? e.source : 'manual', at: str(e.at, 30) };
    if (e.foodId && BY_ID.has(e.foodId)) {
      const f = BY_ID.get(e.foodId);
      s.entries.push({ ...base, foodId: e.foodId, unit: f.units[e.unit] ? e.unit : f.unit });
    } else if (e.per100 && e.name) {
      const p = e.per100;
      const per100 = { kcal: num(p.kcal, 0, 900), p: num(p.p, 0, 100), c: num(p.c, 0, 100), f: num(p.f, 0, 100), fib: num(p.fib, 0, 100) ?? 0 };
      const grams = num(e.grams, 0.1, 3000);
      if (Object.values(per100).some((v) => v === null) || !grams) continue;
      s.entries.push({ ...base, name: str(e.name, 60), per100, grams, unit: 'g' });
    }
  }
  for (const w of (Array.isArray(input.weights) ? input.weights : []).slice(-MAX_WEIGHTS)) {
    const kg = num(w?.kg, 30, 250);
    if (kg && DATE.test(w.date)) s.weights.push({ date: w.date, kg });
  }
  for (const g of (Array.isArray(input.glp1) ? input.glp1 : []).slice(-MAX_WEIGHTS)) {
    if (!g || !DATE.test(g.date)) continue;
    s.glp1.push({ date: g.date, dose: str(g.dose, 30), med: str(g.med, 40), effects: (Array.isArray(g.effects) ? g.effects : []).map((x) => str(x, 20)).slice(0, 8), note: str(g.note, 200) });
  }
  const plan = input.plan || {};
  s.plan = {};
  if (plan.trialStart && !Number.isNaN(Date.parse(plan.trialStart))) s.plan.trialStart = str(plan.trialStart, 30);
  // proUntil is never trusted from a backup file: only a verified payment can set it (see README "Payments").
  s.recent = (Array.isArray(input.recent) ? input.recent : []).filter((id) => BY_ID.has(id)).slice(0, 12);
  return s;
}

/** Backup file text (Settings → Save a copy). */
export function exportJson(state, now = new Date()) {
  return JSON.stringify({ app: 'kalpa-thali', exported: now.toISOString(), ...sanitize(state) }, null, 1);
}

/** Read a backup file. Throws on anything that isn't ours. */
export function importJson(text) {
  if (typeof text !== 'string' || text.length > 5_000_000) throw new Error('too_big');
  const obj = JSON.parse(text);
  if (!obj || obj.app !== 'kalpa-thali') throw new Error('not_ours');
  return sanitize(obj);
}
