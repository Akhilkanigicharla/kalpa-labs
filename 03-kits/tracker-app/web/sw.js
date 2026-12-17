// Offline shell for one exam tracker: our own files only, never anything cross-origin.
// build.py writes the real VERSION (a hash of the files), so a new build replaces the old cache.
const VERSION = 'kalpa-tracker-__VERSION__';
const SHELL = ['./', 'index.html', '404.html', 'app.css', 'tokens.css', 'core.js', 'app.js', 'kit.json', 'labels.json', 'manual.json', 'manifest.webmanifest', 'icon.svg', 'tap.css', 'tap.js', /*TESTS*/
  'fonts/noto-sans-latin-400-normal.woff2', 'fonts/noto-sans-latin-600-normal.woff2', 'fonts/noto-serif-latin-600-normal.woff2',
  'fonts/noto-sans-telugu-telugu-400-normal.woff2', 'fonts/noto-sans-telugu-telugu-600-normal.woff2', 'fonts/noto-serif-telugu-telugu-600-normal.woff2',
  'fonts/noto-sans-devanagari-devanagari-400-normal.woff2', 'fonts/noto-sans-devanagari-devanagari-600-normal.woff2', 'fonts/noto-serif-devanagari-devanagari-600-normal.woff2'];
self.addEventListener('install', e => e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys()
  .then(ks => Promise.all(ks.filter(k => k.startsWith('kalpa-tracker-') && k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== self.location.origin) return;
  if (/\/live\.json$/.test(u.pathname)) return;   // the live-update check always goes to the network (and simply fails offline)
  // Cache first (works on a cheap phone with no signal); our files only change with a new VERSION.
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(hit => hit || fetch(e.request).then(r => {
    if (r.ok && u.pathname.startsWith(new URL(self.registration.scope).pathname)) { const copy = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); }
    return r;
  }).catch(() => e.request.mode === 'navigate' ? caches.match('index.html') : Response.error())));
});
