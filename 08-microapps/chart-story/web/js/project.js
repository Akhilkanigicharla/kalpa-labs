// The Chart Story project: data + design + scenes, and the one clock every frame and subtitle reads from
// (DATAREEL 2026: generated data reels drift into subtitle/animation desync, so there is only one timeline here).
import { emptyModel, cleanLabel, LIMITS } from './data.js';
import { STYLES } from './fmt.js';

export const VERSION = 1;
export const CHARTS = ['race', 'line', 'columns', 'cards'];
export const CHART_NAMES = { race: 'Bar chart race', line: 'Line chart', columns: 'Rising columns', cards: 'Number cards' };
export const SCENE_TYPES = ['title', 'chart', 'card'];
export const ASPECTS = { '9:16': [1080, 1920], '1:1': [1080, 1080], '16:9': [1920, 1080] };
export const LANGS = { en: 'English', te: 'తెలుగు', hi: 'हिन्दी' };
export const MAX_TOTAL = 180;   // seconds
export const FREE_SECONDS = 10;
export const TEXT = { title: 120, subtitle: 160, caption: 300, source: 160 };

let seq = 0;
export const newId = () => `s${Date.now().toString(36)}${(seq++).toString(36)}`;

export function defaultProject(model = emptyModel()) {
  return {
    v: VERSION,
    data: model,
    title: '', subtitle: '', source: '',
    style: { chart: 'race', aspect: '9:16', theme: 'light', brand: '', unit: { style: 'indian', prefix: '', suffix: '', decimals: 0 }, top: 10, lang: 'en' },
    scenes: [
      { id: newId(), type: 'title', duration: 3, caption: '' },
      { id: newId(), type: 'chart', duration: 16, caption: '' },
      { id: newId(), type: 'card', duration: 3, caption: '', text: '' },
    ],
  };
}

const str = (v, n) => cleanLabel(v, n);
const num = (v, a, b, d) => (Number.isFinite(Number(v)) ? Math.min(b, Math.max(a, Number(v))) : d);
const HEX = /^#[0-9a-fA-F]{6}$/;

// Anything read back from storage or a file goes through here: unknown keys dropped, text capped, numbers clamped.
// Only own keys are read: a stored or imported object can't slip values in through its prototype (__proto__).
const own = (o, k) => (o && typeof o === 'object' && Object.prototype.hasOwnProperty.call(o, k) ? o[k] : undefined);
const obj = (o, k) => { const v = own(o, k); return v && typeof v === 'object' ? v : {}; };

export function sanitize(pIn) {
  const d = defaultProject();
  if (!pIn || typeof pIn !== 'object') return d;
  const p = { data: own(pIn, 'data'), title: own(pIn, 'title'), subtitle: own(pIn, 'subtitle'), source: own(pIn, 'source'), scenes: own(pIn, 'scenes') };
  const s0 = obj(pIn, 'style'), u0 = obj(s0, 'unit');
  const s = Object.fromEntries(['chart', 'aspect', 'theme', 'brand', 'top', 'lang'].map((k) => [k, own(s0, k)]));
  const u = Object.fromEntries(['style', 'prefix', 'suffix', 'decimals'].map((k) => [k, own(u0, k)]));
  const out = {
    v: VERSION,
    data: sanitizeModel(p.data),
    title: str(p.title, TEXT.title), subtitle: str(p.subtitle, TEXT.subtitle), source: str(p.source, TEXT.source),
    style: {
      chart: CHARTS.includes(s.chart) ? s.chart : 'race',
      aspect: Object.hasOwn(ASPECTS, String(s.aspect)) ? s.aspect : '9:16',
      theme: s.theme === 'dark' ? 'dark' : 'light',
      brand: HEX.test(String(s.brand || '')) ? String(s.brand) : '',
      unit: { style: STYLES.includes(u.style) ? u.style : 'indian', prefix: str(u.prefix, 6), suffix: str(u.suffix, 12), decimals: num(u.decimals, 0, 4, 0) },
      top: num(s.top, 3, 15, 10),
      lang: Object.hasOwn(LANGS, String(s.lang)) ? s.lang : 'en',
    },
    scenes: Array.isArray(p.scenes) ? p.scenes.slice(0, 12).map(sanitizeScene).filter(Boolean) : d.scenes,
  };
  if (!out.scenes.length) out.scenes = d.scenes;
  return out;
}

function sanitizeScene(x) {
  if (!x || typeof x !== 'object' || !SCENE_TYPES.includes(x.type)) return null;
  const sc = { id: /^[a-z0-9]{1,24}$/.test(String(x.id)) ? String(x.id) : newId(), type: x.type,
    duration: num(x.duration, 1, 60, 3), caption: str(x.caption, TEXT.caption) };
  if (x.type === 'card') sc.text = str(x.text, TEXT.title);
  if (x.type === 'chart' && CHARTS.includes(x.chart)) sc.chart = x.chart;
  if (x.type === 'chart' && Number.isInteger(x.period)) sc.period = x.period;
  return sc;
}

export function sanitizeModel(m) {
  const e = emptyModel();
  if (!m || !Array.isArray(m.names) || !Array.isArray(m.periods) || !Array.isArray(m.values)) return e;
  e.names = m.names.slice(0, LIMITS.names).map((n) => str(n, LIMITS.label));
  e.periods = m.periods.slice(0, LIMITS.periods).map((n) => str(n, 24));
  e.values = e.names.map((_, i) => e.periods.map((_, j) => {
    const v = m.values[i] && m.values[i][j];
    return typeof v === 'number' && Number.isFinite(v) ? v : null;
  }));
  e.valueLabel = str(m.valueLabel, 60);
  return e;
}

// Scenes on the clock: [{ scene, start, end }] and the total, capped at MAX_TOTAL seconds.
export function timeline(p) {
  let t = 0;
  const parts = [];
  for (const sc of p.scenes) {
    if (t >= MAX_TOTAL) break;
    const d = Math.min(sc.duration, MAX_TOTAL - t);
    parts.push({ scene: sc, start: t, end: t + d });
    t += d;
  }
  return { parts, total: t };
}

export function sceneAt(tl, t) {
  if (!tl.parts.length) return null;
  const x = Math.min(Math.max(0, t), tl.total - 1e-6);
  const part = tl.parts.find((q) => x >= q.start && x < q.end) || tl.parts[tl.parts.length - 1];
  return { ...part, local: x - part.start, duration: part.end - part.start };
}

// Word-by-word subtitles: words appear across the first 70% of the scene, then the line stays.
export function captionWords(caption, local, duration) {
  const words = String(caption || '').split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const span = Math.max(0.3, duration * 0.7);
  const shown = Math.min(words.length, Math.floor((local / span) * words.length) + 1);
  return words.slice(0, Math.max(0, shown));
}

// Export length for the tier: the free tier stops at FREE_SECONDS.
export const exportSeconds = (tl, pro) => (pro ? tl.total : Math.min(tl.total, FREE_SECONDS));

export function moveScene(p, id, dir) {
  const i = p.scenes.findIndex((s) => s.id === id), j = i + dir;
  if (i < 0 || j < 0 || j >= p.scenes.length) return p;
  const scenes = [...p.scenes];
  [scenes[i], scenes[j]] = [scenes[j], scenes[i]];
  return { ...p, scenes };
}

// Words that came with the example. They belong to its numbers, so they leave with them: a team's scores must never go out
// under "The world's biggest economies". What the customer typed stays.
export const EXAMPLE = { title: "The world's biggest economies, 2000-2024", captions: ['Thirty years of the world economy', 'Watch who climbs and who slips'] };
export const periodTitle = (m) => [...new Set([m.periods[0], m.periods[m.periods.length - 1]])].filter(Boolean).join(' - ').slice(0, TEXT.title);

// p with new numbers m. A title we wrote (the example's, a ready-made table's in `ours`, or the years) becomes `title`.
export function withData(p, m, { title = periodTitle(m), ours = [] } = {}) {
  const wrote = !p.title || [EXAMPLE.title, periodTitle(p.data), ...ours].includes(p.title);
  // A scene's chosen year (`period`) was a place in the old numbers, so it goes with them.
  return { ...p, data: m, title: wrote ? title : p.title,
    scenes: p.scenes.map(({ period, ...s }) => (EXAMPLE.captions.includes(s.caption) ? { ...s, caption: '' } : s)) };
}

// p after an edit in the grid: a title made of the years follows them, everything else stays.
export const editData = (p, m) => ({ ...p, data: m, title: p.title && p.title === periodTitle(p.data) ? periodTitle(m) : p.title });
