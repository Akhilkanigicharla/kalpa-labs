// A134: the owner's daily summary (bookings, came, didn't come, money collected) in Telugu or English.
// One file for the server (9 PM push from functions/dayclose.js) and the owner app (copied to web/dist/daysummary.js).
//   summary(bookings, dayIso) → { bookings, came, no_show, open, collected_paise }
//   text(s, lang)             → { title, body }   lang "te" | "en"
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.DaySummary = factory();
})(typeof self !== "undefined" ? self : this, function () {
  var SKIP = { cancelled: 1, rescheduled: 1 };
  function summary(bookings, dayIso) {
    var s = { bookings: 0, came: 0, no_show: 0, open: 0, collected_paise: 0 };
    (bookings || []).forEach(function (b) {
      if (!b || b.date_iso !== dayIso || SKIP[b.status]) return;
      s.bookings++;
      if (b.status === "completed") s.came++; else if (b.status === "no_show") s.no_show++; else s.open++;
      var p = Math.round(Number(b.amount_paise)); if (b.paid_at && p > 0 && p < 1e10) s.collected_paise += p;
    });
    return s;
  }
  function rupees(paise) { return "₹" + Math.round(paise / 100).toLocaleString("en-IN"); }
  function text(s, lang) {
    var te = lang === "te";
    if (!s.bookings) return te ? { title: "ఈరోజు లెక్క", body: "ఈరోజు బుకింగ్‌లు లేవు." } : { title: "Today's summary", body: "No bookings today." };
    var parts = te
      ? ["బుకింగ్‌లు " + s.bookings, "వచ్చినవారు " + s.came, "రానివారు " + s.no_show, "వసూలు " + rupees(s.collected_paise)]
      : [s.bookings + " bookings", s.came + " came", s.no_show + " didn't come", rupees(s.collected_paise) + " collected"];
    var tail = s.open ? (te ? " · ఇంకా గుర్తించనివి " + s.open : " · " + s.open + " not marked yet") : "";
    return { title: te ? "ఈరోజు లెక్క" : "Today's summary", body: parts.join(" · ") + tail };
  }
  return { summary: summary, text: text };
});
