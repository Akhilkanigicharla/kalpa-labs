// Offline shell for one exam tracker: our own files only, never anything cross-origin.
// build.py writes the real VERSION (a hash of the files), so a new build replaces the old cache.
const VERSION = 'kalpa-tracker-__VERSION__';
const SHELL = ['./', 'index.html', '404.html', 'app.css', 'tokens.css', 'core.js', 'app.js', 'kit.json', 'labels.json', 'manual.json', 'manifest.webmanifest', 'icon.svg',
  'fonts/rozha-one-latin-400-normal.woff', 'fonts/anek-latin-latin-600-normal.woff', 'fonts/anek-latin-latin-700-normal.woff',
  'fonts/anek-telugu-telugu-400-normal.woff', 'fonts/anek-telugu-telugu-700-normal.woff', 'fonts/anek-devanagari-devanagari-700-normal.woff'];
self.addEventListener('install', e => e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys()
  .then(ks => Promise.all(ks.filter(k => k.startsWith('kalpa-tracker-') && k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== self.location.origin) return;
  // Cache first (works on a cheap phone with no signal); our files only change with a new VERSION.
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(hit => hit || fetch(e.request).then(r => {
    if (r.ok && u.pathname.startsWith(new URL(self.registration.scope).pathname)) { const copy = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); }
    return r;
  }).catch(() => e.request.mode === 'navigate' ? caches.match('index.html') : Response.error())));
});
