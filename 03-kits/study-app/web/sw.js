// Offline shell for the Kalpa study app: our own files only, never anything cross-origin.
// build.py writes the real VERSION (a hash of the files) and the SHELL list, so a new build replaces the old cache.
// Exam files are cached the first time they are opened (and also kept in IndexedDB by the app).
const PREFIX = 'kalpa-study:';
const VERSION = PREFIX + '__VERSION__';
const SHELL = ['./', /*SHELL*/];
self.addEventListener('install', (e) => e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener('activate', (e) => e.waitUntil(caches.keys()
  .then((ks) => Promise.all(ks.filter((k) => k.startsWith(PREFIX) && k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== self.location.origin) return;
  const exam = /\/exams\/[a-z0-9-]+\.json$/.test(u.pathname);
  if (exam) {   // network first for exam files (syllabus or date fixes reach the phone), cache when offline
    e.respondWith(fetch(e.request).then((r) => { if (r.ok) { const copy = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copy)); } return r; })
      .catch(() => caches.match(e.request).then((hit) => hit || Response.error())));
    return;
  }
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then((hit) => hit || fetch(e.request).then((r) => {
    if (r.ok) { const copy = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copy)); }
    return r;
  }).catch(() => (e.request.mode === 'navigate' ? caches.match('index.html') : Response.error()))));
});
