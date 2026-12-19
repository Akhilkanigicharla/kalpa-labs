// node --test 03-kits/tracker-app/tests/  Service worker cache names (audit 17 Dec 2026, eng 44): every exam's tracker shares
// one origin, so an update of one exam must delete only that exam's old caches, never another exam's offline copy.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SRC = fs.readFileSync(path.join(__dirname, '..', 'web', 'sw.js'), 'utf8');
const ORIGIN = 'https://kalpalabs.dpdns.org/kits/app/';

function fakeCaches(names) {           // name -> list of request URLs, shared by every worker on the origin
  const store = new Map(Object.entries(names));
  return {
    store,
    keys: async () => [...store.keys()],
    open: async (n) => { if (!store.has(n)) store.set(n, []); const urls = store.get(n);
      return { keys: async () => urls.map((url) => ({ url })), addAll: async (l) => urls.push(...l), put: async (r) => urls.push(r.url || String(r)) }; },
    delete: async (n) => store.delete(n),
  };
}

async function activate(exam, hash, caches) {   // run one built sw.js (as build.py writes it) and fire its activate event
  const code = SRC.replace('__EXAM__', exam).replace('__VERSION__', hash).replace('/*TESTS*/', '');
  const on = {};
  const self = { registration: { scope: ORIGIN + exam + '/' }, location: { origin: 'https://kalpalabs.dpdns.org' },
    addEventListener: (t, f) => { on[t] = f; }, skipWaiting: () => {}, clients: { claim: async () => {} } };
  new Function('self', 'caches', 'fetch', 'URL', 'Response', code)(self, caches, async () => ({}), URL, {});
  let p;
  on.activate({ waitUntil: (x) => { p = x; } });
  await p;
  return 'kalpa-tracker:' + exam + ':' + hash;
}

test('sw: a cache name carries its exam, and the exam id is filled in by the build', () => {
  assert.match(SRC, /const PREFIX = 'kalpa-tracker:__EXAM__:';/);
  assert.match(fs.readFileSync(path.join(__dirname, '..', 'build.py'), 'utf8'), /replace\("__EXAM__", k\["id"\]\)/);
});

test('sw: opening Group 3 keeps Group 2 offline; a new Group 2 build drops only the old Group 2 cache', async () => {
  const c = fakeCaches({
    'kalpa-tracker:tgpsc-group2:aaaaaaaaaaaa': [ORIGIN + 'tgpsc-group2/index.html'],
    'kalpa-tracker:tgpsc-group3:bbbbbbbbbbbb': [ORIGIN + 'tgpsc-group3/index.html'],
    'kalpa-tracker:tgpsc-group3:111111111111': [ORIGIN + 'tgpsc-group3/index.html'],   // Group 3's own older build
    'some-other-cache': [],
  });
  await activate('tgpsc-group3', 'bbbbbbbbbbbb', c);
  assert.deepEqual([...c.store.keys()].sort(), ['kalpa-tracker:tgpsc-group2:aaaaaaaaaaaa', 'kalpa-tracker:tgpsc-group3:bbbbbbbbbbbb', 'some-other-cache']);
  await activate('tgpsc-group2', 'cccccccccccc', c);
  assert.ok(!c.store.has('kalpa-tracker:tgpsc-group2:aaaaaaaaaaaa'));
  assert.ok(c.store.has('kalpa-tracker:tgpsc-group3:bbbbbbbbbbbb'));
});

test('sw: an exam whose id starts like another exam\'s never deletes the other one', async () => {
  const c = fakeCaches({ 'kalpa-tracker:tgpsc-group2-mains:dddddddddddd': [ORIGIN + 'tgpsc-group2-mains/index.html'] });
  await activate('tgpsc-group2', 'eeeeeeeeeeee', c);
  assert.ok(c.store.has('kalpa-tracker:tgpsc-group2-mains:dddddddddddd'));
});

test('sw: an old-style cache (before 17 Dec 2026) is deleted only by the exam whose files it holds', async () => {
  const c = fakeCaches({
    'kalpa-tracker-0123456789ab': [ORIGIN + 'ssc-cgl/index.html', ORIGIN + 'ssc-cgl/app.js'],
    'kalpa-tracker-ba9876543210': [ORIGIN + 'gate-2027-cs/index.html'],
  });
  await activate('ssc-cgl', 'ffffffffffff', c);
  assert.deepEqual([...c.store.keys()].sort(), ['kalpa-tracker-ba9876543210']);
});
