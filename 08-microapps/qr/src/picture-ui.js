/* Kalpa QR picture code in the designer (25 Dec 2026): pick a photo, logo or product picture and it becomes the
   whole code (src/picture.js). Nothing is uploaded: the picture is read on the phone and kept only on this page.
   design-ui.js asks KD.picture for the rows and the canvas, reads the result in every camera view (jsQR), and calls
   failed() when a view misses: the picture mode then steps to the clear mode, and if that misses too the page says
   the picture is too busy and goes back to the plain design. Where the phone has the BarcodeDetector API
   (Chrome on Android), a second, independent reader checks the code as well. UPI links always use the clear mode. */
(function () {
  "use strict";
  var T = {
    en: { pOk: "Read on this phone in 6 views: big, small print, blur, tilt and faded ink. Some scanner apps read picture codes less well; Clearer reads in more of them.", pOkClear: "Read on this phone in 6 views: big, small print, blur, tilt and faded ink.", pH: "Picture code (new)", pPick: "Choose a picture", pNote: "Your picture becomes the whole code. It stays on this phone.",
      pPic: "More picture", pClear: "Clearer", pOff: "Remove picture", pUpi: "UPI codes use the clearer version, so every phone reads the payee right. Scan it with your UPI app and check the name before you print.",
      pStep: "That picture was too busy to read in every check, so the clearer version is shown.", pBusy: "This picture is too busy to make a code that reads in every check. Try a simpler picture with a plain background; the plain design is back.",
      p2ok: "A second reader on this phone (Android's) read it too.", p2no: "Android's own reader on this phone could not read it. Try the clearer version before printing.", pBad: "That picture could not be opened. Use a PNG, JPG or WebP under 8 MB." },
    te: { pOk: "ఈ ఫోన్‌లో 6 రకాలుగా చదివాం: పెద్దగా, చిన్న ప్రింట్, మసక, వంకర, వెలిసిన రంగు. కొన్ని స్కానర్ యాప్‌లు చిత్ర కోడ్‌లను సరిగా చదవవు; మరింత స్పష్టమైన రూపం ఎక్కువ యాప్‌లలో చదవబడుతుంది.", pOkClear: "ఈ ఫోన్‌లో 6 రకాలుగా చదివాం: పెద్దగా, చిన్న ప్రింట్, మసక, వంకర, వెలిసిన రంగు.", pH: "చిత్రంతో కోడ్ (కొత్తది)", pPick: "చిత్రం ఎంచుకోండి", pNote: "మీ చిత్రమే మొత్తం కోడ్ అవుతుంది. అది ఈ ఫోన్‌లోనే ఉంటుంది.",
      pPic: "ఎక్కువ చిత్రం", pClear: "మరింత స్పష్టంగా", pOff: "చిత్రం తీసేయండి", pUpi: "ప్రతి ఫోన్ చెల్లింపు పేరు సరిగ్గా చదవాలని UPI కోడ్‌లు స్పష్టమైన రూపంలోనే వస్తాయి. ప్రింట్ చేసే ముందు మీ UPI యాప్‌తో స్కాన్ చేసి పేరు చూడండి.",
      pStep: "ఆ చిత్రం అన్ని పరీక్షల్లో చదవడానికి చాలా గజిబిజిగా ఉంది, కాబట్టి స్పష్టమైన రూపం చూపిస్తున్నాం.", pBusy: "ఈ చిత్రం చాలా గజిబిజిగా ఉంది, అన్ని పరీక్షల్లో చదివే కోడ్ రాదు. సాదా నేపథ్యం ఉన్న సరళమైన చిత్రం వాడండి; సాదా డిజైన్ తిరిగి వచ్చింది.",
      p2ok: "ఈ ఫోన్‌లోని రెండో రీడర్ (Android) కూడా చదివింది.", p2no: "ఈ ఫోన్‌లోని Android రీడర్ చదవలేకపోయింది. ప్రింట్ చేసే ముందు స్పష్టమైన రూపం వాడండి.", pBad: "ఆ చిత్రం తెరవలేకపోయాం. 8 MB లోపు PNG, JPG లేదా WebP వాడండి." },
    hi: { pOk: "इस फ़ोन पर 6 तरह से पढ़ा: बड़ा, छोटा प्रिंट, धुंधला, तिरछा और फीकी स्याही। कुछ स्कैनर ऐप तस्वीर वाले कोड कम अच्छे से पढ़ते हैं; साफ़ रूप ज़्यादा ऐप में पढ़ा जाता है।", pOkClear: "इस फ़ोन पर 6 तरह से पढ़ा: बड़ा, छोटा प्रिंट, धुंधला, तिरछा और फीकी स्याही।", pH: "तस्वीर वाला कोड (नया)", pPick: "तस्वीर चुनें", pNote: "आपकी तस्वीर ही पूरा कोड बनती है। वह इसी फ़ोन पर रहती है।",
      pPic: "ज़्यादा तस्वीर", pClear: "ज़्यादा साफ़", pOff: "तस्वीर हटाएँ", pUpi: "UPI कोड साफ़ रूप में ही बनते हैं, ताकि हर फ़ोन पाने वाले का नाम सही पढ़े। प्रिंट से पहले अपने UPI ऐप से स्कैन करके नाम देखें।",
      pStep: "वह तस्वीर हर जाँच में पढ़ने के लिए बहुत भरी हुई थी, इसलिए साफ़ रूप दिखाया है।", pBusy: "यह तस्वीर बहुत भरी हुई है, हर जाँच में पढ़ा जाने वाला कोड नहीं बनता। सादी पृष्ठभूमि वाली सरल तस्वीर आज़माएँ; सादा डिज़ाइन वापस आ गया है।",
      p2ok: "इस फ़ोन के दूसरे रीडर (Android) ने भी पढ़ा।", p2no: "इस फ़ोन का Android रीडर नहीं पढ़ पाया। प्रिंट से पहले साफ़ रूप आज़माएँ।", pBad: "वह तस्वीर नहीं खुली। 8 MB से छोटी PNG, JPG या WebP इस्तेमाल करें।" }
  };
  var KD = window.KalpaDesign, P = window.KalpaPicture, S = window.KalpaStyle;
  if (!KD || !P) return;
  var $ = function (s) { return document.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };
  var img = null, mode = "picture", note = "", eff = "picture";   // eff: the mode actually drawn (UPI forces clear)
  function t() { var l = document.documentElement.lang; return T[T[l] ? l : "en"]; }
  function paint() {
    var w = t();
    $$("[data-tp]").forEach(function (el) { if (w[el.dataset.tp] != null) el.textContent = w[el.dataset.tp]; });
    $$("[data-pmode]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.pmode === eff)); b.disabled = eff !== mode && b.dataset.pmode === mode; });
    $("#pMode").classList.toggle("hidden", !img); $("#dPicOff").classList.toggle("hidden", !img);
    document.body.classList.toggle("pic-on", !!img);   // dot, colour and logo choices do not apply to a picture code
    $("#pMsg").textContent = note;
  }

  KD.picture = {
    on: function () { return !!img; },
    rows: function (text) { var m = P.modeFor(text, mode); return window.KalpaRender.matrix(text, "H", P.MODES[m].minType); },
    canvas: function (rows, text) {
      var m = P.modeFor(text, mode), b = P.build(rows, img, m, { aligns: S.aligns(rows.length) });
      eff = m; if (m !== mode) note = t().pUpi; paint();
      var src = document.createElement("canvas"); src.width = src.height = b.size; src.getContext("2d").putImageData(new ImageData(b.data, b.size, b.size), 0, 0);
      var k = Math.max(1, Math.round(1200 / b.size)), c = document.createElement("canvas"), x = c.getContext("2d");
      c.width = c.height = b.size * k; x.imageSmoothingEnabled = false; x.drawImage(src, 0, 0, c.width, c.height);
      return c;
    },
    mods: function (rows) { return rows.length + 2 * P.QUIET; },
    /** The line under a code that read: only what was checked, and which version it is. */
    okText: function () { return eff === "clear" ? t().pOkClear : t().pOk; },
    /** A camera view missed: picture -> clear -> plain. Returns true when it changed something and redraws. */
    failed: function (text) {
      if (P.modeFor(text, mode) === "picture") { mode = "clear"; note = t().pStep; paint(); return true; }
      img = null; mode = "picture"; note = t().pBusy; $("#dPic").value = ""; paint(); return true;
    },
    /** Second reader where the phone has one. Resolves true / false, or null when there is none. */
    second: function (c, text) {
      if (!("BarcodeDetector" in window)) return Promise.resolve(null);
      var s = document.createElement("canvas"); s.width = s.height = 600; s.getContext("2d").drawImage(c, 0, 0, 600, 600);
      return new window.BarcodeDetector({ formats: ["qr_code"] }).detect(s).then(function (r) {
        var ok = r.some(function (x) { return x.rawValue === text; }); note = ok ? t().p2ok : t().p2no; paint(); return ok;
      }, function () { return null; });
    }
  };

  // The picture is read once into a 512 px copy, so a 12 MP photo never sits in memory at full size.
  $("#dPic").addEventListener("change", function (e) {
    var f = e.target.files && e.target.files[0];
    if (!f) return;
    if (f.size > 8 * 1024 * 1024 || !/^image\/(png|jpeg|webp)$/.test(f.type)) { note = t().pBad; paint(); return; }
    var rd = new FileReader(), im = new Image();   // a data: URL, because the page's rules allow no blob: pictures
    im.onload = function () {
      var k = Math.min(1, 512 / Math.max(im.width, im.height)), c = document.createElement("canvas");
      c.width = Math.max(1, Math.round(im.width * k)); c.height = Math.max(1, Math.round(im.height * k));
      var x = c.getContext("2d"); x.drawImage(im, 0, 0, c.width, c.height);
      img = { w: c.width, h: c.height, data: x.getImageData(0, 0, c.width, c.height).data }; mode = "picture"; note = ""; paint(); KD.redraw();
    };
    im.onerror = rd.onerror = function () { note = t().pBad; paint(); };
    rd.onload = function () { im.src = rd.result; };
    rd.readAsDataURL(f);
  });
  $$("[data-pmode]").forEach(function (b) { b.addEventListener("click", function () { mode = b.dataset.pmode; note = ""; paint(); KD.redraw(); }); });
  $("#dPicOff").addEventListener("click", function () { img = null; note = ""; $("#dPic").value = ""; paint(); KD.redraw(); });
  new MutationObserver(paint).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  paint();
})();
