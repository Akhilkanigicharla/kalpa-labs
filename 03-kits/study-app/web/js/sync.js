// Optional sync between phones (TrackyyIO's top complaint is "no sync"). OFF: no project, URL or key exists yet, and the
// app works fully without it. When Akhil creates the Supabase project (README "Sync: what Akhil creates"), set
// SYNC.enabled, url and anonKey at build time and add the URL to connect-src in the CSP. The anon key is public by design;
// row level security (auth.uid() = user_id) is what protects each student's rows.
// Data model: an append-only list of events per user (reviews + whole-plan snapshots), merged by id on every device.
export const SYNC = Object.freeze({ enabled: false, url: '', anonKey: '', table: 'study_events' });

const HTTPS = /^https:\/\/[a-z0-9-]+\.supabase\.co$/;

export function ready(cfg = SYNC, session = null) {
  if (!cfg.enabled) return { ok: false, why: 'off' };
  if (!HTTPS.test(cfg.url) || !cfg.anonKey) return { ok: false, why: 'not_set_up' };
  if (!session || typeof session.access_token !== 'string' || !session.user_id) return { ok: false, why: 'signed_out' };
  return { ok: true };
}

// One request that uploads events (upsert on id, so a retry never duplicates). Returns { url, init } or throws.
export function pushRequest(events, cfg, session) {
  const r = ready(cfg, session);
  if (!r.ok) throw new Error('sync ' + r.why);
  const rows = events.slice(0, 500).map((e) => ({ id: String(e.id).slice(0, 64), user_id: session.user_id, kind: String(e.kind).slice(0, 16),
    exam: String(e.exam || '').slice(0, 40), at: e.at, body: e.body }));
  return {
    url: `${cfg.url}/rest/v1/${cfg.table}?on_conflict=id`,
    init: { method: 'POST', headers: headers(cfg, session, { Prefer: 'resolution=ignore-duplicates,return=minimal' }), body: JSON.stringify(rows) },
  };
}

// Events newer than `since` (ISO time), oldest first, 500 a page (no unbounded reads).
export function pullRequest(since, cfg, session) {
  const r = ready(cfg, session);
  if (!r.ok) throw new Error('sync ' + r.why);
  const q = new URLSearchParams({ select: 'id,kind,exam,at,body', order: 'at.asc', limit: '500' });
  if (since) q.set('at', 'gt.' + new Date(since).toISOString());
  return { url: `${cfg.url}/rest/v1/${cfg.table}?${q}`, init: { method: 'GET', headers: headers(cfg, session) } };
}

function headers(cfg, session, more = {}) {
  return { apikey: cfg.anonKey, Authorization: 'Bearer ' + session.access_token, 'Content-Type': 'application/json', ...more };
}

// Merge pulled events into a local list by id (idempotent: the same event twice is kept once).
export function mergeEvents(local, incoming) {
  const seen = new Set(local.map((e) => e.id));
  return local.concat(incoming.filter((e) => e && e.id && !seen.has(e.id) && seen.add(e.id)));
}

// With backoff: 1 s, 2 s, 4 s ... capped at 60 s, so a bad signal never hammers the server.
export const backoff = (attempt) => Math.min(60000, 1000 * 2 ** Math.max(0, attempt | 0));
