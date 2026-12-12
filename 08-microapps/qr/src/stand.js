/* Kalpa QR shop stand (Akhil, 12 Dec 2026: yes to a ₹399 printed table stand for shops).
   One A6 card (105 x 148 mm, portrait) with the shop's Google review code and a UPI code that works in any UPI app,
   labels in English and Telugu. Static codes only: nothing stored, nothing that can expire. Output is an SVG in
   millimetres for the print shop (print at 100%, no scaling). Codes are at least 38 mm wide (well above the ~20 mm
   that phones read from table distance) with the 4-module quiet zone from render.js. */
(function (root) {
  "use strict";
  var isNode = typeof module === "object" && module.exports;
  var P = isNode ? require("./payload.js") : root.KalpaPayload;
  var R = isNode ? require("./render.js") : root.KalpaRender;
  var W = 105, H = 148, CODE = 40;
  var TXT = {
    review: ["Review us on Google", "గూగుల్‌లో మా గురించి రాయండి"],
    pay: ["Pay with any UPI app", "ఏ UPI యాప్‌తోనైనా చెల్లించండి"],
    thanks: ["Thank you!", "ధన్యవాదాలు!"],
  };

  function esc(s) { return String(s).replace(/[&<>"']/g, function (ch) { return "&#" + ch.charCodeAt(0) + ";"; }); }

  // Inner SVG of a code placed at (x, y), w mm wide.
  function code(text, x, y, w) {
    var rows = R.matrix(text, "M"), n = rows.length + 8, k = w / n, d = "";
    for (var r = 0; r < rows.length; r++) for (var c = 0; c < rows.length; c++) if (rows[r][c]) d += "M" + (c + 4) + " " + (r + 4) + "h1v1h-1z";
    return '<g transform="translate(' + x + " " + y + ") scale(" + k.toFixed(5) + ')"><rect width="' + n + '" height="' + n + '" fill="#FFFFFF"/><path fill="#111111" d="' + d + '"/></g>';
  }

  // f = {shop, review, vpa, payee}. Returns {ok, svg, texts:{review, upi}} or {ok:false, error, field}.
  function build(f) {
    f = f || {};
    var shop = String(f.shop || "").trim().slice(0, 40);
    if (!shop) return { ok: false, error: "empty", field: "shop" };
    var rv = P.url(f.review);
    if (!rv.ok) return { ok: false, error: rv.error, field: "review" };
    var up = P.upi({ vpa: f.vpa, name: f.payee || shop, amount: "", note: "" });
    if (!up.ok) return { ok: false, error: up.error, field: "vpa" };
    var x = (W - CODE) / 2, out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + W + 'mm" height="' + H + 'mm" viewBox="0 0 ' + W + " " + H + '" role="img">');
    out.push("<title>" + esc(shop) + ": review and UPI stand</title>");
    out.push('<rect width="' + W + '" height="' + H + '" fill="#FFFFFF"/>');
    out.push('<rect x="3" y="3" width="' + (W - 6) + '" height="' + (H - 6) + '" rx="4" fill="none" stroke="#2F6B3A" stroke-width="0.8"/>');
    var font = 'font-family="Noto Sans, Noto Sans Telugu, sans-serif" text-anchor="middle" fill="#111111"';
    out.push('<text x="' + W / 2 + '" y="14" font-size="7" font-weight="700" ' + font + ">" + esc(shop) + "</text>");
    out.push('<text x="' + W / 2 + '" y="22" font-size="4.2" ' + font + ">" + TXT.review[0] + "</text>");
    out.push('<text x="' + W / 2 + '" y="27" font-size="3.8" ' + font + ' lang="te">' + TXT.review[1] + "</text>");
    out.push(code(rv.text, x, 29, CODE));
    out.push('<text x="' + W / 2 + '" y="77" font-size="4.2" ' + font + ">" + TXT.pay[0] + "</text>");
    out.push('<text x="' + W / 2 + '" y="82" font-size="3.8" ' + font + ' lang="te">' + TXT.pay[1] + "</text>");
    out.push(code(up.text, x, 84, CODE));
    out.push('<text x="' + W / 2 + '" y="131" font-size="3.4" ' + font + ">" + esc(String(f.vpa).trim()) + "</text>");
    out.push('<text x="' + W / 2 + '" y="139" font-size="4" font-weight="700" ' + font + ">" + TXT.thanks[0] + " · " + TXT.thanks[1] + "</text>");
    out.push("</svg>");
    return { ok: true, svg: out.join(""), texts: { review: rv.text, upi: up.text }, mm: { w: W, h: H, code: CODE } };
  }

  var api = { build: build, TXT: TXT, W: W, H: H, CODE: CODE };
  if (isNode) module.exports = api;
  else root.KalpaStand = api;
})(this);
