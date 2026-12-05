// BotBhai Inbox service worker (A286): keeps the app shell so the home-screen app opens offline.
// Network first, cache as fallback. Chats and the API are never cached (customer data stays on the server).
var CACHE = "botbhai-inbox-v1";
var SHELL = ["inbox.html", "inbox.js", "inbox.webmanifest", "icons/inbox-192.png", "icons/inbox-512.png"];
self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(SHELL); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k.indexOf("botbhai-inbox-") === 0 && k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
function shellKey(url) {
  var u = new URL(url);
  if (u.origin !== self.location.origin || u.pathname.indexOf("/.netlify/") === 0) return null;
  var name = u.pathname.replace(/^\//, "");
  return SHELL.indexOf(name) >= 0 ? name : null;
}
self.addEventListener("fetch", function (e) {
  var key = e.request.method === "GET" && shellKey(e.request.url);
  if (!key) return;  // everything else goes straight to the network
  e.respondWith(fetch(e.request).then(function (r) {
    if (r.ok) { var copy = r.clone(); caches.open(CACHE).then(function (c) { c.put(key, copy); }); }
    return r;
  }).catch(function () { return caches.match(key).then(function (r) { return r || Response.error(); }); }));
});
