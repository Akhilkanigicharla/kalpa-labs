/* Kalpa QR renderer: text -> QR matrix (vendored MIT qrcode-generator, UTF-8 mode so Telugu/Hindi work)
   -> SVG string. One <path> of dark modules, 4-module quiet zone (ISO/IEC 18004 minimum).
   Colours are fixed dark-on-white whatever the theme, because inverted codes fail on many scanners. */
(function (root) {
  "use strict";
  var qrcode = typeof module === "object" && module.exports ? require("../vendor/qrcode.js") : root.qrcode;
  var LEVELS = ["L", "M", "Q", "H"];

  // minType (picture codes): the smallest version allowed, so a picture has enough modules to show.
  function matrix(text, level, minType) {
    if (LEVELS.indexOf(level) < 0) level = "M";
    qrcode.stringToBytes = qrcode.stringToBytesFuncs["UTF-8"];
    var q = null;
    for (var v = minType || 0; v <= 40 && !q; v = v ? v + 1 : 41) {   // type 0 = smallest version that fits
      try { q = qrcode(v, level); q.addData(text, "Byte"); q.make(); } catch (e) { q = null; if (!minType || v === 40) throw e; }
    }
    var n = q.getModuleCount(), rows = [];
    for (var r = 0; r < n; r++) { var row = []; for (var c = 0; c < n; c++) row.push(q.isDark(r, c)); rows.push(row); }
    return rows;
  }

  function svg(rows, opts) {
    opts = opts || {};
    var quiet = 4, n = rows.length, size = n + quiet * 2, d = "";
    for (var r = 0; r < n; r++) for (var c = 0; c < n; c++) if (rows[r][c]) d += "M" + (c + quiet) + " " + (r + quiet) + "h1v1h-1z";
    var label = opts.title ? "<title>" + esc(opts.title) + "</title>" : "";
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + size + " " + size + '" shape-rendering="crispEdges" role="img">' +
      label + '<rect width="100%" height="100%" fill="#FFFFFF"/><path fill="#111111" d="' + d + '"/></svg>';
  }

  function esc(s) { return String(s).replace(/[&<>"']/g, function (ch) { return "&#" + ch.charCodeAt(0) + ";"; }); }

  var api = { matrix: matrix, svg: svg, LEVELS: LEVELS };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.KalpaRender = api;
})(this);
