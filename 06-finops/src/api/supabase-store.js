// Supabase store for ingest.js, over PostgREST. Needs SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY
// as secrets (Akhil sets them in the Supabase/Netlify dashboard; never in the repo).
export function supabaseStore({ url, serviceKey, fetchFn = fetch, cacheMs = 60_000 }) {
  if (!url || !serviceKey) throw new Error('SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set');
  const base = url.replace(/\/$/, '') + '/rest/v1';
  const headers = { apikey: serviceKey, authorization: `Bearer ${serviceKey}`, 'content-type': 'application/json' };
  const cache = new Map();   // key hash -> {tenant, until}; short so a revoked key stops within a minute
  return {
    async tenantForKeyHash(hex) {
      if (!/^[0-9a-f]{64}$/.test(hex)) return null;
      const hit = cache.get(hex);
      if (hit && hit.until > Date.now()) return hit.tenant;
      const r = await fetchFn(`${base}/api_key?select=tenant_id&key_hash=eq.${hex}&revoked_at=is.null&limit=1`, { headers, signal: AbortSignal.timeout(5000) });
      if (!r.ok) throw new Error(`key lookup ${r.status}`);
      const tenant = (await r.json())[0]?.tenant_id ?? null;
      cache.set(hex, { tenant, until: Date.now() + cacheMs });
      return tenant;
    },
    async insertEvents(rows) {
      // event_id is unique per tenant: a client's retry of the same events is ignored, never counted twice
      const r = await fetchFn(`${base}/usage_event?on_conflict=tenant_id,event_id`, {
        method: 'POST', headers: { ...headers, prefer: 'resolution=ignore-duplicates,return=minimal' }, body: JSON.stringify(rows),
        signal: AbortSignal.timeout(8000) });
      if (!r.ok) throw new Error(`insert ${r.status}`);
    },
    // A203 intake.js: one X-ray upload; returns the row id. `text` goes to export_text. The same file from the same
    // email (a retry after a lost reply) is kept once: (email, sha256) is unique, the second insert is ignored and the
    // first row's id comes back (audit 17 Dec 2026).
    async save({ text, ...row }) {
      const r = await fetchFn(`${base}/xray_intake?on_conflict=email,sha256&select=id`, {
        method: 'POST', headers: { ...headers, prefer: 'resolution=ignore-duplicates,return=representation' },
        body: JSON.stringify({ ...row, export_text: text }), signal: AbortSignal.timeout(8000) });
      if (!r.ok) throw new Error(`intake ${r.status}`);
      const made = (await r.json())[0];
      if (made) return made.id;
      const email = String(row.email || '').trim().toLowerCase();  // intake.js stores it this way; look it up the same way
      const q = `email=eq.${encodeURIComponent(email)}&sha256=eq.${encodeURIComponent(row.sha256)}`;
      const old = await fetchFn(`${base}/xray_intake?select=id&${q}&limit=1`, { headers, signal: AbortSignal.timeout(5000) });
      if (!old.ok) throw new Error(`intake lookup ${old.status}`);
      const id = (await old.json())[0]?.id;
      if (!id) throw new Error('intake lookup empty');
      return id;
    },
  };
}
