/* Kalpa QR picture codes (25 Dec 2026): a photo, logo or product picture becomes the whole code, made on the phone.
   Method: halftone QR (Chu et al., "Halftone QR Codes", ACM SIGGRAPH Asia 2013, and the centre-sampling idea in
   J. C. Lucero's browser generator, Hackaday 6 Nov 2026). Written here from the published idea; no code copied.
   - Every module is split into sub x sub cells. Scanners read a module at its centre, so the centre core x core cells
     always carry the module's true colour; the cells around it keep the photo's own colour and light, leaned towards
     the module's colour (continuous tone, not dots: dots turned photos into grey noise at phone size).
   - Finder, timing, alignment, format and version modules are drawn whole and solid: readers lock onto them.
   - Error correction is always H (30%) and the quiet zone is 4 modules of white.
   - Core cells are the picture's colour pulled down to a luminance of 0.10 or up to 0.90, so the code keeps its
     contrast in colour.
   Whether a result scans is decided by reading it back (design-ui.js views, and test/picture.test.js with jsQR and
   ZXing), never assumed. Pure JS, no DOM: Node runs the same code in the tests. */
(function (root) {
  "use strict";
  var QUIET = 4;
  // picture: more of the photo shows (core 1 of 3 cells); clear: the core is 3 of 5 cells, for busy pictures and UPI.
  // lean: the cells around the core lean this far towards the module's own colour. Measured 25 Dec 2026 on 7 free
  // photos (test/picture.test.js and the contact sheet): picture mode reads in jsQR and ZXing down to 3 px per module
  // and through blur; clear mode reads in OpenCV too (it averages a whole module), at the cost of a fainter picture.
  var MODES = { picture: { sub: 3, core: 1, minType: 5, lean: 0.2 }, clear: { sub: 5, core: 3, minType: 3, lean: 0.8 } };

  /** Which modules belong to the code's fixed parts (ISO/IEC 18004): those are never touched by the picture. */
  function fixedMask(n, aligns) {
    var m = [], r, c, v = (n - 17) / 4;
    for (r = 0; r < n; r++) { m.push([]); for (c = 0; c < n; c++) m[r].push(false); }
    function set(r0, c0, h, w) { for (var y = r0; y < r0 + h; y++) for (var x = c0; x < c0 + w; x++) if (y >= 0 && x >= 0 && y < n && x < n) m[y][x] = true; }
    set(0, 0, 9, 9); set(0, n - 8, 9, 8); set(n - 8, 0, 8, 9);          // finders, separators and format bits
    set(6, 0, 1, n); set(0, 6, n, 1);                                     // timing lines
    aligns.forEach(function (p) { set(p[0] - 2, p[1] - 2, 5, 5); });      // alignment squares
    if (v >= 7) { set(0, n - 11, 6, 3); set(n - 11, 0, 3, 6); }           // version bits
    return m;
  }

  function luma(r, g, b) { return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255; }
  // Pull a colour down (dark) or up (light) until its luminance passes the limit, keeping its hue.
  function toDark(rgb, lim) { var l = luma(rgb[0], rgb[1], rgb[2]); if (l <= lim) return rgb; var k = lim / Math.max(l, 1e-6); return [rgb[0] * k, rgb[1] * k, rgb[2] * k]; }
  function toLight(rgb, lim) { var l = luma(rgb[0], rgb[1], rgb[2]); if (l >= lim) return rgb; var a = (lim - l) / (1 - l); return [rgb[0] + (255 - rgb[0]) * a, rgb[1] + (255 - rgb[1]) * a, rgb[2] + (255 - rgb[2]) * a]; }

  // Set a colour's luminance to exactly l (0..1), keeping its hue: darker by scaling, lighter by mixing with white.
  function toLuma(rgb, l) { var cur = luma(rgb[0], rgb[1], rgb[2]); return l <= cur ? toDark(rgb, l) : toLight(rgb, l); }

  /** Picture { w, h, data: RGBA } -> S x S colours, cover-fit and centred (box average over each cell). */
  function sample(img, S) {
    var side = Math.min(img.w, img.h), ox = (img.w - side) / 2, oy = (img.h - side) / 2, step = side / S;
    var out = new Float32Array(S * S * 3);
    for (var y = 0; y < S; y++) for (var x = 0; x < S; x++) {
      var x0 = Math.floor(ox + x * step), x1 = Math.max(x0 + 1, Math.floor(ox + (x + 1) * step)), y0 = Math.floor(oy + y * step), y1 = Math.max(y0 + 1, Math.floor(oy + (y + 1) * step));
      var s = [0, 0, 0], k = 0;
      for (var yy = y0; yy < y1 && yy < img.h; yy++) for (var xx = x0; xx < x1 && xx < img.w; xx++) {
        var i = (yy * img.w + xx) * 4, a = img.data[i + 3] / 255;   // see-through pixels count as white
        s[0] += img.data[i] * a + 255 * (1 - a); s[1] += img.data[i + 1] * a + 255 * (1 - a); s[2] += img.data[i + 2] * a + 255 * (1 - a); k++;
      }
      var j = (y * S + x) * 3; out[j] = s[0] / k; out[j + 1] = s[1] / k; out[j + 2] = s[2] / k;
    }
    return out;
  }

  /** rows (QR matrix, level H) + picture -> { size, data: RGBA, busy } at one pixel per cell, quiet zone included.
      busy: share of picture modules whose average colour disagrees with their bit (high means hard to read). */
  function build(rows, img, mode, opts) {
    opts = opts || {};
    var M = MODES[mode] || MODES.picture, sub = M.sub, core = M.core, n = rows.length, S = n * sub;
    var fixed = fixedMask(n, opts.aligns || []), col = sample(img, S), L = new Float32Array(S * S), i;
    for (i = 0; i < S * S; i++) L[i] = luma(col[i * 3], col[i * 3 + 1], col[i * 3 + 2]);
    // stretch contrast between the 2nd and 98th percentile, so a dim photo still uses dark and light cells
    var sorted = Array.prototype.slice.call(L).sort(function (a, b) { return a - b; }), lo = sorted[Math.floor(S * S * 0.02)], hi = sorted[Math.floor(S * S * 0.98)];
    var span = Math.max(hi - lo, 0.05), lift = opts.lighter ? 0.12 : 0;
    var T = new Float32Array(S * S), out = new Uint8Array(S * S);   // out: 1 = light, 0 = dark
    for (i = 0; i < S * S; i++) T[i] = Math.min(1, Math.max(0, (L[i] - lo) / span + lift));
    var c0 = Math.floor((sub - core) / 2), wrong = 0, picMods = 0, modLight = new Float32Array(n * n);
    for (var y = 0; y < S; y++) for (var x = 0; x < S; x++) {
      var r = Math.floor(y / sub), c = Math.floor(x / sub), bit = rows[r][c] ? 0 : 1, k = y * S + x, v;
      var inCore = (y % sub) >= c0 && (y % sub) < c0 + core && (x % sub) >= c0 && (x % sub) < c0 + core;
      // tone: the cells around the core keep the photo's own light, leaned towards the module's colour (no dots, so the
      // picture stays recognisable at phone size); v (light or dark) is only used for the busy count
      if (fixed[r][c] || inCore) { T[k] = bit; v = bit; }
      else { T[k] = T[k] * (1 - M.lean) + bit * M.lean; v = T[k] >= 0.5 ? 1 : 0; }
      out[k] = v;
      modLight[r * n + c] += v;
    }
    for (var m = 0; m < n * n; m++) {
      var rr = Math.floor(m / n), cc = m % n; if (fixed[rr][cc]) continue;
      picMods++; var share = modLight[m] / (sub * sub);
      if (rows[rr][cc] ? share > 0.5 : share < 0.5) wrong++;
    }
    // paint: colour from the picture, or plain ink when opts.mono
    var Q = QUIET * sub, W = S + 2 * Q, data = new Uint8ClampedArray(W * W * 4).fill(255);
    var ink = opts.ink || [17, 17, 17];
    for (y = 0; y < S; y++) for (x = 0; x < S; x++) {
      var kk = y * S + x, rgb = opts.mono ? null : [col[kk * 3], col[kk * 3 + 1], col[kk * 3 + 2]], mr = Math.floor(y / sub), mc = Math.floor(x / sub);
      var strong = fixed[mr][mc] || ((y % sub) >= c0 && (y % sub) < c0 + core && (x % sub) >= c0 && (x % sub) < c0 + core), px;
      if (strong) px = out[kk] ? (rgb && !fixed[mr][mc] ? toLight(rgb, 0.9) : [255, 255, 255]) : (fixed[mr][mc] || !rgb ? ink : toDark(rgb, 0.1));
      else { var g = Math.round(T[kk] * 255); px = rgb ? toLuma(rgb, T[kk]) : [g, g, g]; }
      var o = ((y + Q) * W + (x + Q)) * 4; data[o] = px[0]; data[o + 1] = px[1]; data[o + 2] = px[2];
    }
    return { size: W, sub: sub, data: data, busy: picMods ? wrong / picMods : 0 };
  }

  /** UPI links get the clear mode only: a misread there sends money to the wrong place. */
  function modeFor(text, wanted) { return /^upi:/i.test(text) ? "clear" : (MODES[wanted] ? wanted : "picture"); }

  var api = { build: build, sample: sample, fixedMask: fixedMask, modeFor: modeFor, MODES: MODES, QUIET: QUIET };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.KalpaPicture = api;
})(this);
