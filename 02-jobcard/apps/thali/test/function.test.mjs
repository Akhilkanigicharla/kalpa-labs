// /api/parse function: method, origin, size, rate limit, validation, failover, output cleaning. No network: fetch is mocked.
import test from 'node:test';
import assert from 'node:assert/strict';
import { handle, validateBody, cleanItems, rateLimited } from '../netlify/functions/parse.mjs';

const req = (body, { method = 'POST', origin = 'https://thali.example', type = 'application/json' } = {}) =>
  new Request('https://thali.example/api/parse', { method, headers: { 'content-type': type, origin }, body: method === 'POST' ? (typeof body === 'string' ? body : JSON.stringify(body)) : undefined });
const env = { OPENROUTER_API_KEY: 'test-key', ALLOWED_ORIGINS: 'https://thali.example', AI_MODELS: 'm1,m2' };
const reply = (content, status = 200) => async () => new Response(JSON.stringify({ choices: [{ message: { content } }] }), { status });
let ipn = 0; const ip = () => `10.0.0.${++ipn}`;

test('rejects wrong method, origin, content type, bad JSON and empty body', async () => {
  assert.equal((await handle(req(null, { method: 'GET' }), env, reply('{}'), ip())).status, 405);
  assert.equal((await handle(req({ text: 'idli' }, { origin: 'https://evil.example' }), env, reply('{}'), ip())).status, 403);
  assert.equal((await handle(req('x', { type: 'text/plain' }), env, reply('{}'), ip())).status, 415);
  assert.equal((await handle(req('{not json'), env, reply('{}'), ip())).status, 400);
  assert.equal((await handle(req({}), env, reply('{}'), ip())).status, 400);
  assert.equal((await handle(req({ image: 'data:text/html;base64,PHNjcmlwdD4=' }), env, reply('{}'), ip())).status, 400);
});

test('no key configured: 503 with empty items, app falls back', async () => {
  const r = await handle(req({ text: 'idli' }), { ALLOWED_ORIGINS: env.ALLOWED_ORIGINS }, reply('{}'), ip());
  assert.equal(r.status, 503); assert.deepEqual((await r.json()).items, []);
});

test('first model fails, second answers: failover works and output is cleaned', async () => {
  const calls = [];
  const f = async (url, opts) => {
    const model = JSON.parse(opts.body).model; calls.push(model);
    assert.ok(opts.signal, 'every model call has a timeout');
    assert.match(JSON.parse(opts.body).messages[0].content, /DATA/);
    if (model === 'm1') return new Response('busy', { status: 503 });
    return reply('Sure! {"items":[{"name":"Idli","grams":80,"kcal":104,"protein":3.2,"carbs":21.6,"fat":0.4},{"name":"<x>","grams":-1}]}')();
  };
  const r = await handle(req({ text: 'rendu idli' }), env, f, ip());
  assert.equal(r.status, 200);
  assert.deepEqual(calls, ['m1', 'm2']);
  const data = await r.json();
  assert.deepEqual(data.items, [{ name: 'Idli', grams: 80, kcal: 104, protein: 3.2, carbs: 21.6, fat: 0.4 }]);
  assert.equal(r.headers.get('cache-control'), 'no-store');
});

test('all models fail: 200 with fallback flag, never a crash', async () => {
  const r = await handle(req({ text: 'idli' }), env, async () => { throw new Error('timeout'); }, ip());
  assert.equal(r.status, 200); assert.equal((await r.json()).fallback, true);
});

test('rate limit: 9th request in a minute from one IP gets 429', () => {
  const now = 1_000_000;
  for (let i = 0; i < 8; i++) assert.equal(rateLimited('1.2.3.4', now + i), false);
  assert.equal(rateLimited('1.2.3.4', now + 9), true);
  assert.equal(rateLimited('1.2.3.4', now + 61_000), false);
});

test('validation caps text and rejects oversize images; cleaning drops impossible values', () => {
  assert.equal(validateBody({ text: 'a'.repeat(5000) }).text.length, 300);
  assert.equal(validateBody({ image: 'data:image/jpeg;base64,' + 'A'.repeat(1_600_000) }).ok, false);
  assert.equal(validateBody({ text: '2 idli', lang: 'ta' }).lang, 'ta');
  assert.equal(validateBody({ text: '2 idli', lang: 'xx' }).lang, 'en');
  assert.equal(validateBody([]).ok, false);
  assert.equal(cleanItems('no json here'), null);
  assert.deepEqual(cleanItems({ items: [{ name: 'oil', grams: 10, kcal: 500, protein: 0, carbs: 0, fat: 10 }] }), [], 'denser than oil is impossible');
  assert.equal(cleanItems({ items: Array(40).fill({ name: 'x', grams: 1, kcal: 1, protein: 0, carbs: 0, fat: 0 }) }).length, 12);
});
