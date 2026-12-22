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

test('wrong file, empty pick and huge photos go through fileProblem / imageProblem and show in the alert line (security review 22 Dec 2026, row 7)', () => {
  const fn = app.slice(app.indexOf('async function loadFile'), app.indexOf('function showErr'));
  assert.match(fn, /const bad = fileProblem\(file\);\s*if \(bad\) return showErr\(bad\.msg\);/);
  assert.match(fn, /try \{\s*bmp = await createImageBitmap/);
  assert.match(fn, /imageProblem\(\{ w: bmp\.width, h: bmp\.height \}\)/);
  assert.ok(fn.indexOf('imageProblem') < fn.indexOf('state.src = bmp'), 'a refused photo never replaces the one being edited');
});

test('every save ends with a "Saved <file>" line or a plain failure line, never silence (enhance review 18 Dec 2026, item 3)', () => {
  assert.match(html, /id="saveMsg"[^>]*role="status"[^>]*aria-live="polite"/);
  const once = app.slice(app.indexOf('async function once'), app.indexOf('const jpg ='));
  assert.match(once, /saveNote\(`Saved \$\{name\}\. Find it in your Downloads or Files\./);
  assert.match(once, /catch \{\s*saveNote\([^)]*, true\)/, 'a failed save shows an error line instead of an uncaught rejection');
  assert.match(once, /finally \{ saving = false;/);
  assert.match(app, /if \(!b\) throw new Error\('no-jpeg'\)/, 'toBlob(null) (phone out of memory) is an error, not a crash on blob.size');
  assert.equal(app.match(/await toBlob\(/g).length, 1, 'all saves go through jpg()');
  const bodies = { savePhoto: app.slice(app.indexOf('async function savePhoto'), app.indexOf('async function saveSheet')),
    saveSheet: app.slice(app.indexOf('async function saveSheet'), app.indexOf('// ---------- wire up')) };
  for (const [f, body] of Object.entries(bodies)) assert.match(body, /return name;\s*\}\s*$/, `${f} returns the file name for the Saved line`);
});
