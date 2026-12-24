/* Kalpa QR designer (24 Dec 2026): colours, dot shapes, corner style, a logo and a caption for the code just made.
   Everything happens on the phone. After every change the finished picture is read back with jsQR (vendor/, loaded only
   when the designer opens), and the page says plainly whether the design scans. Downloads are the exact picture checked. */
(function () {
  "use strict";
  var T = {
    en: { designH: "Design your code", dDots: "Dots", dEyes: "Corners", sq: "Square", rnd: "Rounded", dot: "Dots", dColors: "Colours", dFg: "Dots", dEye: "Corners", dBg: "Background",
      dLogo: "Logo in the middle (optional)", dLogoOff: "Remove logo", dLogoNote: "With a logo the code uses the highest damage protection, so it still scans.",
      dCap: "Words under the code (optional)", dCapPh: "Scan me", dReset: "Back to plain black and white",
      ok: "Checked on this phone: this design scans.", bad: "This design did not scan when we checked it. Try darker dots or a smaller logo before printing.", checking: "Checking that it scans…",
      e: { inverted: "Dots must be darker than the background, or many phones can't read the code.", lowContrast: "Those colours are too close. Pick darker dots or a lighter background.", logo: "That picture could not be opened. Use a PNG, JPG, WebP or SVG under 2 MB." } },
    te: { designH: "మీ కోడ్‌ను డిజైన్ చేయండి", dDots: "చుక్కలు", dEyes: "మూలలు", sq: "చతురస్రం", rnd: "గుండ్రని అంచులు", dot: "చుక్కలు", dColors: "రంగులు", dFg: "చుక్కలు", dEye: "మూలలు", dBg: "నేపథ్యం",
      dLogo: "మధ్యలో లోగో (ఐచ్ఛికం)", dLogoOff: "లోగో తీసేయండి", dLogoNote: "లోగో ఉంటే కోడ్ అత్యధిక రక్షణతో తయారవుతుంది, కాబట్టి స్కాన్ అవుతుంది.",
      dCap: "కోడ్ కింద పదాలు (ఐచ్ఛికం)", dCapPh: "స్కాన్ చేయండి", dReset: "మళ్ళీ సాదా నలుపు-తెలుపు",
      ok: "ఈ ఫోన్‌లో పరీక్షించాం: ఈ డిజైన్ స్కాన్ అవుతుంది.", bad: "పరీక్షలో ఈ డిజైన్ స్కాన్ కాలేదు. ప్రింట్ చేసే ముందు ముదురు చుక్కలు లేదా చిన్న లోగో వాడండి.", checking: "స్కాన్ అవుతుందో చూస్తున్నాం…",
      e: { inverted: "చుక్కలు నేపథ్యం కంటే ముదురుగా ఉండాలి, లేకపోతే చాలా ఫోన్‌లు కోడ్ చదవలేవు.", lowContrast: "ఈ రంగులు చాలా దగ్గరగా ఉన్నాయి. ముదురు చుక్కలు లేదా లేత నేపథ్యం ఎంచుకోండి.", logo: "ఆ చిత్రం తెరవలేకపోయాం. 2 MB లోపు PNG, JPG, WebP లేదా SVG వాడండి." } },
    hi: { designH: "अपना कोड डिज़ाइन करें", dDots: "बिंदु", dEyes: "कोने", sq: "चौकोर", rnd: "गोल किनारे", dot: "बिंदु", dColors: "रंग", dFg: "बिंदु", dEye: "कोने", dBg: "पृष्ठभूमि",
      dLogo: "बीच में लोगो (वैकल्पिक)", dLogoOff: "लोगो हटाएँ", dLogoNote: "लोगो होने पर कोड सबसे ज़्यादा सुरक्षा के साथ बनता है, ताकि स्कैन होता रहे।",
      dCap: "कोड के नीचे शब्द (वैकल्पिक)", dCapPh: "स्कैन करें", dReset: "फिर से सादा काला-सफ़ेद",
      ok: "इस फ़ोन पर जाँचा: यह डिज़ाइन स्कैन होता है।", bad: "जाँच में यह डिज़ाइन स्कैन नहीं हुआ। प्रिंट से पहले गहरे बिंदु या छोटा लोगो आज़माएँ।", checking: "जाँच रहे हैं कि स्कैन होता है…",
      e: { inverted: "बिंदु पृष्ठभूमि से गहरे होने चाहिए, वरना कई फ़ोन कोड नहीं पढ़ पाते।", lowContrast: "ये रंग बहुत मिलते-जुलते हैं। गहरे बिंदु या हल्की पृष्ठभूमि चुनें।", logo: "वह तस्वीर नहीं खुली। 2 MB से छोटी PNG, JPG, WebP या SVG इस्तेमाल करें।" } }
  };
  var PLAIN = { fg: "#111111", bg: "#FFFFFF", eye: "#111111", dots: "square", eyes: "square", logo: "", caption: "" };
  var $ = function (s) { return document.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };
  function lang() { var l = document.documentElement.lang; return T[l] ? l : "en"; }
  function load() { try { var o = JSON.parse(localStorage.getItem("kq-design") || "{}"); return Object.assign({}, PLAIN, o, { logo: "" }); } catch (e) { return Object.assign({}, PLAIN); } }
  function save() { try { var o = Object.assign({}, d); delete o.logo; localStorage.setItem("kq-design", JSON.stringify(o)); } catch (e) { /* private mode */ } }

  var d = load(), cur = null, urls = [], gen = 0, logoImg = null;

  function paint() {
    var t = T[lang()];
    $$("[data-td]").forEach(function (el) { if (t[el.dataset.td] != null) el.textContent = t[el.dataset.td]; });
    $("#dCap").placeholder = t.dCapPh;
    $$("[data-dots]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.dots === d.dots)); });
    $$("[data-eyes]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.eyes === d.eyes)); });
    $$("[data-swatch]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.swatch === d.fg && d.eye === d.fg)); });
    $("#dFg").value = d.fg; $("#dEye").value = d.eye; $("#dBg").value = d.bg; $("#dCap").value = d.caption;
    $("#dLogoOff").classList.toggle("hidden", !d.logo); $("#dLogoNote").classList.toggle("hidden", !d.logo);
  }
  function blob(data, type) { var u = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], { type: type })); urls.push(u); return u; }

  /** Draws the design on a canvas at `px` per module: the same paths as the SVG, so the PNG and SVG match. */
  function canvas(rows, o, px) {
    var g = KalpaStyle.shapes(rows, o), capH = o.caption ? 6 : 0, c = document.createElement("canvas");
    c.width = g.size * px; c.height = (g.size + capH) * px;
    var x = c.getContext("2d"); x.scale(px, px);
    x.fillStyle = o.bg; x.fillRect(0, 0, g.size, g.size + capH);
    g.items.forEach(function (it) { x.fillStyle = it.fill; x.fill(new Path2D(KalpaStyle.pathOf(it)), "evenodd"); });
    if (g.logo && logoImg) {
      x.fillStyle = o.bg; x.fill(new Path2D("M" + g.logo.x + " " + g.logo.y + "h" + g.logo.s + "v" + g.logo.s + "h" + -g.logo.s + "z"));
      var P = KalpaStyle.PAD, s = g.logo.s - 2 * P, k = Math.min(s / logoImg.width, s / logoImg.height), w = logoImg.width * k, h = logoImg.height * k;
      x.drawImage(logoImg, g.logo.x + P + (s - w) / 2, g.logo.y + P + (s - h) / 2, w, h);
    }
    if (o.caption) { x.fillStyle = o.fg; x.font = "700 3px system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"; x.textAlign = "center"; x.fillText(o.caption, g.size / 2, g.size + 3.6); }
    return c;
  }

  /** Reads the picture back like a phone camera would. Resolves true/false, or null when the reader isn't loaded. */
  function scans(c, text) {
    var R = window.jsQR && (window.jsQR.default || window.jsQR); if (typeof R !== "function") return null;
    // three sizes, like a camera held near and far; the design must read at every one of them
    return [300, 450, 600].every(function (w) {
      var s = document.createElement("canvas"), h = Math.round(w * c.height / c.width); s.width = w; s.height = h;
      var x = s.getContext("2d"); x.drawImage(c, 0, 0, w, h);
      var got = R(x.getImageData(0, 0, w, h).data, w, h);
      return !!got && got.data === text;
    });
  }
  function reader(cb) {
    if (window.jsQR) return cb();
    var sc = document.createElement("script"); sc.src = "vendor/jsqr.min.js"; sc.onload = cb; sc.onerror = cb; document.head.appendChild(sc);
  }

  function draw() {
    if (!cur) return;
    var t = T[lang()], msg = $("#dMsg"), ok = $("#dOk"), mine = ++gen, o = KalpaStyle.check(d);
    if (o.error) { msg.textContent = t.e[o.error]; ok.textContent = ""; return; }
    msg.textContent = "";
    var rows;
    try { rows = KalpaRender.matrix(cur.text, d.logo ? "H" : cur.level); } catch (e) { msg.textContent = cur.overflow; return; }
    urls.forEach(URL.revokeObjectURL); urls = [];
    var svg = KalpaStyle.svg(rows, d, "QR");
    $("#qr").src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    $("#svg").href = blob(svg, "image/svg+xml");
    var c = canvas(rows, o, 24);
    c.toBlob(function (b) { if (b && mine === gen) $("#png").href = blob(b); }, "image/png");
    ok.className = "note"; ok.textContent = t.checking;
    reader(function () {
      if (mine !== gen) return;
      var r = scans(c, cur.text);
      ok.textContent = r === null ? "" : r ? t.ok : t.bad; ok.className = "note " + (r ? "good" : "warn");
    });
  }
  var timer = 0;
  function soon() { clearTimeout(timer); timer = setTimeout(function () { save(); draw(); }, 120); }

  /** Called by app.js when a code is made. */
  function show(text, level, overflow) { cur = { text: text, level: level, overflow: overflow }; paint(); draw(); }

  $$("[data-dots]").forEach(function (b) { b.addEventListener("click", function () { d.dots = b.dataset.dots; paint(); soon(); }); });
  $$("[data-eyes]").forEach(function (b) { b.addEventListener("click", function () { d.eyes = b.dataset.eyes; paint(); soon(); }); });
  $$("[data-swatch]").forEach(function (b) { b.addEventListener("click", function () { d.fg = d.eye = b.dataset.swatch; d.bg = "#FFFFFF"; paint(); soon(); }); });
  [["#dFg", "fg"], ["#dEye", "eye"], ["#dBg", "bg"]].forEach(function (p) { $(p[0]).addEventListener("input", function (e) { d[p[1]] = e.target.value.toUpperCase(); soon(); }); });
  $("#dCap").addEventListener("input", function (e) { d.caption = e.target.value; soon(); });
  $("#dReset").addEventListener("click", function () { d = Object.assign({}, PLAIN); logoImg = null; $("#dLogo").value = ""; paint(); soon(); });
  $("#dLogoOff").addEventListener("click", function () { d.logo = ""; logoImg = null; $("#dLogo").value = ""; paint(); soon(); });
  // The logo is redrawn to a 256 px PNG on the phone, so a huge photo never ends up inside the SVG.
  $("#dLogo").addEventListener("change", function (e) {
    var f = e.target.files && e.target.files[0], t = T[lang()];
    if (!f) return;
    if (f.size > 2 * 1024 * 1024 || !/^image\/(png|jpeg|webp|svg\+xml)$/.test(f.type)) { $("#dMsg").textContent = t.e.logo; return; }
    var rd = new FileReader();
    rd.onload = function () {
      var im = new Image();
      im.onload = function () {
        var k = Math.min(1, 256 / Math.max(im.width || 256, im.height || 256)), c = document.createElement("canvas");
        c.width = Math.max(1, Math.round((im.width || 256) * k)); c.height = Math.max(1, Math.round((im.height || 256) * k));
        c.getContext("2d").drawImage(im, 0, 0, c.width, c.height);
        d.logo = c.toDataURL("image/png"); logoImg = c; paint(); draw();
      };
      im.onerror = function () { $("#dMsg").textContent = t.e.logo; };
      im.src = rd.result;
    };
    rd.readAsDataURL(f);
  });
  $("#design").addEventListener("toggle", function () { if ($("#design").open) reader(draw); });
  new MutationObserver(function () { paint(); if (cur) draw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });

  window.KalpaDesign = { show: show };
})();
