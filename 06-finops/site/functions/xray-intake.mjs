// A203 (audit 17 Dec 2026, Fix 1): the Netlify function behind the landing page's X-ray form, POST /api/xray-intake.
// Built switched OFF: it answers 503 "opens soon" (nothing read, nothing kept) until Akhil sets, in Netlify > Site
// configuration > Environment variables: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY (secret) and XRAY_INTAKE_ON=yes.
// Deploy from 06-finops/site (netlify.toml there points publish at _dist and functions here). Rule 9: only on his "go".
import { handleIntake } from '../../src/api/intake.js';
import { supabaseStore } from '../../src/api/supabase-store.js';

export const CLOSED = 'The free X-ray opens soon. Nothing was sent or kept. Write to us at the email below and we will tell you when it opens.';

let store;  // one store per warm copy (it caches nothing personal)

export async function intake(req, { env = process.env, ip, makeStore = supabaseStore } = {}) {
  const url = (env.SUPABASE_URL || '').trim(), key = (env.SUPABASE_SERVICE_ROLE_KEY || '').trim();
  if (env.XRAY_INTAKE_ON !== 'yes' || !url || !key) {
    return new Response(JSON.stringify({ error: CLOSED, closed: true }), { status: 503,
      headers: { 'content-type': 'application/json', 'cache-control': 'no-store', 'retry-after': '86400' } });
  }
  store = store || makeStore({ url, serviceKey: key });
  return handleIntake(req, store, { ip });
}

export default async (req, context) => intake(req, { ip: context && context.ip });
export const config = { path: '/api/xray-intake' };
