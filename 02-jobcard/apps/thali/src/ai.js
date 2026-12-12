// Browser side of the AI helper (/api/parse, netlify/functions/parse.mjs). Every failure is caught and
// returns { ok:false }, so the app keeps working offline with the rule-based parser (engineering check 113).
import { bestFood } from './search.js';

const ENDPOINT = '/api/parse';
const MAX_IMAGE = 1_400_000; // data-URL characters (~1 MB JPEG); the server caps at the same size

export async function askAi({ text, image, lang }, fetchImpl = globalThis.fetch) {
  const body = {};
  if (text) body.text = String(text).slice(0, 300);
  if (image) { if (image.length > MAX_IMAGE) return { ok: false, error: 'too_big' }; body.image = image; }
  body.lang = ['en', 'te', 'hi', 'ta'].includes(lang) ? lang : 'en';
  try {
    const r = await fetchImpl(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body), signal: AbortSignal.timeout(25000) });
    if (!r.ok) return { ok: false, error: r.status === 429 ? 'rate' : 'server' };
    const data = await r.json();
    return { ok: true, items: toItems(data.items) };
  } catch {
    return { ok: false, error: 'network' };
  }
}

/** AI items -> our food when we have it (our values win), else a custom item with the AI's estimate. */
export function toItems(list) {
  if (!Array.isArray(list)) return [];
  const out = [];
  for (const it of list.slice(0, 12)) {
    const name = String(it?.name || '').replace(/[\u0000-\u001f<>]/g, '').slice(0, 60).trim();
    const grams = Number(it?.grams);
    if (!name || !Number.isFinite(grams) || grams <= 0 || grams > 3000) continue;
    const food = bestFood(name, { strict: true });
    if (food) { out.push({ foodId: food.id, qty: Math.round(grams), unit: 'g', phrase: name, ai: true }); continue; }
    const kcal = Number(it.kcal), p = Number(it.protein), c = Number(it.carbs), f = Number(it.fat);
    if (![kcal, p, c, f].every((n) => Number.isFinite(n) && n >= 0) || kcal > 3000) continue;
    const k = 100 / grams;
    out.push({ name, grams: Math.round(grams), per100: { kcal: Math.round(kcal * k), p: r1(p * k), c: r1(c * k), f: r1(f * k), fib: 0 }, phrase: name, ai: true });
  }
  return out;
}

function r1(n) { return Math.round(n * 10) / 10; }
