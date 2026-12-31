// The sync adapter is off and not wired to any project; these tests pin what it would send once Akhil sets it up.
import test from 'node:test';
import assert from 'node:assert/strict';
import { SYNC, ready, pushRequest, pullRequest, mergeEvents, backoff } from '../web/js/sync.js';
import { PRO, isPro, locked } from '../web/js/pro.js';

const CFG = { enabled: true, url: 'https://abcdefgh.supabase.co', anonKey: 'public-anon-key', table: 'study_events' };
const SESSION = { access_token: 'jwt.from.supabase.auth', user_id: '00000000-0000-0000-0000-000000000001' };

test('sync ships turned off, with no project URL or key in the code', () => {
  assert.equal(SYNC.enabled, false);
  assert.equal(SYNC.url, '');
  assert.equal(SYNC.anonKey, '');
  assert.equal(ready().why, 'off');
  assert.throws(() => pushRequest([], SYNC, SESSION));
});

test('only an https *.supabase.co project with a signed-in student can sync', () => {
  assert.equal(ready({ ...CFG, url: 'http://abcdefgh.supabase.co' }, SESSION).why, 'not_set_up');
  assert.equal(ready({ ...CFG, url: 'https://evil.example.com' }, SESSION).why, 'not_set_up');
  assert.equal(ready(CFG, null).why, 'signed_out');
  assert.equal(ready(CFG, SESSION).ok, true);
});

test('push is an idempotent upsert of at most 500 events, tagged with the signed-in user', () => {
  const ev = Array.from({ length: 600 }, (_, i) => ({ id: 'e' + i, kind: 'review', exam: 'ssc-cgl', at: '2026-12-23T04:30:00Z', body: { g: 'good' } }));
  const r = pushRequest(ev, CFG, SESSION);
  assert.match(r.url, /\/rest\/v1\/study_events\?on_conflict=id$/);
  assert.equal(r.init.method, 'POST');
  assert.match(r.init.headers.Prefer, /ignore-duplicates/);
  const rows = JSON.parse(r.init.body);
  assert.equal(rows.length, 500);
  assert.ok(rows.every((x) => x.user_id === SESSION.user_id));
});

test('pull reads newer events in pages of 500, oldest first', () => {
  const r = pullRequest('2026-12-01T00:00:00Z', CFG, SESSION);
  const u = new URL(r.url);
  assert.equal(u.searchParams.get('limit'), '500');
  assert.equal(u.searchParams.get('order'), 'at.asc');
  assert.equal(u.searchParams.get('at'), 'gt.2026-12-01T00:00:00.000Z');
});

test('merging the same events twice keeps one copy; retries back off up to a minute', () => {
  const a = [{ id: '1' }, { id: '2' }];
  assert.deepEqual(mergeEvents(a, [{ id: '2' }, { id: '3' }, { id: '3' }]).map((e) => e.id), ['1', '2', '3']);
  assert.deepEqual([0, 1, 3, 10].map(backoff), [1000, 2000, 8000, 60000]);
});

test('Pro is a placeholder: payments off, nothing locked', () => {
  assert.equal(PRO.enabled, false);
  assert.equal(isPro(), false);
  assert.equal(locked('pro_sync'), false);
});
