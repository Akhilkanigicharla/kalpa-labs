// A81 "How a booking works": the one model the figure, its readout and its tests read.
// Plain script (no import/export) so build.py can concatenate it into app.js (strict CSP); node reads module.exports.
(function (root) {
  "use strict";
  var SLOTS = ["10:00", "11:00", "12:00", "2:00", "3:00", "4:00"];
  // Labels: Claude draft 5 Dec 2026; K221 (free model) and a Telugu speaker cross-check before go-live.
  var STEPS = [
    { id: "ask", en: "Customer asks on WhatsApp", te: "కస్టమర్ వాట్సాప్‌లో అడుగుతారు" },
    { id: "show", en: "Bot shows free slots", te: "బాట్ ఖాళీ స్లాట్లు చూపిస్తుంది" },
    { id: "pick", en: "Customer picks a time", te: "కస్టమర్ టైమ్ ఎంచుకుంటారు" },
    { id: "lock", en: "Slot locks for them", te: "స్లాట్ వారికి లాక్ అవుతుంది" },
    { id: "owner", en: "Owner sees the booking", te: "ఓనర్‌కి బుకింగ్ కనిపిస్తుంది" },
    { id: "remind", en: "Reminder goes out", te: "రిమైండర్ వెళ్తుంది" },
    { id: "arrive", en: "Customer arrives", te: "కస్టమర్ వస్తారు" },
    { id: "review", en: "Review asked", te: "రివ్యూ అడుగుతాం" }
  ];
  var CAPTION = {
    en: "A slot locks the moment one customer books it, so two people never get the same time.",
    te: "ఒక కస్టమర్ బుక్ చేసిన వెంటనే స్లాట్ లాక్ అవుతుంది, కాబట్టి ఇద్దరికి ఒకే టైమ్ రాదు."
  };
  function start() { return { step: 0, booked: SLOTS.map(function () { return false; }), picked: -1, note: "" }; }
  function copy(s) { return { step: s.step, booked: s.booked.slice(), picked: s.picked, note: s.note }; }
  function firstFree(s) { return s.booked.indexOf(false); }
  function nearest(s, i) {
    for (var d = 1; d < SLOTS.length; d++) {
      if (i + d < SLOTS.length && !s.booked[i + d]) return i + d;
      if (i - d >= 0 && !s.booked[i - d]) return i - d;
    }
    return -1;
  }
  // One tick of the tour: walk the 8 steps; "pick" chooses the first free slot, "lock" books it. A full book starts over.
  function next(s) {
    var n = copy(s); n.note = "";
    n.step = (s.step + 1) % STEPS.length;
    var id = STEPS[n.step].id;
    if (id === "ask" && firstFree(n) < 0) return start();
    if (id === "pick") n.picked = firstFree(n);
    if (id === "lock" && n.picked >= 0) n.booked[n.picked] = true;
    return n;
  }
  // A second customer asks for slot i: refused if taken (the database's unique slot does this in the real bot).
  function ask(s, i) {
    var n = copy(s);
    if (typeof i !== "number" || i < 0 || i >= SLOTS.length || i !== Math.floor(i)) { n.note = "bad"; return n; }
    if (n.booked[i]) { var near = nearest(n, i); n.note = near < 0 ? "full" : "taken:" + SLOTS[near]; return n; }
    n.booked[i] = true; n.picked = i; n.step = 3; n.note = "locked:" + SLOTS[i];
    return n;
  }
  function readout(s) {
    var st = STEPS[s.step], slot = s.picked >= 0 ? SLOTS[s.picked] : "";
    if (s.note.indexOf("taken:") === 0) return { en: "Already booked. Closest free: " + s.note.slice(6), te: "ఇప్పటికే బుక్ అయింది. దగ్గర ఖాళీ: " + s.note.slice(6) };
    if (s.note === "full") return { en: "Every slot is booked today", te: "ఈ రోజు అన్ని స్లాట్లు బుక్ అయ్యాయి" };
    return { en: (s.step + 1) + "/8 · " + st.en + (slot && s.step >= 2 ? " · " + slot : ""), te: st.te };
  }
  var api = { SLOTS: SLOTS, STEPS: STEPS, CAPTION: CAPTION, start: start, next: next, ask: ask, readout: readout, nearest: nearest };
  if (typeof module === "object" && module.exports) module.exports = api; else root.BookingModel = api;
})(this);
