// Wiring checks for the family pack in app.js / sw.js / index.html that need no browser (the browser tap sweep runs in CI:
// .github/workflows/apps-taps.yml; the locked view can be seen with ?pack=preview).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = f => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
const app = read('app.js'), sw = read('sw.js'), html = read('index.html'), storage = read('src/storage.js'), css = read('app.css');
const fn = (name, next) => app.slice(app.indexOf(name), app.indexOf(next, app.indexOf(name) + name.length));

test('the buy entry is only on the grown-ups screen, behind the parent gate; the child sees no price and no buy button', () => {
  const panel = fn('function packPanel', 'async function refreshPack');
  assert.match(panel, /href="\$\{PAY_URL\}"/);
  assert.equal(app.split('PAY_URL').length - 1, 2, 'PAY_URL imported once and used once (in packPanel)');
  assert.doesNotMatch(app, /\/apps\/pay\//, 'no pay address written anywhere else in the app');
  assert.match(fn('function renderParent', 'function packPanel'), /packPanel\(l\)/);
  assert.match(app, /checkAnswer\(view\.ch, f\.querySelector\('#ans'\)\.value\)\) go\(\{ name: 'parent'/, 'parent screen opens only after the gate sum');
  for (const child of [fn('function renderHome', 'const LOCK'), fn('function lockedList', 'function packDone'), fn('function renderLesson', 'function listenBtn'), fn('function doneCard', 'function finish')]) {
    const code = child.replace(/^\s*\/\/.*$/gm, '');   // comments aside
    assert.doesNotMatch(code, /PRICE|PAY_URL|\$\d|\bBuy\b|\bbuy\b|packPanel/);
  }
  assert.match(panel, /aged 18 or over/);
  assert.match(panel, /nothing about your child is sent/);
  assert.match(panel, /full price/);
  assert.match(panel, /href="\/refunds"/);
});

test('locked lessons are marked and not tappable; a locked lesson cannot be started; review holds only open lessons', () => {
  const locked = fn('function lockedList', 'function packDone');
  assert.doesNotMatch(locked, /data-act=|<button/);
  assert.match(locked, /aria-disabled="true"/);
  assert.match(locked, /Locked/);
  assert.match(app, /!isOpen\(id, access\(\)\)\) return go\(\{ name: 'home' \}\)/);
  assert.match(fn('function lessonById', 'function kindOf'), /opened\(l\)\.flatMap/);
  assert.match(css, /\.lrow\.off\{cursor:default\}/);
});

test('the unlock is checked on the server; offline uses only an earlier yes; reset keeps a bought pack', () => {
  assert.match(app, /pack = await checkUnlock\(ls\)/);
  assert.match(app, /confirmedBefore\(ls\)/);
  assert.match(app, /addEventListener\('online'/);
  assert.match(app, /addEventListener\('storage'/);
  assert.doesNotMatch(storage, /kalpa-unlock/, 'progress storage key is separate from the unlock, so Reset progress keeps the pack');
  assert.match(app, /A family pack bought on this device stays unlocked/);
});

test('payment-complete moment with one next step, restore box with a status line', () => {
  assert.match(app, /Payment complete/);
  assert.match(app, /Start the lessons/);
  assert.match(app, /data-form="restore"/);
  assert.match(app, /Restore with your payment ID/);
  assert.match(app, /id="restoreMsg" role="status"/);
});

test('offline shell caches the pack module; the page still allows only its own origin', () => {
  assert.match(sw, /'src\/pack\.js'/);
  assert.doesNotMatch(sw, /bhasha-kids-v6'/, 'cache version bumped');
  assert.match(html, /default-src 'self'/);
  assert.match(html, /connect-src 'self'/);
  assert.match(html, /parents and guardians/);
});
