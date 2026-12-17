// The Netlify function behind POST /api/xray-intake (audit 17 Dec 2026, Fix 1). Run: cd 06-finops/src/api && node --test
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import fn, { intake, config, CLOSED } from '../../site/functions/xray-intake.mjs';

const form = () => { const f = new FormData();
  for (const [k, v] of Object.entries({ company: 'Acme', email: 'ops@acme.in', consent: 'yes' })) f.set(k, v);
  f.set('file', new File(['model,input_tokens\ngpt-4o,5\n'], 'u.csv')); return f; };
const req = () => new Request('https://lp.test/api/xray-intake', { method: 'POST', body: form() });

test('the function answers the form path', () => {
  assert.equal(config.path, '/api/xray-intake');
  assert.equal(typeof fn, 'function');
  const html = readFileSync(new URL('../../design/landing.html', import.meta.url), 'utf8');
  assert.match(html, /data-endpoint="\/api\/xray-intake"/, 'the form posts where the function listens');
  const toml = readFileSync(new URL('../../site/netlify.toml', import.meta.url), 'utf8');
  assert.match(toml, /directory = "functions"/); assert.match(toml, /publish = "_dist"/);
});

test('switched off until Akhil sets the secrets and XRAY_INTAKE_ON=yes: 503, nothing stored', async () => {
  let made = 0;
  const makeStore = () => { made++; return { save: async () => 'x' }; };
  for (const env of [{}, { XRAY_INTAKE_ON: 'yes' }, { SUPABASE_URL: 'https://p.supabase.co', SUPABASE_SERVICE_ROLE_KEY: 'k' },
    { XRAY_INTAKE_ON: 'no', SUPABASE_URL: 'https://p.supabase.co', SUPABASE_SERVICE_ROLE_KEY: 'k' }]) {
    const r = await intake(req(), { env, makeStore });
    assert.equal(r.status, 503);
    assert.deepEqual(await r.json(), { error: CLOSED, closed: true });
  }
  assert.equal(made, 0, 'no store is made while off');
});

test('switched on: the upload reaches the store, keyed on the platform ip', async () => {
  const rows = [];
  const makeStore = () => ({ save: async (r) => { rows.push(r); return 'id-1'; } });
  const env = { XRAY_INTAKE_ON: 'yes', SUPABASE_URL: 'https://p.supabase.co', SUPABASE_SERVICE_ROLE_KEY: 'k' };
  const r = await intake(req(), { env, makeStore, ip: '3.3.3.3' });
  assert.equal(r.status, 202);
  assert.equal(rows[0].company, 'Acme');
});
