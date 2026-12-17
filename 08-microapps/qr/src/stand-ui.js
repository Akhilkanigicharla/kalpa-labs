/* Kalpa QR: shop stand card (A6, review + UPI codes) built on the phone and downloaded as SVG for the print shop.
   Same language switch as app.js (localStorage "kq-lang"). No network calls. Telugu/Hindi lines need a native check (12 Dec). */
(function () {
  "use strict";
  var T = {
    en: { standH: "Shop stand for your counter", standP: "One card with your Google review code and a UPI code that works in any UPI app. Download it and print at 100% on A6 card (105 x 148 mm).",
      fShop: "Shop name", fReview: "Google review link", hReview: "Paste the review link from your Google Business Profile.", fStandVpa: "UPI ID",
      standMake: "Make stand card", standDl: "Download stand (SVG for printing)", standScan: "Scan both codes with your own phone before printing.",
      standOrder: "Want it printed on a table stand? Kalpa Labs prints it for ₹399: opens soon.",
      e: { empty: "Please fill this in.", badUrl: "That does not look like a web link.", badVpa: "That does not look like a UPI ID (example: name@okaxis).", tooLong: "That is too long." } },
    te: { standH: "మీ కౌంటర్ కోసం షాప్ స్టాండ్", standP: "మీ గూగుల్ రివ్యూ కోడ్, ఏ UPI యాప్‌తోనైనా పనిచేసే UPI కోడ్ ఒకే కార్డులో. డౌన్‌లోడ్ చేసి A6 కార్డ్ (105 x 148 mm) మీద 100% సైజులో ప్రింట్ చేయండి.",
      fShop: "షాప్ పేరు", fReview: "గూగుల్ రివ్యూ లింక్", hReview: "మీ Google Business Profile నుండి రివ్యూ లింక్ పేస్ట్ చేయండి.", fStandVpa: "UPI ID",
      standMake: "స్టాండ్ కార్డ్ తయారు చేయండి", standDl: "స్టాండ్ డౌన్‌లోడ్ (ప్రింట్ కోసం SVG)", standScan: "ప్రింట్ చేసే ముందు రెండు కోడ్‌లను మీ ఫోన్‌తో స్కాన్ చేయండి.",
      standOrder: "టేబుల్ స్టాండ్ మీద ప్రింట్ కావాలా? Kalpa Labs ₹399కి ప్రింట్ చేస్తుంది: త్వరలో.",
      e: { empty: "దయచేసి ఇది నింపండి.", badUrl: "ఇది వెబ్ లింక్‌లా లేదు.", badVpa: "ఇది UPI IDలా లేదు (ఉదా: name@okaxis).", tooLong: "ఇది చాలా పొడవు." } },
    hi: { standH: "आपके काउंटर के लिए शॉप स्टैंड", standP: "एक कार्ड पर आपका Google रिव्यू कोड और हर UPI ऐप में चलने वाला UPI कोड। डाउनलोड करें और A6 कार्ड (105 x 148 mm) पर 100% साइज़ में प्रिंट करें।",
      fShop: "दुकान का नाम", fReview: "Google रिव्यू लिंक", hReview: "अपनी Google Business Profile से रिव्यू लिंक पेस्ट करें।", fStandVpa: "UPI ID",
      standMake: "स्टैंड कार्ड बनाएँ", standDl: "स्टैंड डाउनलोड (प्रिंट के लिए SVG)", standScan: "प्रिंट से पहले दोनों कोड अपने फ़ोन से स्कैन करें।",
      standOrder: "टेबल स्टैंड पर प्रिंट चाहिए? Kalpa Labs ₹399 में प्रिंट करेगा: जल्द।",
      e: { empty: "कृपया यह भरें।", badUrl: "यह वेब लिंक जैसा नहीं है।", badVpa: "यह UPI ID जैसा नहीं है (उदाहरण: name@okaxis)।", tooLong: "यह बहुत लंबा है।" } }
  };
  function lang() { var l = null; try { l = localStorage.getItem("kq-lang"); } catch (e) { l = null; } return T[l] ? l : "en"; }
  function $(s) { return document.querySelector(s); }
  function paint() {
    var t = T[lang()];
    Array.prototype.forEach.call(document.querySelectorAll("[data-ts]"), function (el) { if (t[el.dataset.ts] != null) el.textContent = t[el.dataset.ts]; });
  }
  var form = $("#standForm"), err = $("#standErr"), url = null;
  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var t = T[lang()], r = KalpaStand.build({ shop: form.shop.value, review: form.review.value, vpa: form.vpa.value });
    if (!r.ok) { err.textContent = t.e[r.error] || t.e.empty; if (form[r.field]) form[r.field].focus(); $("#standOut").classList.add("hidden"); return; }
    err.textContent = "";
    if (url) URL.revokeObjectURL(url);
    url = URL.createObjectURL(new Blob([r.svg], { type: "image/svg+xml" }));
    $("#standImg").src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(r.svg);
    $("#standImg").alt = form.shop.value.trim().slice(0, 40);
    $("#standDl").href = url;
    $("#standOut").classList.remove("hidden");
  });
  Array.prototype.forEach.call(document.querySelectorAll("[data-lang]"), function (b) { b.addEventListener("click", function () { setTimeout(paint, 0); }); });
  paint();
})();
