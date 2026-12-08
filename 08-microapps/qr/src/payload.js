/* Kalpa QR payload builders: turn form fields into the text a QR code carries.
   Pure functions, no network. Each returns {ok:true, text} or {ok:false, error:<key>}.
   Error keys map to i18n strings in app.js. Formats:
   - UPI: NPCI deep link upi://pay?pa=&pn=&am=&cu=INR&tn= (pa = VPA, am = rupees, max 2 decimals)
   - Wi-Fi: ZXing "WIFI:T:WPA;S:<ssid>;P:<pass>;H:true;;" with \ ; , : " escaped by backslash
   - URL: http(s) only, so a code can never carry javascript:, data: or file: links */
(function (root) {
  "use strict";
  var MAX = { text: 900, url: 1000, name: 60, note: 50, ssid: 32, pass: 63 };

  function clean(s) { return String(s == null ? "" : s).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "").trim(); }

  function url(v) {
    var s = clean(v);
    if (!s) return { ok: false, error: "empty" };
    if (s.length > MAX.url) return { ok: false, error: "tooLong" };
    if (!/^[a-z][a-z0-9+.-]*:/i.test(s)) s = "https://" + s;
    var u;
    try { u = new URL(s); } catch (e) { return { ok: false, error: "badUrl" }; }
    if (u.protocol !== "https:" && u.protocol !== "http:") return { ok: false, error: "badUrl" };
    if (!/\./.test(u.hostname) && u.hostname !== "localhost") return { ok: false, error: "badUrl" };
    if (u.username || u.password) return { ok: false, error: "badUrl" };
    return { ok: true, text: u.href };
  }

  function text(v) {
    var s = clean(v);
    if (!s) return { ok: false, error: "empty" };
    if (s.length > MAX.text) return { ok: false, error: "tooLong" };
    return { ok: true, text: s };
  }

  var VPA = /^[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,63}$/;
  function upi(f) {
    f = f || {};
    var pa = clean(f.vpa).toLowerCase(), pn = clean(f.name), am = clean(f.amount), tn = clean(f.note);
    if (!VPA.test(pa)) return { ok: false, error: "badVpa" };
    if (pn.length > MAX.name || tn.length > MAX.note) return { ok: false, error: "tooLong" };
    var q = "pa=" + encodeURIComponent(pa);
    if (pn) q += "&pn=" + encodeURIComponent(pn);
    if (am) {
      if (!/^\d{1,6}(\.\d{1,2})?$/.test(am) || Number(am) <= 0 || Number(am) > 100000) return { ok: false, error: "badAmount" };
      q += "&am=" + Number(am).toFixed(2);
    }
    q += "&cu=INR";
    if (tn) q += "&tn=" + encodeURIComponent(tn);
    return { ok: true, text: "upi://pay?" + q };
  }

  function wifiEsc(s) { return s.replace(/([\\;,:"])/g, "\\$1"); }
  function wifi(f) {
    f = f || {};
    var ssid = clean(f.ssid), pass = String(f.pass == null ? "" : f.pass), sec = f.security || "WPA";
    if (!ssid) return { ok: false, error: "empty" };
    if (ssid.length > MAX.ssid || pass.length > MAX.pass) return { ok: false, error: "tooLong" };
    if (["WPA", "WEP", "nopass"].indexOf(sec) < 0) return { ok: false, error: "badWifi" };
    if (sec !== "nopass" && pass.length < (sec === "WPA" ? 8 : 5)) return { ok: false, error: "shortPass" };
    var out = "WIFI:T:" + sec + ";S:" + wifiEsc(ssid) + ";";
    if (sec !== "nopass") out += "P:" + wifiEsc(pass) + ";";
    if (f.hidden) out += "H:true;";
    return { ok: true, text: out + ";" };
  }

  function phone(v) {
    var s = clean(v).replace(/[\s()-]/g, "");
    if (/^[6-9]\d{9}$/.test(s)) s = "+91" + s;
    if (!/^\+\d{8,15}$/.test(s)) return { ok: false, error: "badPhone" };
    return { ok: true, text: "tel:" + s };
  }

  function build(kind, f) {
    switch (kind) {
      case "url": return url(f.url);
      case "text": return text(f.text);
      case "upi": return upi(f);
      case "wifi": return wifi(f);
      case "phone": return phone(f.phone);
      default: return { ok: false, error: "badKind" };
    }
  }

  var api = { url: url, text: text, upi: upi, wifi: wifi, phone: phone, build: build, MAX: MAX };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.KalpaPayload = api;
})(this);
