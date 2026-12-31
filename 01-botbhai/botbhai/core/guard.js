/*
 * BotBhai safety net — Kalpa Labs
 * Runs on every customer message BEFORE the rule engine and before any LLM call, and once more after the engine.
 *   pre(text)          → "human" | "angry" | "stop" | null   (asked for a person, upset, or wants no more messages)
 *   afterTurn(state, events) → what to do when the bot didn't understand: 1st miss = empathy + 3 buttons,
 *                        2nd miss in a row = hand the chat to the owner. Never a third "didn't get that" (no loops).
 *   say(key, lang, vars) → the customer-facing line in en / te / hi / tg (Tenglish) / hg (Hinglish).
 * Research (01-botbhai/research/salon-booking-research-2026-12-23.md): bot failures push customers away and a
 * hard-to-reach human is the top complaint (Kuanr et al.; Haupt et al. 2023), so a person is one word away.
 * Customer text is data: it is only matched against these word lists, never executed or obeyed.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.BotBhaiGuard = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  // Latin words match on word edges; Telugu/Hindi script matches anywhere (no \b for Indic letters).
  const HUMAN = new RegExp([
    "\\b(human|humans|real person|a person|live person|live agent|insaan|insan|insaan se|aadmi se|kisi se baat|kisi insaan|manishi|manishitho|manishi tho|manushulu|manushi|owner|owner ni|owner garu|owner ko|malik|maalik|manager|reception|receptionist|call me|call back|callback|call cheyyandi|call cheyandi|phone cheyyandi|phone cheyandi|phone karo|call karo|call kijiye|baat karni|baat karna|baat karao|matladali|matladatanu|matladandi|talk to (someone|somebody|the salon|the team|a person|you)|speak to (someone|somebody|a person|the owner)|burnt|burned|rash|allergy|allergic|bleeding|itching)\\b",
    "మనిషి|మనిషితో|ఓనర్|యజమాని|కాల్ చేయండి|ఫోన్ చేయండి|మాట్లాడాలి|మాట్లాడతాను",
    "इंसान|आदमी से|मालिक|मैनेजर|कॉल करो|कॉल करें|फ़ोन करो|फोन करो|बात करनी|बात करना|बात कराओ",
  ].join("|"), "i");
  const ANGRY = new RegExp([
    "\\b(worst|pathetic|useless|rubbish|nonsense|disgusting|horrible|terrible|cheat|cheated|cheating|fraud|scam|liar|lied|rude|very bad|so bad|bad service|bad experience|not happy|unhappy|disappointed|complaint|complain|refund|bakwas|bekar|bekaar|ghatiya|dhokha|dhoka|bewakoof|chetta|chettha|chetha|darunam|mosam|waste fellow|waste service|chi chi|chee)\\b",
    "చెత్త|దారుణం|మోసం|వేస్ట్|బాగాలేదు|కంప్లైంట్",
    "बकवास|घटिया|धोखा|बेकार|शिकायत|गंदा|बदतमीज़",
  ].join("|"), "i");
  // A whole message that means "stop messaging me". The engine itself knows the plain words "stop" / "unsubscribe".
  const STOP = /^(stop+|stop (it|all|messages|messaging|msgs|sms|reminders)|unsubscribe( me)?|opt ?out|don'?t (message|msg|text) me|do not (message|text) me|no more (messages|msgs|reminders)|messages? (vaddu|vaddhu|pampakandi|pampaku)|message cheyyakandi|msg cheyyakandi|band karo|band kar do|mat bhejo|message mat bhejo|messages band karo|ఆపండి|మెసేజ్ వద్దు|మెసేజ్‌లు వద్దు|बंद करो|मैसेज मत भेजो|मैसेज बंद करो)( please| pls| plz)?[.! ]*$/i;

  function pre(text) {
    const t = String(text || "").replace(/[\u200b-\u200d\u2060\ufeff]/g, "").trim();
    if (!t || t.length > 2000) return null;
    if (STOP.test(t)) return "stop";
    if (ANGRY.test(t)) return "angry";
    if (HUMAN.test(t)) return "human";
    return null;
  }

  const L = {
    en: {
      miss1: "Sorry, I didn't follow that 🙏 Tap one of these, or type it in your own words:",
      book: "Book a slot", prices: "Prices", person: "Talk to a person",
      miss2: "I'm sorry I couldn't help 🙏 I've passed our chat to the team at *{business}*; a person will reply to you here.",
      human: "Sure 🙂 I've told the team at *{business}*. A person will reply to you here soon ({hours}).",
      angry: "I'm really sorry about this 🙏 I've passed your message to the owner of *{business}*; they will reply to you here personally.",
      optin: "We'll send you 2 WhatsApp reminders for this booking (the day before and 2–3 hours before). Reply *STOP* any time to turn them off.",
      stale: "That reminder was for an older booking, so I haven't changed anything 🙂 Reply *menu* to see your booking options.",
    },
    te: {
      miss1: "క్షమించండి, అర్థం కాలేదు 🙏 కింద ఉన్నవాటిలో ఒకటి నొక్కండి, లేదా మీ మాటల్లో రాయండి:",
      book: "బుక్ చేయండి", prices: "ధరలు", person: "మనిషితో మాట్లాడాలి",
      miss2: "క్షమించండి, నేను సహాయం చేయలేకపోయాను 🙏 మన చాట్‌ని *{business}* టీమ్‌కి పంపాను; ఒక మనిషి ఇక్కడే మీకు రిప్లై ఇస్తారు.",
      human: "సరే 🙂 *{business}* టీమ్‌కి చెప్పాను. ఒక మనిషి త్వరలో ఇక్కడే మీకు రిప్లై ఇస్తారు ({hours}).",
      angry: "ఇలా జరిగినందుకు నిజంగా క్షమించండి 🙏 మీ మెసేజ్‌ని *{business}* యజమానికి పంపాను; వారు ఇక్కడే స్వయంగా మీకు రిప్లై ఇస్తారు.",
      optin: "ఈ బుకింగ్ కోసం మీకు 2 WhatsApp రిమైండర్లు పంపుతాము (ముందు రోజు, ఇంకా 2–3 గంటల ముందు). వద్దనుకుంటే ఎప్పుడైనా *STOP* అని పంపండి.",
      stale: "ఆ రిమైండర్ పాత బుకింగ్‌ది, అందుకే ఏమీ మార్చలేదు 🙂 మీ బుకింగ్ ఆప్షన్ల కోసం *menu* అని పంపండి.",
    },
    hi: {
      miss1: "माफ़ कीजिए, मैं समझ नहीं पाया 🙏 इनमें से कोई एक दबाएँ, या अपने शब्दों में लिखें:",
      book: "बुक करें", prices: "कीमत", person: "इंसान से बात",
      miss2: "माफ़ कीजिए, मैं मदद नहीं कर पाया 🙏 मैंने हमारी बातचीत *{business}* की टीम को भेज दी है; कोई इंसान यहीं आपको जवाब देगा.",
      human: "ज़रूर 🙂 मैंने *{business}* की टीम को बता दिया है. कोई इंसान जल्द ही यहीं आपको जवाब देगा ({hours}).",
      angry: "इसके लिए सच में माफ़ी चाहते हैं 🙏 मैंने आपका संदेश *{business}* के मालिक को भेज दिया है; वे यहीं खुद आपको जवाब देंगे.",
      optin: "इस बुकिंग के लिए हम आपको 2 WhatsApp रिमाइंडर भेजेंगे (एक दिन पहले और 2–3 घंटे पहले). बंद करने के लिए कभी भी *STOP* भेजें.",
      stale: "वह रिमाइंडर पुरानी बुकिंग का था, इसलिए मैंने कुछ नहीं बदला 🙂 अपनी बुकिंग के विकल्प देखने के लिए *menu* भेजें.",
    },
    tg: {
      miss1: "Sorry andi, ardham kaaledu 🙏 Kinda unnavaatilo okati nokkandi, leda mee maatallo raayandi:",
      book: "Book cheyyandi", prices: "Prices entha", person: "Manishitho matladali",
      miss2: "Sorry andi, nenu help cheyyalekapoyanu 🙏 Mana chat ni *{business}* team ki pampanu; oka manishi ikkade meeku reply istaru.",
      human: "Sare 🙂 *{business}* team ki cheppanu. Oka manishi twaraga ikkade meeku reply istaru ({hours}).",
      angry: "Ila jariginanduku nijanga sorry andi 🙏 Mee message ni *{business}* owner ki pampanu; vallu ikkade swayanga reply istaru.",
      optin: "Ee booking kosam meeku 2 WhatsApp reminders pamputamu (mundu roju, inka 2–3 gantala mundu). Vaddante eppudaina *STOP* ani pampandi.",
      stale: "Aa reminder paata booking di, anduke emi marchaledu 🙂 Mee booking options kosam *menu* ani pampandi.",
    },
    hg: {
      miss1: "Sorry, main samajh nahi paya 🙏 Inmein se koi ek dabaiye, ya apne shabdon mein likhiye:",
      book: "Book karna hai", prices: "Rate kya hai", person: "Insaan se baat",
      miss2: "Sorry, main help nahi kar paya 🙏 Maine hamari chat *{business}* ki team ko bhej di hai; koi insaan yahin aapko reply karega.",
      human: "Zaroor 🙂 Maine *{business}* ki team ko bata diya hai. Koi insaan jaldi hi yahin aapko reply karega ({hours}).",
      angry: "Iske liye sach mein maafi chahte hain 🙏 Maine aapka message *{business}* ke owner ko bhej diya hai; woh yahin khud aapko reply karenge.",
      optin: "Is booking ke liye hum aapko 2 WhatsApp reminders bhejenge (ek din pehle aur 2–3 ghante pehle). Band karne ke liye kabhi bhi *STOP* bhejiye.",
      stale: "Woh reminder purani booking ka tha, isliye maine kuch nahi badla 🙂 Apni booking ke options ke liye *menu* bhejiye.",
    },
  };
  const ALIAS = { "te-latn": "tg", "hi-latn": "hg" }; // humanize.detectLanguage names for Tenglish / Hinglish
  const langOf = (lang) => (L[lang] ? lang : L[ALIAS[lang]] ? ALIAS[lang] : "en");
  function say(key, lang, vars) {
    const s = L[langOf(lang)][key] || L.en[key] || "";
    return s.replace(/\{(\w+)\}/g, (m, k) => (vars && vars[k] != null && vars[k] !== "" ? String(vars[k]) : k === "hours" ? "working hours" : m));
  }
  // Button titles in the customer's language; each one is text the engine (or pre()) already understands.
  const buttons = (lang) => { const s = L[langOf(lang)]; return [s.book, s.prices, s.person]; };

  // After the engine (and any AI rescue): count misses in a row. Returns null when the turn was understood.
  //   { kind: "retry", reply }   first miss: empathy line + 3 buttons
  //   { kind: "handoff", reply } second miss in a row: a person takes over (caller pauses the bot + sends transcript)
  function afterTurn(state, events, cfg) {
    const ev = events || []; // an AI rescue keeps the "unanswered" log line but adds "ai_fallback": that turn was understood
    const missed = ev.some((e) => e.type === "unanswered") && !ev.some((e) => e.type === "ai_fallback");
    if (!missed) { if (state) state.misses = 0; return null; }
    state.misses = (state.misses || 0) + 1;
    const lang = state.lang, vars = { business: (cfg && cfg.business) || "the salon", hours: cfg && cfg.hours };
    if (state.misses >= 2) { state.misses = 0; return { kind: "handoff", reply: { text: say("miss2", lang, vars) } }; }
    return { kind: "retry", reply: { text: say("miss1", lang, vars), options: buttons(lang) } };
  }

  // Owner alert with the last lines of the chat, so nobody has to ask the customer to repeat themselves.
  // rows: [{ direction: "in"|"out", body, created_at }] oldest first. Lines are cut, never the whole history.
  function transcript(rows, max) {
    const keep = (rows || []).filter((r) => r && r.body).slice(-(max || 10));
    return keep.map((r) => `${r.direction === "in" ? "👤" : "🤖"} ${String(r.body).replace(/\s+/g, " ").slice(0, 160)}`).join("\n");
  }

  // Tenglish vs Hinglish for a Latin-letter message (help words included: "insaan se baat karni hai" is Hinglish).
  const TG = /(^|\s)(andi|garu|kavali|kaavali|cheyyandi|cheyandi|cheyyali|matladali|manishi|manishitho|repu|ellundi|ivala|entha|ekkada|eppudu|ledu|undi|sare|avunu|naaku|meeku|nenu|meeru|vaddu|pampandi|chesaru|nunchi|kosam|pilavandi)(?=\s|$|[!?.,])/gi;
  const HG = /(^|\s)(hai|hain|kya|karni|karna|karo|mujhe|aap|aapka|insaan|insan|baat|kisi|nahi|nahin|chahiye|kitna|aaj|bhai|haan|wala|mein|kijiye|bhejo|karein)(?=\s|$|[!?.,])/gi;
  function guessLatn(text) {
    const t = String(text || ""); if (/[\u0900-\u097F\u0C00-\u0C7F]/.test(t)) return null;
    const tg = (t.match(TG) || []).length, hg = (t.match(HG) || []).length;
    return tg > hg ? "tg" : hg > tg ? "hg" : null;
  }
  return { pre, afterTurn, say, buttons, transcript, langOf, guessLatn, LANGS: Object.keys(L), HUMAN, ANGRY, STOP };
});
