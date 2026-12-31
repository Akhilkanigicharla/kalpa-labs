/* Kalpa QR designer (24 Dec 2026): colours, dot shapes, corner style, a logo and a caption for the code just made.
   Everything happens on the phone. After every change the finished picture is read back with jsQR (vendor/, loaded only
   when the designer opens), and the page says plainly whether the design scans. Downloads are the exact picture checked. */
(function () {
  "use strict";
  var T = {
    en: { designH: "Design your code", dDots: "Dots", dEyes: "Corners", sq: "Square", rnd: "Rounded", dot: "Dots", dColors: "Colours", dFg: "Dots", dEye: "Corners", dBg: "Background",
      dLogo: "Logo in the middle (optional)", dLogoPick: "Choose a logo", dFor: "Designing the code “{name}”", dSave: "Save to this code", dBack: "Back to my codes without saving", dLogoOn: "Logo added", dLogoOff: "Remove logo", dLogoNote: "With a logo the code uses the highest damage protection, so it still scans.",
      dCap: "Words under the code (optional)", dCapPh: "Scan me", dReset: "Back to plain black and white",
      ok: "Checked on this phone: it reads big and printed small, blurred, tilted and with faded ink.", bad: "This design did not read in every check (small print, blur, tilt or faded ink). Try darker dots, a plainer style or a smaller logo before printing.", checking: "Checking that it scans…",
      e: { inverted: "Dots must be darker than the background, or many phones can't read the code.", lowContrast: "Those colours are too close. Pick darker dots or a lighter background.", logo: "That picture could not be opened. Use a PNG, JPG, WebP or SVG under 2 MB." } },
    te: { designH: "మీ కోడ్‌ను డిజైన్ చేయండి", dDots: "చుక్కలు", dEyes: "మూలలు", sq: "చతురస్రం", rnd: "గుండ్రని అంచులు", dot: "చుక్కలు", dColors: "రంగులు", dFg: "చుక్కలు", dEye: "మూలలు", dBg: "నేపథ్యం",
      dLogo: "మధ్యలో లోగో (ఐచ్ఛికం)", dLogoPick: "లోగో ఎంచుకోండి", dFor: "“{name}” కోడ్‌ను డిజైన్ చేస్తున్నారు", dSave: "ఈ కోడ్‌కు సేవ్ చేయండి", dBack: "సేవ్ చేయకుండా నా కోడ్‌లకు వెనక్కి", dLogoOn: "లోగో జోడించాం", dLogoOff: "లోగో తీసేయండి", dLogoNote: "లోగో ఉంటే కోడ్ అత్యధిక రక్షణతో తయారవుతుంది, కాబట్టి స్కాన్ అవుతుంది.",
      dCap: "కోడ్ కింద పదాలు (ఐచ్ఛికం)", dCapPh: "స్కాన్ చేయండి", dReset: "మళ్ళీ సాదా నలుపు-తెలుపు",
      ok: "ఈ ఫోన్‌లో పరీక్షించాం: పెద్దగా, చిన్న ప్రింట్‌లో, మసకగా, వంకరగా, వెలిసిన రంగుతో కూడా స్కాన్ అవుతుంది.", bad: "అన్ని పరీక్షల్లో (చిన్న ప్రింట్, మసక, వంకర, వెలిసిన రంగు) ఈ డిజైన్ స్కాన్ కాలేదు. ప్రింట్ చేసే ముందు ముదురు చుక్కలు, సాదా స్టైల్ లేదా చిన్న లోగో వాడండి.", checking: "స్కాన్ అవుతుందో చూస్తున్నాం…",
      e: { inverted: "చుక్కలు నేపథ్యం కంటే ముదురుగా ఉండాలి, లేకపోతే చాలా ఫోన్‌లు కోడ్ చదవలేవు.", lowContrast: "ఈ రంగులు చాలా దగ్గరగా ఉన్నాయి. ముదురు చుక్కలు లేదా లేత నేపథ్యం ఎంచుకోండి.", logo: "ఆ చిత్రం తెరవలేకపోయాం. 2 MB లోపు PNG, JPG, WebP లేదా SVG వాడండి." } },
    hi: { designH: "अपना कोड डिज़ाइन करें", dDots: "बिंदु", dEyes: "कोने", sq: "चौकोर", rnd: "गोल किनारे", dot: "बिंदु", dColors: "रंग", dFg: "बिंदु", dEye: "कोने", dBg: "पृष्ठभूमि",
      dLogo: "बीच में लोगो (वैकल्पिक)", dLogoPick: "लोगो चुनें", dFor: "“{name}” कोड डिज़ाइन कर रहे हैं", dSave: "इस कोड पर सेव करें", dBack: "बिना सेव किए मेरे कोड पर वापस", dLogoOn: "लोगो जोड़ा गया", dLogoOff: "लोगो हटाएँ", dLogoNote: "लोगो होने पर कोड सबसे ज़्यादा सुरक्षा के साथ बनता है, ताकि स्कैन होता रहे।",
      dCap: "कोड के नीचे शब्द (वैकल्पिक)", dCapPh: "स्कैन करें", dReset: "फिर से सादा काला-सफ़ेद",
      ok: "इस फ़ोन पर जाँचा: बड़ा, छोटे प्रिंट में, धुंधला, तिरछा और फीकी स्याही के साथ भी स्कैन होता है।", bad: "यह डिज़ाइन हर जाँच (छोटा प्रिंट, धुंधला, तिरछा, फीकी स्याही) में स्कैन नहीं हुआ। प्रिंट से पहले गहरे बिंदु, सादा स्टाइल या छोटा लोगो आज़माएँ।", checking: "जाँच रहे हैं कि स्कैन होता है…",
      e: { inverted: "बिंदु पृष्ठभूमि से गहरे होने चाहिए, वरना कई फ़ोन कोड नहीं पढ़ पाते।", lowContrast: "ये रंग बहुत मिलते-जुलते हैं। गहरे बिंदु या हल्की पृष्ठभूमि चुनें।", logo: "वह तस्वीर नहीं खुली। 2 MB से छोटी PNG, JPG, WebP या SVG इस्तेमाल करें।" } }
  };
  var KD = window.KalpaDesign = {};   // show() for app.js; VIEWS, view() and miss (the view that last failed) for tests
  var PLAIN = { fg: "#111111", bg: "#FFFFFF", eye: "#111111", dots: "square", eyes: "square", logo: "", caption: "" };
  // Quick looks under the code (25 Dec 2026): one tap sets the dot and corner style together; colours stay as chosen.
  var PRESET = { classic: { dots: "square", eyes: "square" }, dots: { dots: "dots", eyes: "rounded" }, rounded: { dots: "rounded", eyes: "rounded" } };
  var $ = function (s) { return document.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };
  function lang() { var l = document.documentElement.lang; return T[l] ? l : "en"; }
  // Kept on this phone only, so the Pro dashboard draws your dynamic codes the same way (the logo is a 256 px PNG).
  function load() { try { var o = JSON.parse(localStorage.getItem("kq-design") || "{}"); return Object.assign({}, PLAIN, o, { logo: localStorage.getItem("kq-design-logo") || "" }); } catch (e) { return Object.assign({}, PLAIN); } }
  function save() {
    if (forCode) return;
    try { var o = Object.assign({}, d); delete o.logo; localStorage.setItem("kq-design", JSON.stringify(o));
      if (d.logo) localStorage.setItem("kq-design-logo", d.logo); else localStorage.removeItem("kq-design-logo"); } catch (e) { /* private mode or full: the design still works on this page */ }
  }

  // From the Pro dashboard (?code=<id>): the designer edits that code's own design, kept on the server, and saving
  // goes back to the dashboard (sessionStorage "kq-save"). This phone's own design is left as it was.
  var forCode = null;
  try {
    var qid = new URLSearchParams(location.search).get("code"), ed = JSON.parse(sessionStorage.getItem("kq-edit") || "null");
    if (qid && /^qr_[A-Za-z0-9_-]{1,40}$/.test(qid) && ed && ed.code === qid) forCode = { code: qid, name: String(ed.name || "").slice(0, 80), design: ed.design };
  } catch (e) { forCode = null; }
  var d = forCode ? Object.assign({}, PLAIN, forCode.design || {}) : load(), cur = null, urls = [], gen = 0, logoImg = null, logoName = "";
  if (d.logo) { var li = new Image(); li.onload = function () { logoImg = li; if (cur) draw(); }; li.src = d.logo; }

  function paint() {
    var t = T[lang()];
    if (forCode) { $("#dFor").classList.remove("hidden"); $("#dForName").textContent = t.dFor.replace("{name}", forCode.name); }
    $$("[data-td]").forEach(function (el) { if (t[el.dataset.td] != null) el.textContent = t[el.dataset.td]; });
    $("#dCap").placeholder = t.dCapPh;
    $$("[data-dots]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.dots === d.dots)); });
    $$("[data-eyes]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.eyes === d.eyes)); });
    $$("[data-swatch]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.swatch === d.fg && d.eye === d.fg)); });
    $$("[data-preset]").forEach(function (b) { var p = PRESET[b.dataset.preset]; b.setAttribute("aria-pressed", String(p.dots === d.dots && p.eyes === d.eyes)); });
    $("#dFg").value = d.fg; $("#dEye").value = d.eye; $("#dBg").value = d.bg; $("#dCap").value = d.caption;
    $("#dLogoName").textContent = d.logo ? (logoName || t.dLogoOn) : "";
    $("#dLogoOff").classList.toggle("hidden", !d.logo); $("#dLogoNote").classList.toggle("hidden", !d.logo);
  }
  function blob(data, type) { var u = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], { type: type })); urls.push(u); return u; }

  /** The ways a phone camera sees a printed code, beyond a clean picture: small print, blur, a tilt, faded ink.
      Shared with test/design.browser.js, which also reads every one with a second decoder (ZXing). */
  var VIEWS = [
    { w: 600 }, { w: 300 }, { ppm: 4, label: "printed small: 4 px per module" },
    { w: 450, blur: 2.5 }, { w: 450, tilt: 7 }, { w: 300, fade: 0.45 }
  ];
  function view(c, v, mods) {
    var w = v.ppm ? Math.round(mods * v.ppm) : v.w, h = Math.round(w * c.height / c.width), s = document.createElement("canvas"), x = s.getContext("2d");
    s.width = w + (v.tilt ? 80 : 0); s.height = h + (v.tilt ? 80 : 0);
    x.fillStyle = "#FFFFFF"; x.fillRect(0, 0, s.width, s.height);
    var src = c;
    // blur without ctx.filter (not on every phone): shrink, then stretch back with smoothing
    if (v.blur) { var b = document.createElement("canvas"); b.width = Math.round(w / v.blur); b.height = Math.round(h / v.blur); b.getContext("2d").drawImage(c, 0, 0, b.width, b.height); src = b; }
    if (v.tilt) { x.translate(s.width / 2, s.height / 2); x.rotate(v.tilt * Math.PI / 180); x.drawImage(src, -w / 2, -h / 2, w, h); x.setTransform(1, 0, 0, 1, 0, 0); }
    else x.drawImage(src, 0, 0, w, h);
    if (v.fade) { x.globalAlpha = v.fade; x.fillStyle = "#888888"; x.fillRect(0, 0, s.width, s.height); x.globalAlpha = 1; }
    return x.getImageData(0, 0, s.width, s.height);
  }
  /** Reads the picture back in every view. Resolves true/false, or null when the reader isn't loaded. */
  function scans(c, text, mods) {
    var R = window.jsQR && (window.jsQR.default || window.jsQR); if (typeof R !== "function") return null;
    KD.miss = null;
    return VIEWS.every(function (v) { var im = view(c, v, mods), got = R(im.data, im.width, im.height), ok = !!got && got.data === text; if (!ok) KD.miss = v; return ok; });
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
    var rows, pic = KD.picture && KD.picture.on();   // picture code (src/picture-ui.js): PNG only, no SVG
    try { rows = pic ? KD.picture.rows(cur.text) : KalpaRender.matrix(cur.text, d.logo ? "H" : cur.level); } catch (e) { msg.textContent = cur.overflow; return; }
    urls.forEach(URL.revokeObjectURL); urls = [];
    KD.mods = rows.length + 2 * KalpaStyle.QUIET;
    var svg = pic ? "" : KalpaStyle.svg(rows, d, "QR"), c = pic ? KD.picture.canvas(rows, cur.text) : KalpaStyle.canvas(rows, d, 24, logoImg);
    $("#qr").src = pic ? c.toDataURL("image/png") : "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    $("#svg").classList.toggle("hidden", !!pic); if (!pic) $("#svg").href = blob(svg, "image/svg+xml");
    c.toBlob(function (b) { if (b && mine === gen) $("#png").href = blob(b); }, "image/png");
    ok.className = "note"; ok.textContent = t.checking;
    reader(function () {
      if (mine !== gen) return;
      var r = scans(c, cur.text, KD.mods);
      if (pic && r === false && KD.picture.failed(cur.text)) return draw();   // too busy: clearer version, then plain
      ok.textContent = r === null ? "" : r ? (pic ? KD.picture.okText() : t.ok) : t.bad; ok.className = "note " + (r ? "good" : "warn");
      if (pic && r) KD.picture.second(c, cur.text);
    });
  }
  var timer = 0;
  function soon() { clearTimeout(timer); timer = setTimeout(function () { save(); draw(); }, 120); }

  /** Called by app.js when a code is made. */
  function show(text, level, overflow) { cur = { text: text, level: level, overflow: overflow }; paint(); draw(); }

  $$("[data-dots]").forEach(function (b) { b.addEventListener("click", function () { d.dots = b.dataset.dots; paint(); soon(); }); });
  $$("[data-preset]").forEach(function (b) { b.addEventListener("click", function () { Object.assign(d, PRESET[b.dataset.preset]); paint(); soon(); }); });
  $$("[data-eyes]").forEach(function (b) { b.addEventListener("click", function () { d.eyes = b.dataset.eyes; paint(); soon(); }); });
  $$("[data-swatch]").forEach(function (b) { b.addEventListener("click", function () { d.fg = d.eye = b.dataset.swatch; d.bg = "#FFFFFF"; paint(); soon(); }); });
  [["#dFg", "fg"], ["#dEye", "eye"], ["#dBg", "bg"]].forEach(function (p) { $(p[0]).addEventListener("input", function (e) { d[p[1]] = e.target.value.toUpperCase(); soon(); }); });
  $("#dCap").addEventListener("input", function (e) { d.caption = e.target.value; soon(); });
  $("#dReset").addEventListener("click", function () { d = Object.assign({}, PLAIN); logoImg = null; $("#dLogo").value = ""; save(); paint(); soon(); });
  $("#dLogoOff").addEventListener("click", function () { d.logo = ""; logoImg = null; logoName = ""; $("#dLogo").value = ""; save(); paint(); soon(); });
  // The logo is redrawn to a 256 px PNG on the phone, so a huge photo never ends up inside the SVG.
  $("#dLogo").addEventListener("change", function (e) {
    var f = e.target.files && e.target.files[0], t = T[lang()];
    if (!f) return;
    logoName = String(f.name || "").slice(0, 60);
    if (f.size > 2 * 1024 * 1024 || !/^image\/(png|jpeg|webp|svg\+xml)$/.test(f.type)) { $("#dMsg").textContent = t.e.logo; return; }
    var rd = new FileReader();
    rd.onload = function () {
      var im = new Image();
      im.onload = function () {
        var k = Math.min(1, 256 / Math.max(im.width || 256, im.height || 256)), c = document.createElement("canvas");
        c.width = Math.max(1, Math.round((im.width || 256) * k)); c.height = Math.max(1, Math.round((im.height || 256) * k));
        c.getContext("2d").drawImage(im, 0, 0, c.width, c.height);
        d.logo = c.toDataURL("image/png"); logoImg = c; save(); paint(); draw();
      };
      im.onerror = function () { $("#dMsg").textContent = t.e.logo; };
      im.src = rd.result;
    };
    rd.readAsDataURL(f);
  });
  $("#dSave").addEventListener("click", function () {
    if (!forCode) return;
    try { sessionStorage.setItem("kq-save", JSON.stringify({ code: forCode.code, name: forCode.name, design: KalpaStyle.check(d).error ? null : d })); sessionStorage.removeItem("kq-edit"); } catch (e) { /* private mode */ }
    location.href = "dynamic.html";
  });
  $("#design").addEventListener("toggle", function () { if ($("#design").open) reader(draw); });
  new MutationObserver(function () { paint(); if (cur) draw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });

  KD.show = show; KD.VIEWS = VIEWS; KD.view = view; KD.redraw = function () { if (cur) draw(); };
})();
