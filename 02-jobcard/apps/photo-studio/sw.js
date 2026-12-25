// Offline shell for Kalpa Photo Studio. Caches only the app's own files; photos are never cached or sent.
const CACHE = 'kalpa-photo-studio-v14';
const SHELL = ['./', 'index.html', 'styles.css', 'tokens.css', 'tap.css', 'tap.js', 'errors.js', 'app.js', 'core.mjs', 'unlock.mjs', 'adjust.mjs', 'quality.mjs', 'studio.mjs', 'vision.mjs', 'camera.mjs', 'guide.mjs', 'pay-ui.mjs', 'ui-util.mjs', 'specs.json', 'manifest.webmanifest', 'icons/icon.svg',
  'fonts/rozha-one-latin-400-normal.woff', 'fonts/anek-latin-latin-400-normal.woff2', 'fonts/anek-latin-latin-600-normal.woff', 'fonts/anek-latin-latin-700-normal.woff'];
self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
// The face finder (vendor/, about 15 MB) is not pre-cached: it is saved the first time a photo is checked, so the app
// shell stays small and the finder works offline afterwards. Its own cache name changes only with a new MediaPipe version.
const VENDOR = 'kalpa-photo-studio-mediapipe-0.10.35';
self.addEventListener('activate', e => e.waitUntil(caches.keys()
  .then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== VENDOR).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (url.pathname.includes('/vendor/mediapipe/')) {
    e.respondWith(caches.open(VENDOR).then(c => c.match(e.request).then(hit => hit || fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; }))));
    return;
  }
  e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request)).catch(() => caches.match('index.html')));
});
