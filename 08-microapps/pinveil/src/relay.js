/* PinVeil Phone Veil across devices: the shared screen shows a QR code; the user's phone scans it and shows the
   keypad labels. Each layout is encrypted in the browser with AES-256-GCM before it leaves the shared screen. The key
   and room id ride in the QR link's #fragment, which browsers never send to any server, so our relay
   (/pinveil/api/relay) only ever holds ciphertext. The additional data binds every message to its room and sequence
   number, so a message can't be moved to another room or replayed as a newer one. No PIN and no taps are ever sent. */
(function (root) {
  "use strict";
  var ENDPOINT = "api/relay", POLL_MS = 500, LIFE_MS = 10 * 60 * 1000;
  function c() { return (typeof globalThis !== "undefined" && globalThis.crypto) || root.crypto; }
  function hex(b) { return Array.prototype.map.call(b, function (x) { return (x + 256).toString(16).slice(1); }).join(""); }
  function b64u(bytes) {
    var s = ""; for (var i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
    return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function unb64u(t) {
    var s = atob(t.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((t.length + 3) % 4)), out = new Uint8Array(s.length);
    for (var i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
    return out;
  }
  function importKey(raw) { return c().subtle.importKey("raw", raw, { name: "AES-GCM" }, false, ["encrypt", "decrypt"]); }
  function aad(room, seq) { return new TextEncoder().encode("pinveil/1:" + room + ":" + seq); }

  function encrypt(key, room, seq, obj) {
    var iv = c().getRandomValues(new Uint8Array(12));
    return c().subtle.encrypt({ name: "AES-GCM", iv: iv, additionalData: aad(room, seq) }, key, new TextEncoder().encode(JSON.stringify(obj)))
      .then(function (ct) { var all = new Uint8Array(12 + ct.byteLength); all.set(iv); all.set(new Uint8Array(ct), 12); return b64u(all); });
  }
  function decrypt(key, room, seq, text) {
    var all = unb64u(text);
    return c().subtle.decrypt({ name: "AES-GCM", iv: all.slice(0, 12), additionalData: aad(room, seq) }, key, all.slice(12))
      .then(function (pt) { return JSON.parse(new TextDecoder().decode(pt)); });
  }

  // A new pairing: 128-bit room, 256-bit key. link(base) is what the QR code holds.
  function create() {
    var room = hex(c().getRandomValues(new Uint8Array(16))), raw = c().getRandomValues(new Uint8Array(32));
    return importKey(raw).then(function (key) {
      return { room: room, key: key, fragment: "r=" + room + "&k=" + b64u(raw),
        link: function (base) { return base + "#r=" + room + "&k=" + b64u(raw); } };
    });
  }
  function parse(hash) {
    var m = /^#?r=([0-9a-f]{32})&k=([A-Za-z0-9_-]{43})$/.exec(hash || "");
    if (!m) return Promise.resolve(null);
    return importKey(unb64u(m[2])).then(function (key) { return { room: m[1], key: key }; });
  }

  // Shared screen side: send the newest layout; if a send is in flight, only the latest waiting one goes next.
  function Sender(pair, opts) {
    this.pair = pair; this.seq = 0; this.busy = false; this.next = null;
    this.fetch = (opts && opts.fetch) || root.fetch.bind(root);
    this.onerror = function () {};
  }
  Sender.prototype.send = function (obj) { this.next = obj; if (!this.busy) this._flush(); };
  Sender.prototype._flush = function () {
    var self = this, obj = this.next; if (!obj) return;
    this.next = null; this.busy = true;
    var seq = ++this.seq;
    encrypt(this.pair.key, this.pair.room, seq, obj).then(function (ct) {
      return self.fetch(ENDPOINT, { method: "POST", headers: { "content-type": "application/json" }, cache: "no-store",
        body: JSON.stringify({ r: self.pair.room, s: seq, c: ct }) });
    }).then(function (res) { if (!res.ok) throw new Error("relay " + res.status); })
      .catch(function (e) { self.onerror(e); })
      .then(function () { self.busy = false; if (self.next) self._flush(); });
  };

  // Phone side: poll for newer layouts; slower after errors; stops after 10 minutes or when the entry is done.
  function Receiver(pair, onmsg, opts) {
    this.pair = pair; this.after = -1; this.stopped = false; this.wait = POLL_MS; this.start = Date.now();
    this.fetch = (opts && opts.fetch) || root.fetch.bind(root);
    this.onmsg = onmsg; this.onerror = function () {};
    this._tick();
  }
  Receiver.prototype.stop = function () { this.stopped = true; clearTimeout(this.t); };
  Receiver.prototype._tick = function () {
    var self = this;
    if (this.stopped) return;
    if (Date.now() - this.start > LIFE_MS) { this.stop(); this.onmsg({ t: "expired" }); return; }
    this.fetch(ENDPOINT + "?r=" + this.pair.room + "&after=" + this.after, { cache: "no-store" }).then(function (res) {
      if (res.status === 204) return null;
      if (!res.ok) throw new Error("relay " + res.status);
      return res.json();
    }).then(function (m) {
      if (!m || !(m.s > self.after)) return;
      return decrypt(self.pair.key, self.pair.room, m.s, m.c).then(function (obj) { self.after = m.s; self.onmsg(obj); });
    }).then(function () { self.wait = POLL_MS; }, function (e) { self.wait = Math.min(self.wait * 2, 8000); self.onerror(e); })
      .then(function () { if (!self.stopped) self.t = setTimeout(function () { self._tick(); }, self.wait); });
  };

  var api = { create: create, parse: parse, encrypt: encrypt, decrypt: decrypt, Sender: Sender, Receiver: Receiver, b64u: b64u, unb64u: unb64u };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.PinVeilRelay = api;
})(this);
