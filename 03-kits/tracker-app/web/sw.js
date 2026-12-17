// Offline shell for one exam tracker: our own files only, never anything cross-origin.
// build.py writes the exam id and the real VERSION (a hash of the files), so a new build replaces that exam's old cache.
// Every exam's tracker shares one origin (/kits/app/<exam>/), so a cache name carries its exam and an update deletes only
// its own exam's old caches (audit 17 Dec 2026, eng 44: opening Group 3 used to wipe Group 2's offline copy).
const PREFIX = 'kalpa-tracker:__EXAM__:';
const VERSION = PREFIX + '__VERSION__';
const LEGACY = /^kalpa-tracker-[0-9a-f]{12}$/;   // names used before 17 Dec 2026, one per exam with no exam in the name
const SHELL = ['./', 'index.html', '404.html', 'app.css', 'tokens.css', 'core.js', 'app.js', 'kit.json', 'labels.json', 'manual.json', 'manifest.webmanifest', 'icon.svg', 'tap.css', 'tap.js', /*TESTS*/
  'fonts/noto-sans-latin-400-normal.woff2', 'fonts/noto-sans-latin-600-normal.woff2', 'fonts/noto-serif-latin-600-normal.woff2',
  'fonts/noto-sans-telugu-telugu-400-normal.woff2', 'fonts/noto-sans-telugu-telugu-600-normal.woff2', 'fonts/noto-serif-telugu-telugu-600-normal.woff2',
  'fonts/noto-sans-devanagari-devanagari-400-normal.woff2', 'fonts/noto-sans-devanagari-devanagari-600-normal.woff2', 'fonts/noto-serif-devanagari-devanagari-600-normal.woff2'];
self.addEventListener('install', e => e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
// An old-style cache is deleted only when it holds this tracker's own files (its scope); another exam's stays.
const mine = k => k !== VERSION && (k.startsWith(PREFIX) || (LEGACY.test(k) && caches.open(k).then(c => c.keys())
  .then(rs => rs.some(r => r.url.startsWith(self.registration.scope)))));
self.addEventListener('activate', e => e.waitUntil(caches.keys()
  .then(ks => Promise.all(ks.map(k => Promise.resolve(mine(k)).then(m => m && caches.delete(k))))).then(() => self.clients.claim())));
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
