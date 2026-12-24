/* Kalpa QR designs (24 Dec 2026): colours, dot shapes, rounded corner eyes, a logo in the middle and a "Scan me"
   caption, like the paid designers (Uniqode, QR Code Generator PRO) but free and on the phone.
   One geometry (shapes) feeds both the SVG and the PNG, so what you see is what scans. Safety rules, checked by
   test/style.test.js decoding every style with jsQR:
   - dark dots on a light background only, with at least 4.5:1 contrast (inverted or low-contrast codes fail on
     many scanners); anything weaker is refused with a plain reason, never drawn;
   - the three corner eyes stay solid squares or rounded squares (scanners find the code by them);
   - a logo turns error correction up to H (30% of the code can be lost) and covers at most a centred square of
     22% of the width, so under 5% of the modules, and those modules are cleared, not drawn over. */
(function (root) {
  "use strict";
  // "Rounded" corners are gentle on purpose. Measured 24 Dec 2026 on 72 camera views each: a ring radius of 0.7 or more made
  // OpenCV miss small prints, and a centre radius of 0.5 or more made jsQR miss. 0.25 / 0.35 is the largest pair all
  // three readers took (OpenCV's classic reader only missing where it also misses the plain code).
  var RING_R = 0.25, DOT_R = 0.35;
  var QUIET = 4, PAD = 1;   // PAD: a clear ring one module wide between the logo and the dots
  var DOTS = ["square", "rounded", "dots"], EYES = ["square", "rounded"];

  function hex(c) { return typeof c === "string" && /^#[0-9a-fA-F]{6}$/.test(c) ? c.toUpperCase() : null; }
  function lum(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function contrast(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }

  /** Clean options, or { error } with the reason a design would not scan. */
  function check(o) {
    o = o || {};
    var fg = hex(o.fg) || "#111111", bg = hex(o.bg) || "#FFFFFF", eye = hex(o.eye) || fg;
    if (lum(fg) >= lum(bg)) return { error: "inverted" };
    if (contrast(fg, bg) < 4.5 || contrast(eye, bg) < 4.5) return { error: "lowContrast" };
    var caption = typeof o.caption === "string" ? o.caption.replace(/\s+/g, " ").trim().slice(0, 40) : "";
    return { fg: fg, bg: bg, eye: eye, dots: DOTS.indexOf(o.dots) >= 0 ? o.dots : "square", eyes: EYES.indexOf(o.eyes) >= 0 ? o.eyes : "square",
      logo: typeof o.logo === "string" && /^data:image\/(png|jpeg|webp|svg\+xml);base64,/.test(o.logo) ? o.logo : "", caption: caption };
  }

  function inEye(r, c, n) { return (r < 7 && c < 7) || (r < 7 && c >= n - 7) || (r >= n - 7 && c < 7); }
  /** Centres of the small alignment squares (ISO/IEC 18004 table, version 2 up). They stay solid in every style,
      because readers lock onto them to undo a tilted camera; drawn as dots they made jsQR miss at some sizes. */
  function aligns(n) {
    var v = (n - 17) / 4; if (v < 2) return [];
    var count = Math.floor(v / 7) + 2, last = n - 7, step = v === 32 ? 26 : Math.ceil((last - 6) / (count - 1) / 2) * 2, pos = [6], out = [];
    for (var i = count - 1; i >= 1; i--) pos.splice(1, 0, last - (count - 1 - i) * step);
    pos.forEach(function (r) { pos.forEach(function (c) { if (!inEye(r, c, n)) out.push([r, c]); }); });
    return out;
  }
  /** The centred square the logo may cover, in modules (odd size, at most 22% of the width). */
  function logoBox(n) { var s = Math.floor(n * 0.2); if (s % 2 === 0) s -= 1; var a = Math.floor((n - s) / 2); return { a: a, s: Math.max(s, 0) }; }

  /** Geometry in module units (quiet zone included): rects {x,y,w,h,r,fill} and circles {x,y,r,fill}. */
  function shapes(rows, o) {
    var n = rows.length, out = [], lb = o.logo ? logoBox(n) : null, q = QUIET;
    function cleared(r, c) { return lb && r >= lb.a && r < lb.a + lb.s && c >= lb.a && c < lb.a + lb.s; }
    var al = aligns(n), inAl = function (r, c) { return al.some(function (p) { return Math.abs(r - p[0]) <= 2 && Math.abs(c - p[1]) <= 2; }); };
    function on(r, c) { return r >= 0 && c >= 0 && r < n && c < n && rows[r][c] && !inEye(r, c, n) && !cleared(r, c); }
    for (var r = 0; r < n; r++) for (var c = 0; c < n; c++) {
      if (!rows[r][c] || inEye(r, c, n) || cleared(r, c)) continue;
      if (inAl(r, c)) { out.push({ t: "r", x: c + q, y: r + q, w: 1, h: 1, rc: [0, 0, 0, 0], fill: o.fg }); continue; }
      if (o.dots === "dots") { out.push({ t: "c", x: c + q + 0.5, y: r + q + 0.5, r: 0.5, fill: o.fg }); continue; }
      // rounded: a corner is rounded only where both modules beside it are light, so joined modules stay one solid
      // shape (gaps between dark modules are what made scanners miss on large codes)
      var k = o.dots === "rounded" ? 0.5 : 0, up = on(r - 1, c), dn = on(r + 1, c), lf = on(r, c - 1), rt = on(r, c + 1);
      out.push({ t: "r", x: c + q, y: r + q, w: 1, h: 1, rc: [!up && !lf ? k : 0, !up && !rt ? k : 0, !dn && !rt ? k : 0, !dn && !lf ? k : 0], fill: o.fg });
    }
    // eyes: 7x7 ring, 3x3 centre; rounded keeps the square footprint scanners look for
    [[0, 0], [0, n - 7], [n - 7, 0]].forEach(function (p) {
      var y = p[0] + q, x = p[1] + q, ro = o.eyes === "rounded" ? RING_R : 0, rc = o.eyes === "rounded" ? DOT_R : 0;
      out.push({ t: "ring", x: x, y: y, s: 7, r: ro, fill: o.eye });
      out.push({ t: "r", x: x + 2, y: y + 2, w: 3, h: 3, rc: [rc, rc, rc, rc], fill: o.eye });
    });
    return { size: n + q * 2, items: out, logo: lb ? { x: lb.a + q, y: lb.a + q, s: lb.s } : null };
  }

  /** Path for a box with its own radius per corner [top-left, top-right, bottom-right, bottom-left]. */
  function box(x, y, w, h, rc) {
    var a = rc[0], b = rc[1], c = rc[2], d = rc[3];
    function arc(r, dx, dy) { return r ? "a" + r + " " + r + " 0 0 1 " + dx + " " + dy : ""; }
    return "M" + (x + a) + " " + y + "h" + (w - a - b) + arc(b, b, b) + "v" + (h - b - c) + arc(c, -c, c) +
      "h" + -(w - c - d) + arc(d, -d, -d) + "v" + -(h - d - a) + arc(a, a, -a) + "z";
  }
  /** One path string per item, shared by the SVG and the PNG (canvas Path2D reads the same string). */
  function pathOf(it) {
    if (it.t === "c") return "M" + (it.x - it.r) + " " + it.y + "a" + it.r + " " + it.r + " 0 1 0 " + 2 * it.r + " 0a" + it.r + " " + it.r + " 0 1 0 " + -2 * it.r + " 0z";
    if (it.t === "ring") { var o = it.r, i = it.r / 2; return box(it.x, it.y, 7, 7, [o, o, o, o]) + box(it.x + 1, it.y + 1, 5, 5, [i, i, i, i]); }
    return box(it.x, it.y, it.w, it.h, it.rc);
  }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (ch) { return "&#" + ch.charCodeAt(0) + ";"; }); }

  /** Styled SVG. A caption adds a band under the code (the code itself keeps its full quiet zone). */
  function svg(rows, opts, title) {
    var o = check(opts); if (o.error) throw new Error(o.error);
    var g = shapes(rows, o), S = g.size, H = S + (o.caption ? 6 : 0), body = "";
    g.items.forEach(function (it) { body += '<path fill-rule="evenodd" fill="' + it.fill + '" d="' + pathOf(it) + '"/>'; });
    if (g.logo) body += '<rect x="' + g.logo.x + '" y="' + g.logo.y + '" width="' + g.logo.s + '" height="' + g.logo.s + '" fill="' + o.bg + '"/>' +
      '<image href="' + o.logo + '" x="' + (g.logo.x + PAD) + '" y="' + (g.logo.y + PAD) + '" width="' + (g.logo.s - 2 * PAD) + '" height="' + (g.logo.s - 2 * PAD) + '" preserveAspectRatio="xMidYMid meet"/>';
    if (o.caption) body += '<text x="' + S / 2 + '" y="' + (S + 3.6) + '" text-anchor="middle" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif" font-weight="700" font-size="3" fill="' + o.fg + '">' + esc(o.caption) + "</text>";
    return '<svg xmlns="http://www.w3.org/2000/svg" width="' + S * 10 + '" height="' + H * 10 + '" viewBox="0 0 ' + S + " " + H + '" role="img">' + (title ? "<title>" + esc(title) + "</title>" : "") +
      '<rect width="100%" height="100%" fill="' + o.bg + '"/>' + body + "</svg>";
  }

  /** PNG: draws the design on a canvas at `px` per module, from the same paths as the SVG (browser only).
      `img` is the logo as an image or canvas, or null. */
  function canvas(rows, opts, px, img) {
    var o = check(opts); if (o.error) throw new Error(o.error);
    var g = shapes(rows, o), capH = o.caption ? 6 : 0, c = document.createElement("canvas");
    c.width = g.size * px; c.height = (g.size + capH) * px;
    var x = c.getContext("2d"); x.scale(px, px);
    x.fillStyle = o.bg; x.fillRect(0, 0, g.size, g.size + capH);
    g.items.forEach(function (it) { x.fillStyle = it.fill; x.fill(new Path2D(pathOf(it)), "evenodd"); });
    if (g.logo && img) {
      x.fillStyle = o.bg; x.fillRect(g.logo.x, g.logo.y, g.logo.s, g.logo.s);
      var s = g.logo.s - 2 * PAD, k = Math.min(s / img.width, s / img.height), w = img.width * k, h = img.height * k;
      x.drawImage(img, g.logo.x + PAD + (s - w) / 2, g.logo.y + PAD + (s - h) / 2, w, h);
    }
    if (o.caption) { x.fillStyle = o.fg; x.font = "700 3px system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"; x.textAlign = "center"; x.fillText(o.caption, g.size / 2, g.size + 3.6); }
    return c;
  }

  /** The design saved on this phone by the designer (shared by the free maker and the Pro dashboard), or null. */
  function saved() {
    try {
      var o = JSON.parse(localStorage.getItem("kq-design") || "null"); if (!o) return null;
      o.logo = localStorage.getItem("kq-design-logo") || ""; return check(o).error ? null : o;
    } catch (e) { return null; }
  }

  var api = { canvas: canvas, saved: saved, PAD: PAD, aligns: aligns, check: check, shapes: shapes, svg: svg, pathOf: pathOf, contrast: contrast, logoBox: logoBox, DOTS: DOTS, EYES: EYES, QUIET: QUIET };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.KalpaStyle = api;
})(this);
