/* Kalpa QR page logic: language, type picker, build + download. Everything runs on the phone; no network calls. */
(function () {
  "use strict";
  var T = {
    en: {
      exClassic: "Classic", exDots: "Dots", exRounded: "Rounded", exColour: "Your colours", exNote: "Examples made by this app.", tr1: "No ads and no scan limit", tr2: "Your logo and colours, checked to scan", tr3: "UPI, Wi-Fi, links and a shop counter stand",
      tagline: "Free QR codes that never expire", lead: "Made on your phone. No account, no trial, nothing sent to us.", theme: "Light or dark theme", ask: "What should the code open?",
      kUrl: "Link", kUpi: "UPI pay", kWifi: "Wi-Fi", kText: "Text", kPhone: "Phone",
      fUrl: "Website link", fVpa: "UPI ID", fName: "Shop or payee name (optional)", fAmount: "Amount in ₹ (optional)",
      hAmount: "Leave empty so the customer types the amount.", fNote: "Note (optional)",
      fSsid: "Wi-Fi name", fSec: "Security", open: "Open (no password)", fPass: "Wi-Fi password", fHidden: "Hidden network",
      fText: "Text", fPhone: "Phone number", fLevel: "Damage protection",
      lvL: "Low (smallest code)", lvM: "Medium (best for most)", lvQ: "High", lvH: "Highest (for print on rough surfaces)",
      clear: "Clear", make: "Make QR code", ready: "Your QR code", png: "Download PNG", svg: "Download SVG",
      forever: "This code works forever. No account, no trial, nothing kept on our servers. Scan it once with your own phone before printing.",
      whyH: "Why Kalpa QR?",
      why1: "Many QR sites make 'dynamic' codes that stop working when a free trial ends, so printed menus and posters break.",
      why2: "Kalpa QR puts the link, UPI ID or Wi-Fi details inside the code itself. It keeps working even if this website is gone.",
      privacy: "Privacy",
      e: { empty: "Please fill this in.", tooLong: "That is too long for one code. Make it shorter.", badUrl: "That does not look like a web link (example: example.com).",
        badVpa: "That does not look like a UPI ID (example: name@okaxis).", badAmount: "Amount must be ₹0.01 to ₹1,00,000, up to 2 decimals.",
        badWifi: "Pick a security type.", shortPass: "Wi-Fi password is too short (WPA needs 8+ characters).", badPhone: "Enter a 10-digit mobile number or +country code.",
        badKind: "Pick a type.", overflow: "Too much text for a QR code. Use less text or a lower protection level." }
    },
    te: {
      exClassic: "సాధారణం", exDots: "చుక్కలు", exRounded: "గుండ్రని", exColour: "మీ రంగులు", exNote: "ఈ యాప్ తయారు చేసిన ఉదాహరణలు.", tr1: "ప్రకటనలు లేవు, స్కాన్ పరిమితి లేదు", tr2: "మీ లోగో, రంగులు, స్కాన్ అవుతుందని తనిఖీ చేసి", tr3: "UPI, Wi-Fi, లింక్‌లు, షాప్ కౌంటర్ స్టాండ్",
      tagline: "ఎప్పటికీ పనిచేసే ఉచిత QR కోడ్‌లు", lead: "మీ ఫోన్‌లోనే తయారవుతుంది. అకౌంట్ లేదు, ట్రయల్ లేదు, మాకు ఏదీ పంపబడదు.", theme: "లైట్ లేదా డార్క్ థీమ్", ask: "కోడ్ స్కాన్ చేస్తే ఏం తెరవాలి?",
      kUrl: "లింక్", kUpi: "UPI చెల్లింపు", kWifi: "Wi-Fi", kText: "టెక్స్ట్", kPhone: "ఫోన్",
      fUrl: "వెబ్‌సైట్ లింక్", fVpa: "UPI ID", fName: "షాప్ లేదా పేరు (ఐచ్ఛికం)", fAmount: "మొత్తం ₹ (ఐచ్ఛికం)",
      hAmount: "ఖాళీగా వదిలితే కస్టమర్ మొత్తం టైప్ చేస్తారు.", fNote: "నోట్ (ఐచ్ఛికం)",
      fSsid: "Wi-Fi పేరు", fSec: "భద్రత", open: "ఓపెన్ (పాస్‌వర్డ్ లేదు)", fPass: "Wi-Fi పాస్‌వర్డ్", fHidden: "దాచిన నెట్‌వర్క్",
      fText: "టెక్స్ట్", fPhone: "ఫోన్ నంబర్", fLevel: "నష్టం నుంచి రక్షణ",
      lvL: "తక్కువ (చిన్న కోడ్)", lvM: "మధ్యస్థం (చాలా వాటికి సరిపోతుంది)", lvQ: "ఎక్కువ", lvH: "అత్యధికం (గరుకు ఉపరితలంపై ప్రింట్‌కు)",
      clear: "తుడిచివేయండి", make: "QR కోడ్ తయారు చేయండి", ready: "మీ QR కోడ్", png: "PNG డౌన్‌లోడ్", svg: "SVG డౌన్‌లోడ్",
      forever: "ఈ కోడ్ ఎప్పటికీ పనిచేస్తుంది. అకౌంట్ లేదు, ట్రయల్ లేదు, మా సర్వర్‌లో ఏదీ ఉంచము. ప్రింట్ చేసే ముందు మీ ఫోన్‌తో ఒకసారి స్కాన్ చేసి చూడండి.",
      whyH: "Kalpa QR ఎందుకు?",
      why1: "చాలా QR సైట్‌ల 'డైనమిక్' కోడ్‌లు ఉచిత ట్రయల్ అయిపోగానే పనిచేయడం ఆగిపోతాయి; ప్రింట్ చేసిన మెనూలు, పోస్టర్లు పాడవుతాయి.",
      why2: "Kalpa QR లింక్, UPI ID లేదా Wi-Fi వివరాలను కోడ్‌లోనే పెడుతుంది. ఈ వెబ్‌సైట్ లేకపోయినా కోడ్ పనిచేస్తుంది.",
      privacy: "గోప్యత",
      e: { empty: "దయచేసి ఇది నింపండి.", tooLong: "ఒక కోడ్‌కు ఇది చాలా పొడవు. తగ్గించండి.", badUrl: "ఇది వెబ్ లింక్‌లా లేదు (ఉదా: example.com).",
        badVpa: "ఇది UPI IDలా లేదు (ఉదా: name@okaxis).", badAmount: "మొత్తం ₹0.01 నుంచి ₹1,00,000 వరకు, 2 దశాంశాల వరకు.",
        badWifi: "భద్రత రకం ఎంచుకోండి.", shortPass: "Wi-Fi పాస్‌వర్డ్ చిన్నది (WPAకి 8+ అక్షరాలు).", badPhone: "10 అంకెల మొబైల్ నంబర్ లేదా +దేశ కోడ్ ఇవ్వండి.",
        badKind: "ఒక రకం ఎంచుకోండి.", overflow: "QR కోడ్‌కు టెక్స్ట్ ఎక్కువైంది. తగ్గించండి లేదా రక్షణ స్థాయి తగ్గించండి." }
    },
    hi: {
      exClassic: "सादा", exDots: "बिंदु", exRounded: "गोल", exColour: "आपके रंग", exNote: "इस ऐप से बने उदाहरण।", tr1: "न विज्ञापन, न स्कैन की सीमा", tr2: "आपका लोगो और रंग, स्कैन की जाँच के साथ", tr3: "UPI, Wi-Fi, लिंक और दुकान का काउंटर स्टैंड",
      tagline: "मुफ़्त QR कोड जो कभी बंद नहीं होते", lead: "आपके फ़ोन पर ही बनता है। न अकाउंट, न ट्रायल, हमें कुछ नहीं भेजा जाता।", theme: "लाइट या डार्क थीम", ask: "कोड स्कैन करने पर क्या खुले?",
      kUrl: "लिंक", kUpi: "UPI भुगतान", kWifi: "Wi-Fi", kText: "टेक्स्ट", kPhone: "फ़ोन",
      fUrl: "वेबसाइट लिंक", fVpa: "UPI ID", fName: "दुकान या नाम (वैकल्पिक)", fAmount: "राशि ₹ (वैकल्पिक)",
      hAmount: "खाली छोड़ें तो ग्राहक राशि खुद लिखेगा।", fNote: "नोट (वैकल्पिक)",
      fSsid: "Wi-Fi नाम", fSec: "सुरक्षा", open: "खुला (पासवर्ड नहीं)", fPass: "Wi-Fi पासवर्ड", fHidden: "छिपा नेटवर्क",
      fText: "टेक्स्ट", fPhone: "फ़ोन नंबर", fLevel: "नुकसान से सुरक्षा",
      lvL: "कम (सबसे छोटा कोड)", lvM: "मध्यम (ज़्यादातर के लिए सही)", lvQ: "ज़्यादा", lvH: "सबसे ज़्यादा (खुरदरी सतह पर प्रिंट के लिए)",
      clear: "मिटाएँ", make: "QR कोड बनाएँ", ready: "आपका QR कोड", png: "PNG डाउनलोड", svg: "SVG डाउनलोड",
      forever: "यह कोड हमेशा चलेगा। न अकाउंट, न ट्रायल, हमारे सर्वर पर कुछ नहीं रखा जाता। प्रिंट से पहले अपने फ़ोन से एक बार स्कैन करके देखें।",
      whyH: "Kalpa QR क्यों?",
      why1: "कई QR साइटों के 'डायनामिक' कोड मुफ़्त ट्रायल ख़त्म होते ही बंद हो जाते हैं, और छपे मेन्यू व पोस्टर बेकार हो जाते हैं।",
      why2: "Kalpa QR लिंक, UPI ID या Wi-Fi जानकारी कोड के अंदर ही रखता है। यह वेबसाइट न रहे तब भी कोड चलता रहेगा।",
      privacy: "गोपनीयता",
      e: { empty: "कृपया यह भरें।", tooLong: "एक कोड के लिए यह बहुत लंबा है। छोटा करें।", badUrl: "यह वेब लिंक जैसा नहीं लगता (उदा: example.com)।",
        badVpa: "यह UPI ID जैसा नहीं लगता (उदा: name@okaxis)।", badAmount: "राशि ₹0.01 से ₹1,00,000 तक, 2 दशमलव तक।",
        badWifi: "सुरक्षा प्रकार चुनें।", shortPass: "Wi-Fi पासवर्ड छोटा है (WPA के लिए 8+ अक्षर)।", badPhone: "10 अंकों का मोबाइल नंबर या +देश कोड डालें।",
        badKind: "एक प्रकार चुनें।", overflow: "QR कोड के लिए टेक्स्ट ज़्यादा है। कम करें या सुरक्षा स्तर घटाएँ।" }
    }
  };
  var $ = function (s) { return document.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode: fine */ } }

  // Nothing saved yet: start in the phone's own language when it is Telugu or Hindi (audit 17 Dec 2026, law L19).
  function phoneLang() { try { var l = String(navigator.language || "").slice(0, 2).toLowerCase(); return T[l] ? l : "en"; } catch (e) { return "en"; } }
  var lang = T[get("kq-lang")] ? get("kq-lang") : phoneLang(), kind = "url";
  var form = $("#form"), err = $("#err");

  function paint() {
    var t = T[lang];
    document.documentElement.lang = lang;
    $$("[data-t]").forEach(function (el) { if (t[el.dataset.t] != null) el.textContent = t[el.dataset.t]; });
    // Icon-only buttons (the theme switch) get their name as an aria-label instead of visible text.
    $$("[data-ta]").forEach(function (el) { if (t[el.dataset.ta] != null) { el.setAttribute("aria-label", t[el.dataset.ta]); el.title = t[el.dataset.ta]; } });
    $$("[data-lang]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.lang === lang)); });
  }
  function pick(k) {
    kind = k; err.textContent = "";
    $$("[data-kind]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.kind === k)); });
    $$("fieldset[data-for]").forEach(function (f) { f.classList.toggle("hidden", f.dataset.for !== k); });
  }
  function fields() {
    var o = {};
    $$("fieldset[data-for='" + kind + "'] [name]").forEach(function (el) { o[el.name] = el.type === "checkbox" ? el.checked : el.value; });
    return o;
  }
  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var t = T[lang], res = KalpaPayload.build(kind, fields());
    var M = window.KlMotion, box = form.querySelector('fieldset[data-for="' + kind + '"]');
    form.querySelectorAll("[aria-invalid]").forEach(function (f) { f.removeAttribute("aria-invalid"); });
    // Motion kit 10: the field to fix shakes, beside the message in words (155-rule standard, 25 Dec 2026).
    if (!res.ok) { err.textContent = t.e[res.error] || t.e.empty; $("#out").classList.add("hidden"); var bad = box && box.querySelector("input:not([type=checkbox]),textarea"); if (bad) { if (M) M.shake(bad); bad.focus(); } return; }
    try { KalpaRender.matrix(res.text, form.level.value); } catch (e) { err.textContent = t.e.overflow; $("#out").classList.add("hidden"); return; }
    err.textContent = "";
    // The picture is made on the first code (no empty <img> in the page: Impeccable "broken picture", 25 Dec 2026).
    var img = $("#qr") || $("#dOk").insertAdjacentElement("beforebegin", Object.assign(document.createElement("img"), { className: "qr", id: "qr", alt: "", width: 320, height: 320 }));
    img.alt = t.ready + ": " + (kind === "wifi" ? (fields().ssid || "") : res.text).slice(0, 120);
    // Never show a Wi-Fi password on screen in the summary line.
    $("#payload").textContent = kind === "wifi" ? res.text.replace(/;P:(?:\\.|[^;\\])*;/, ";P:••••••;") : res.text;
    // 24 Dec 2026: the picture, both downloads and the scan check come from the designer (src/design-ui.js)
    KalpaDesign.show(res.text, form.level.value, t.e.overflow);
    var out = $("#out"); out.classList.remove("hidden"); out.classList.add("rise");
    if (M) { M.check("#readyCheck", false); requestAnimationFrame(function () { M.check("#readyCheck"); }); } // motion kit 7: success tick
    out.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  });
  $$("[data-kind]").forEach(function (b) { b.addEventListener("click", function () { pick(b.dataset.kind); }); });
  $$("[data-lang]").forEach(function (b) { b.addEventListener("click", function () { lang = b.dataset.lang; put("kq-lang", lang); paint(); err.textContent = ""; }); });
  // 24 Dec 2026: white only (Akhil, 23 Dec: white and professional for every product, no black theme). An old saved
  // "dark" choice is cleared so nobody stays on a dark page.
  try { localStorage.removeItem("kq-theme"); } catch (e) { /* private mode */ }
  paint(); pick("url");
  // From the Pro dashboard: ?design=<short link> makes that code and opens the designer on it.
  try {
    var want = new URLSearchParams(location.search).get("design");
    if (want && /^https:\/\/[^\s]{1,200}$/.test(want)) { form.url.value = want; form.requestSubmit(); var dz = $("#design"); if (dz) { dz.open = true; dz.scrollIntoView({ block: "start" }); } }
  } catch (e) { /* old browser: the page just opens as usual */ }
})();
