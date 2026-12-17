// Wiring checks for app.js / index.html that need no browser (the browser tap sweep runs in CI: .github/workflows/apps-taps.yml).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const app = readFileSync(new URL('../app.js', import.meta.url), 'utf8');
const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const css = readFileSync(new URL('../styles.css', import.meta.url), 'utf8');

test('photo rules that fail to load show a message and a Retry button, not a blank picker (audit UX 20)', () => {
  const fn = app.slice(app.indexOf('async function loadSpecs'), app.indexOf('const esc ='));
  assert.match(fn, /try \{/); assert.match(fn, /catch/); assert.match(fn, /res\.ok/);
  assert.match(fn, /\$\('specErr'\)\.hidden = false/);
  assert.match(html, /id="specErr"[^>]*role="alert"[^>]*hidden/); assert.match(html, /id="specRetry"/);
  assert.match(app, /\$\('specRetry'\)\.addEventListener\('click', loadSpecs\)/);
});

test('paid only on the server\'s word; the app never trusts localStorage alone (audit engineering 6)', () => {
  assert.doesNotMatch(app, /readUnlock/);
  assert.match(app, /checkUnlock\(store\)/);
  assert.match(app, /if \(pay\.paid\) return c;/);
  assert.match(app, /await payCheck/, 'a save waits for the unlock check');
});

test('payment-complete moment, restore box and one save at a time are wired', () => {
  assert.match(html, /id="payDone"[^>]*hidden/); assert.match(html, /Payment complete/); assert.match(html, /Save your photo now/);
  assert.match(html, /Paid already\? Restore with your payment ID/); assert.match(html, /id="restoreId"/);
  assert.match(app, /once\(savePhoto\)/); assert.match(app, /once\(saveSheet\)/);
  assert.match(css, /\[hidden\]\{display:none!important\}/, '.btn{display:inline-flex} must not show hidden buttons');
  assert.match(css, /\.foot a\{color:var\(--accent\)\}/);
});
