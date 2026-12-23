// errors.js: one small report per browser error, at most 3, no query string, no photo data. node --test test/errors.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

function load() {
  const handlers = {}, posts = [];
  const ctx = { addEventListener: (t, f) => { handlers[t] = f; }, JSON, String,
    fetch: (u, o) => { posts.push({ u, body: JSON.parse(o.body), keepalive: o.keepalive }); return Promise.resolve(); } };
  vm.runInNewContext(readFileSync(new URL('../errors.js', import.meta.url), 'utf8'), ctx);
  return { handlers, posts };
}

test('an error sends kind, message, file name and line only, to /api/chat', () => {
  const { handlers, posts } = load();
  handlers.error({ message: 'boom', filename: 'https://kalpalabs.dpdns.org/apps/photo/app.js?v=3#x', lineno: 12, colno: 4 });
  assert.equal(posts.length, 1);
  assert.equal(posts[0].u, '/api/chat');
  assert.deepEqual(posts[0].body, { type: 'client_error', app: 'photo', kind: 'error', msg: 'boom', file: 'app.js', line: 12, col: 4 });
  assert.equal(posts[0].keepalive, true);
});

test('a rejection is reported; long messages are cut; at most 3 reports a visit', () => {
  const { handlers, posts } = load();
  handlers.unhandledrejection({ reason: { message: 'x'.repeat(900) } });
  assert.equal(posts[0].body.kind, 'rejection'); assert.equal(posts[0].body.msg.length, 300);
  for (let i = 0; i < 5; i++) handlers.error({ message: 'e' + i, filename: '', lineno: 1, colno: 1 });
  assert.equal(posts.length, 3);
});

test('the page loads errors.js before the app and the offline shell caches it', () => {
  const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.ok(html.indexOf('src="errors.js"') > 0 && html.indexOf('src="errors.js"') < html.indexOf('src="app.js"'));
  assert.match(readFileSync(new URL('../sw.js', import.meta.url), 'utf8'), /'errors\.js'/);
});
