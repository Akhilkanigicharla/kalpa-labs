// Offline shell: cache our own files only, never anything cross-origin, never /api/. Bump VERSION on change.
const VERSION = 'thali-v3';
const SHELL = ['./', 'index.html', 'app.css', 'app.js', 'vendor/tokens.css', 'manifest.webmanifest', 'icon.svg',
  'src/foods.js', 'src/nutrition.js', 'src/log.js', 'src/parse.js', 'src/search.js', 'src/pricing.js', 'src/storage.js', 'src/i18n.js', 'src/ai.js',
  'fonts/rozha-one-latin-400-normal.woff', 'fonts/anek-latin-latin-600-normal.woff', 'fonts/anek-latin-latin-700-normal.woff',
  'fonts/anek-telugu-telugu-400-normal.woff', 'fonts/anek-telugu-telugu-700-normal.woff', 'fonts/anek-devanagari-devanagari-700-normal.woff',
  'fonts/anek-tamil-tamil-700-normal.woff', 'src/foods-ta.js',
  'ui/core.js', 'ui/setup.js', 'ui/today.js', 'ui/log.js', 'ui/capture.js', 'ui/progress.js', 'ui/settings.js'];
self.addEventListener('install', (e) => e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener('activate', (e) => e.waitUntil(caches.keys()
  .then((ks) => Promise.all(ks.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== self.location.origin || u.pathname.startsWith('/api/')) return;
  e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request).then((r) => {
    if (r.ok) { const copy = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copy)); }
    return r;
  }).catch(() => caches.match('index.html'))));
});
