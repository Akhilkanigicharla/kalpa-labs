/*
 * BotBhai time words — Kalpa Labs
 * Customers say the hour the way they speak: "5 ki", "4 baje", "shaam 4", "సాయంత్రం 7 గంటలకు", "7 o'clock".
 * The rule engine reads only "5pm" / "5 pm" as a time. Found on 31 Dec 2026 by booking as a customer: "kal shaam
 * 4 baje" was booked at 7:00 PM (the bare 4 was dropped and "shaam" picked the first evening slot), and "repu 5 ki"
 * lost its 5 without a word. This runs after the spelling normaliser and before the engine and rewrites such an
 * hour as "4 pm", so the engine either books that hour or says it is not free and offers the nearest ones.
 *
 *   normalize("kal shaam 4 baje haircut", { open: 600, close: 1260 }) → "kal 4 pm haircut"
 *   normalize("repu 5 ki gents cutting")                               → "repu 5 pm gents cutting"
 *
 * A bare number ("4", an option number), dates ("22 jan", "18/10"), prices and durations are never touched: the hour
 * needs a time word after it (baje, ki, ku, gantalaku, o'clock) or a day-part word beside it (shaam, udayam, evening).
 * Without a day-part word, a.m. or p.m. is the reading that falls inside the shop's opening hours.
 * Pure, no dependencies, runs in Node and in the browser. Customer text is data: it is only matched, never obeyed.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.BotBhaiTime = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  const PARTS = [
    ["am", "morning|udayam|udayanne|poddunna|poddune|subah|ఉదయం|పొద్దున|పొద్దున్నే|सुबह"],
    ["noon", "afternoon|noon|madhyahnam|madhyanam|madhyaanam|dopahar|మధ్యాహ్నం|दोपहर"],
    ["pm", "evening|night|sayantram|saayantram|sayantra|ratri|shaam|sham|raat|సాయంత్రం|రాత్రి|शाम|रात"],
  ];
  const PART = PARTS.map((p) => p[1]).join("|");
  const MARK = "baje|bje|ki|ku|gantalaku|gantalaki|gantaku|gantaki|o'?clock|oclock|"
    + "గంటలకు|గంటలకి|గంటకు|గంటకి|బజే|बजे";
  const NUM = "(?<![\\d₹.:/\\-])(\\d{1,2})(?:[:.](\\d{2}))?(?![\\d/:%])";
  const SEP = "(?:\\s+(?:ko|ki|lo|ke|ku|at|in the|the))?\\s+";
  // "shaam (ko) 4 (baje)" · "4 (baje) shaam" · "4 baje"
  const RE = [
    new RegExp(`(^|\\s)(${PART})${SEP}${NUM}(?:\\s*(?:${MARK}))?(?=\\s|$|[,.!?])`, "giu"),
    new RegExp(`(^|\\s)${NUM}(?:\\s*(?:${MARK}))?${SEP}(${PART})(?=\\s|$|[,.!?])`, "giu"),
    new RegExp(`(^|\\s)${NUM}\\s*(?:${MARK})(?=\\s|$|[,.!?])`, "giu"),
  ];
  const HAS_AMPM = /\d\s*(?:[:.]\d{2}\s*)?(am|pm|a\.m|p\.m)(?=\s|$|[,.!?])/i;
  const partOf = (w) => { const l = String(w).toLowerCase(); const p = PARTS.find((x) => x[1].split("|").includes(l)); return p ? p[0] : null; };

  // Opening hours as minutes from "Every day 10:00 AM – 9:00 PM"; 10:00 to 21:00 when the text has no two times.
  function hoursOf(cfg) {
    const m = String((cfg && cfg.hours) || "").match(/(\d{1,2})(?::(\d{2}))?\s*(AM|PM)[^\dAP]+(\d{1,2})(?::(\d{2}))?\s*(AM|PM)/i);
    const min = (h, mm, ap) => ((+h % 12) + (/pm/i.test(ap) ? 12 : 0)) * 60 + +(mm || 0);
    return m ? { open: min(m[1], m[2], m[3]), close: min(m[4], m[5], m[6]) } : { open: 600, close: 1260 };
  }

  // Which half of the day an hour with no day word means: the one inside opening hours; if both or neither fit, 9 to 11 is morning.
  function guessHalf(h, mm, o) {
    const am = (h % 12) * 60 + mm, pm = am + 720;
    const inAm = am >= o.open && am <= o.close, inPm = pm >= o.open && pm <= o.close;
    if (inAm !== inPm) return inAm ? "am" : "pm";
    return h >= 9 && h <= 11 ? "am" : "pm";
  }
  // A day word decides the half, except at its edges: "morning 12" is noon, "afternoon 11" is before noon.
  function halfOf(h, mm, part, o) {
    if (part === "am") return h === 12 ? "pm" : "am";
    if (part === "noon") return h === 11 ? "am" : "pm";
    if (part === "pm") return "pm";
    return guessHalf(h, mm, o);
  }
  function clock(h, mm, part, o) {
    h = +h; mm = +(mm || 0);
    if (h > 23 || mm > 59 || (h === 0 && !part)) return null;
    const mins = mm ? ":" + String(mm).padStart(2, "0") : "";
    if (h > 12) return `${h - 12}${mins} pm`; // "18 baje"
    return `${h || 12}${mins} ${halfOf(h, mm, part, o)}`;
  }

  function normalize(text, opts) {
    const raw = String(text == null ? "" : text);
    if (!raw.trim() || raw.length > 2000 || HAS_AMPM.test(raw) || !/\d/.test(raw)) return raw;
    const o = Object.assign({ open: 600, close: 1260 }, opts || {});
    let out = raw, done = false;
    const swap = (lead, h, mm, part) => {
      const c = done ? null : clock(h, mm, partOf(part), o);
      if (!c) return null;
      done = true;
      return `${lead}${c}`;
    };
    out = out.replace(RE[0], (m, lead, part, h, mm) => swap(lead, h, mm, part) || m);
    if (!done) out = out.replace(RE[1], (m, lead, h, mm, part) => swap(lead, h, mm, part) || m);
    if (!done) out = out.replace(RE[2], (m, lead, h, mm) => swap(lead, h, mm, null) || m);
    return out;
  }

  return { normalize, hoursOf, clock };
});
