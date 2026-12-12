// BotBhai owner app service worker (A286 inbox → A134 dashboard + inbox): keeps the app shell so the home-screen app
// opens offline, and shows hand-over / daily-summary alerts (Web Push). Network first, cache as fallback.
// Chats, bookings and the API are never cached (customer data stays on the server).
var CACHE = "botbhai-owner-v2";
var SHELL = ["dashboard.html", "dashboard.js", "inbox.html", "inbox.js", "ownerapp.js", "daysummary.js", "tap.css", "tap.js", "owner.webmanifest",
  "fonts/fonts.css", "icons/inbox-192.png", "icons/inbox-512.png"];
self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(SHELL); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return /^botbhai-(inbox|owner)-/.test(k) && k !== CACHE; }).map(function (k) { return caches.delete(k); }));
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
// A134 alerts. Payload { title, body, url, tag } from functions/push.js; only our own pages are opened on tap.
function safeUrl(u) { return typeof u === "string" && /^\/(dashboard|inbox)\.html(\?[\w=&%.:-]*)?$/.test(u) ? u : "/dashboard.html"; }
self.addEventListener("push", function (e) {
  var d = {}; try { d = e.data ? e.data.json() : {}; } catch (err) { d = { body: e.data ? e.data.text() : "" }; }
  e.waitUntil(self.registration.showNotification(String(d.title || "BotBhai").slice(0, 80), {
    body: String(d.body || "").slice(0, 200), tag: d.tag ? String(d.tag).slice(0, 64) : undefined, renotify: !!d.tag,
    icon: "icons/inbox-192.png", badge: "icons/inbox-192.png", data: { url: safeUrl(d.url) } }));
});
self.addEventListener("notificationclick", function (e) {
  e.notification.close();
  var url = new URL(safeUrl(e.notification.data && e.notification.data.url), self.location.origin).href;
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (cs) {
    for (var i = 0; i < cs.length; i++) if ("navigate" in cs[i]) return cs[i].navigate(url).then(function (c) { return c && c.focus(); });
    return self.clients.openWindow(url);
  }));
});
