/*
 * BotBhai spelling normaliser — Kalpa Labs
 * Customers type Telugu and Hindi in Latin letters with no fixed spelling: "kaavaali", "kavali", "kavaali";
 * "chahiye", "chahie", "chaiye"; plus SMS short forms ("tmrw", "pls") and slips ("cancle", "apointment").
 * This runs BEFORE intent matching (core/engine.js) and before any LLM call, so the rule engine sees the
 * spellings it knows. Only Latin-letter words change; Telugu/Hindi script, numbers, codes (REF-AB12), links and
 * anything with a digit stay exactly as typed. Customer text is data: nothing here executes or obeys it.
 *
 * Why: Kusampudi et al. (RANLP 2021) found normalising Telugu-English spellings adds about 2.5 points to intent
 * accuracy; Haptik (arXiv 1812.02914) reports ~95-97 F1 on code-mixed intents. See
 * 01-botbhai/research/salon-booking-research-2026-12-23.md. Method (our own, rule-based, no model):
 *   1. exact short-form / typo table (tmrw → tomorrow, cancle → cancel)
 *   2. a loose phonetic key (aa→a, ee→i, th→t, yy→y, h dropped…) compared with the key of each word the engine
 *      already understands; a match is replaced by that canonical word. Words of 3 letters or fewer never change.
 *
 *   normalize("repu sayanthram 5 ki haircutt kaavaali pls") → "repu sayantram 5 ki haircut kavali please"
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.BotBhaiSpelling = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // 1. Exact forms: SMS short forms and common slips → the word the engine knows.
  const EXACT = {
    tmrw: "tomorrow", tmrrw: "tomorrow", tmro: "tomorrow", tmr: "tomorrow", tomorow: "tomorrow", tommorow: "tomorrow", tommorrow: "tomorrow",
    tomoro: "tomorrow", "2moro": "tomorrow", "2mrw": "tomorrow", "2morrow": "tomorrow", tdy: "today", "2day": "today", tday: "today",
    pls: "please", plz: "please", plss: "please", plzz: "please", plez: "please", pleas: "please", plis: "please",
    cancle: "cancel", cancal: "cancel", cansel: "cancel", cncl: "cancel", kancel: "cancel", cancell: "cancel", cancl: "cancel",
    reshedule: "reschedule", rescedule: "reschedule", reschdule: "reschedule", reschedul: "reschedule", rescheduel: "reschedule", reshdule: "reschedule",
    apointment: "appointment", appoinment: "appointment", apoinment: "appointment", appointmnt: "appointment", apntmnt: "appointment", appoitment: "appointment", appt: "appointment",
    buk: "book", bukk: "book", boook: "book", bokk: "book", buking: "booking", bukking: "booking", boking: "booking", bookin: "booking", bkng: "booking",
    cnfrm: "confirm", confrm: "confirm", conform: "confirm", confirmd: "confirmed", conformed: "confirmed", cnfm: "confirm",
    haircutt: "haircut", hiarcut: "haircut", harecut: "haircut", heircut: "haircut", cuting: "cutting", katting: "cutting", kating: "cutting",
    facil: "facial", fecial: "facial", faical: "facial", feshial: "facial", fescial: "facial", facail: "facial",
    thredding: "threading", threding: "threading", wexing: "waxing", waxng: "waxing", pedicur: "pedicure", menicure: "manicure", manicur: "manicure",
    prise: "price", pric: "price", rete: "rate", rats: "rates",
    mrng: "morning", morng: "morning", mornin: "morning", evng: "evening", evning: "evening", eveng: "evening", aftrnoon: "afternoon", afternun: "afternoon", aftnoon: "afternoon",
    okk: "ok", okey: "ok", okie: "ok", oky: "ok", okkk: "ok",
    nhi: "nahi", nai: "nahi", nahee: "nahi", nahii: "nahi",
    yenta: "entha", yentha: "entha", yellundi: "ellundi", elundi: "ellundi",
  };
  // Whole-message only: short replies that are words elsewhere ("ya" is also Hindi "or").
  const WHOLE = { ya: "yes", yaa: "yes", yeah: "yes", yea: "yes", yup: "yes", yep: "yes", yess: "yes", yesss: "yes", k: "ok", kk: "ok", hmm: "ok" };

  // 2. Words the engine matches (engine.js INTENT / ROMAN / DAYPART / CONFIRM) in their canonical spelling.
  const CANON = ("kavali chahiye cheyyandi cheyyali cheyyi chestara cheppandi matladali marchandi raddu thagginchandi " +
    "repu ellundi ivala sayantram poddunna madhyanam entha ekkada eppudu vastanu avunu sare bagundi ivvandi naaku meeku " +
    "kitna kitne kitni karo kijiye karna karwana mujhe batao bataiye subah shaam dopahar parso haan nahi chahta chahti badlo " +
    "aaunga aaungi aayenge booking appointment tomorrow today morning evening afternoon cancel reschedule confirm " +
    "haircut cutting facial threading waxing pedicure manicure keratin smoothening straightening colouring bleach " +
    "price prices timings address location").split(/\s+/);
  // Plain English words that must never be "corrected" into a canonical word with the same key.
  const KEEP = new Set(("this that there their then than when what with will well wall have here hear more more make made " +
    "some same time tame take does done good great thank thanks today tomorrow kindly please sorry shall should could would " +
    "about after again also back before being both come came call days each even every from just know last late like long " +
    "next need only open over said send sent soon still such sure tell them they very want went were where which while " +
    "your yours ready reach early later").split(/\s+/));

  function key(w) {
    let k = String(w).toLowerCase();
    k = k.replace(/(.)\1+/g, "$1");                     // kaavaali → kavali, cheyyandi → cheyandi
    k = k.replace(/[tdbkgp]h/g, (m) => m[0]).replace(/sh/g, "s").replace(/ch/g, "c").replace(/ph/g, "f");
    k = k.replace(/ee|ii/g, "i").replace(/oo|uu/g, "u").replace(/w/g, "v").replace(/z/g, "j");
    k = k.replace(/(?<=[aeiou])h(?=[aeiou]|$)/g, "");  // chahiye → caiye, kitnaah → kitna
    k = k.replace(/(?<=[aeiou])y(?=[aeiou])/g, "");    // cheyandi → ceandi, caiye → caie
    k = k.replace(/(.)\1+/g, "$1");
    return k;
  }
  const BY_KEY = new Map();
  for (const w of CANON) { const k = key(w); if (!BY_KEY.has(k)) BY_KEY.set(k, w); }

  function squeeze(w) { return w.replace(/(.)\1{2,}/g, "$1$1"); } // "bookkk" → "bookk", "pleeease" → "pleease"

  function fixWord(word) {
    const low = word.toLowerCase();
    if (EXACT[low]) return EXACT[low];
    const sq = squeeze(low);
    if (EXACT[sq]) return EXACT[sq];
    if (CANON.includes(low) || KEEP.has(low) || low.length <= 3) return word;
    const hit = BY_KEY.get(key(low));
    return hit && hit !== low ? hit : word;
  }

  // Latin-letter runs that are whole words (not inside "REF-AB12", "5pm", emails or links) are fixed one by one.
  function normalize(text) {
    const raw = String(text == null ? "" : text);
    if (!raw.trim() || raw.length > 2000) return raw;
    const whole = raw.trim().toLowerCase().replace(/[!.?]+$/, "");
    if (WHOLE[whole]) return WHOLE[whole];
    if (/https?:\/\/|www\.|@/.test(raw)) return raw; // links and addresses go through untouched
    return raw.replace(/(?<![\p{L}\p{N}\-_])([A-Za-z]+)(?![\p{L}\p{N}\-_])/gu, (m) => fixWord(m));
  }

  return { normalize, key, fixWord, CANON, EXACT };
});
