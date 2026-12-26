// Wiring checks for app.js / index.html that need no browser (the browser tap sweep runs in CI: .github/workflows/apps-taps.yml).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

// app.js plus the modules split out of it (pay-ui.mjs, ui-util.mjs), read as one, so the wiring checks still see every line.
const app = ['../app.js', '../ui-util.mjs', '../pay-ui.mjs'].map(f => readFileSync(new URL(f, import.meta.url), 'utf8')).join('\n');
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
  assert.match(app, /await waitPay\(\)/, 'a save waits for the unlock check');
  assert.match(app, /export const waitPay = \(\) => payCheck;/);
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
  assert.ok(fn.indexOf('imageProblem') < fn.indexOf('state.orig = bmp'), 'a refused photo never replaces the one being edited');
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

// ---------- rebuild 23 Dec 2026: face finder, rule-by-rule checks, edits only where the rule allows ----------
import { createHash } from 'node:crypto';
const read = f => readFileSync(new URL(`../${f}`, import.meta.url));
const studio = read('studio.mjs').toString(), adjust = read('adjust.mjs').toString(), vision = read('vision.mjs').toString();
const sw = read('sw.js').toString(), toml = read('netlify.toml').toString();

test('face finder files are on this site, unmodified, with their SHA-256 in NOTICE.md; CSP allows WebAssembly but not eval', () => {
  const notice = read('vendor/mediapipe/NOTICE.md').toString();
  for (const f of ['vision_bundle.mjs', 'wasm/vision_wasm_internal.js', 'wasm/vision_wasm_internal.wasm', 'face_landmarker.task', 'selfie_segmenter.tflite']) {
    const sha = createHash('sha256').update(read(`vendor/mediapipe/${f}`)).digest('hex');
    assert.ok(notice.includes(sha), `${f}: hash in NOTICE.md`);
  }
  assert.match(read('vendor/mediapipe/LICENSE').toString(), /Apache License\s+Version 2\.0/);
  for (const csp of [html.match(/Content-Security-Policy" content="([^"]+)"/)[1], toml.match(/Content-Security-Policy = "([^"]+)"/)[1]]) {
    const script = csp.match(/script-src ([^;]+)/)[1].split(' ');
    assert.deepEqual(script, ["'self'", "'wasm-unsafe-eval'"]);
    assert.match(csp, /connect-src 'self'/, 'models load from this site only; nothing is uploaded');
  }
  assert.doesNotMatch(vision, /https?:\/\//, 'no outside URL in the finder');
});

test('the finder is optional: any failure falls back to fitting the box by hand, and a newer photo wins', () => {
  assert.match(vision, /try \{ v = await loadVision\(\); \} catch \{ return null; \}/);
  const fn = app.slice(app.indexOf('async function findFace'), app.indexOf('function resetToFace'));
  assert.match(fn, /if \(state\.orig !== token\) return;/);
  assert.match(fn, /cannot run on this browser\. Fit the box by hand/);
  assert.match(fn, /No face found\. Fit the box by hand/);
  assert.match(app, /findFace\(\);\n\}/, 'loadFile shows the photo first, then looks for the face');
});

test('anti-morphing: no blur, smoothing filter or warp anywhere; only rotate, whole-photo gains and the mask', () => {
  for (const [name, src] of Object.entries({ app, studio, adjust })) {
    assert.doesNotMatch(src, /\.filter\s*=|blur\(|liquify|warp|beautif/i, `${name} has no face-changing effect`);
  }
  assert.match(html, /We never change your face: no smoothing, slimming or reshaping/);
});

test('edit tools follow the rule: crop only when specs.json says edits "none"', () => {
  assert.match(app, /const canEdit = \(\) => !!state\.spec && state\.spec\.edits !== 'none';/);
  const sync = app.slice(app.indexOf('function syncEditControls'), app.indexOf('const wantDeg'));
  assert.match(sync, /\$\('editTools'\)\.hidden = !ok;/); assert.match(sync, /\$\('noEdits'\)\.hidden = ok;/);
  const render = app.slice(app.indexOf('function renderPhoto'), app.indexOf('function outMode'));
  assert.match(render, /const edit = canEdit\(\), bg = edit && \$\('bgOn'\)\.checked;/);
  assert.match(render, /const tone = edit && /);
  assert.match(app, /const wantDeg = \(\) => \(canEdit\(\) && \$\('levelOn'\)\.checked \? state\.angle : 0\);/);
});

test('checks never block: a failed check renames the button "Save anyway", and both save buttons stay enabled', () => {
  assert.match(app, /textContent: sum\.ok \? 'Save photo \(JPG\)' : 'Save anyway \(JPG\)'/); // inside the Saved swap span (motion kit, 25 Dec 2026)
  assert.doesNotMatch(app, /savePhoto'\)\.disabled = (?!saving|\$)/);
  assert.match(html, /id="checkSum"[^>]*role="status"/);
});

test('lighting guide before the photo; camera and gallery both keep accept="image/*" (iPhones hand over a JPG)', () => {
  assert.match(html, /<ol class="guide"/);
  assert.match(html, /id="camera" type="file" accept="image\/\*" capture="environment"/);
  assert.match(html, /id="file" type="file" accept="image\/\*"/);
  assert.match(html, /id="notOffered"/);
});

test('offline: new modules are in the app shell; the 15 MB finder is cached on first use, not at install', () => {
  for (const f of ['adjust.mjs', 'quality.mjs', 'studio.mjs', 'vision.mjs']) assert.ok(sw.includes(`'${f}'`), f);
  assert.doesNotMatch(sw.slice(sw.indexOf('const SHELL'), sw.indexOf('self.addEventListener')), /vendor/);
  assert.match(sw, /\/vendor\/mediapipe\//);
});
