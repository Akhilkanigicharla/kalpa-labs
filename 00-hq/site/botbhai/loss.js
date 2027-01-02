/* A632 · BotBhai page: the owner's own missed-booking sum, shown before the demo and again beside the prices.
   Akhil, 28 Dec 2026, on the "sell it in one call" reel: "So this for botbhai".
   Rules of this file: only the three numbers the owner types are used; no averages, no defaults, no results promised.
   Nothing typed here is sent anywhere or saved (no fetch, no storage). It also carries the English and Telugu words of
   the parts added with it, because app.js may only shrink (CLAUDE.md rule 7). */
(function () {
  'use strict';
  var WEEKS = 52, MONTHS = 12, MAX_COUNT = 99999, MAX_WORTH = 9999999;

  // Pure sum, also used by the test: returns null until all three are whole numbers that make sense.
  function sum(missed, booked, worth) {
    var ok = [missed, booked, worth].every(function (n) { return Number.isInteger(n) && n >= 0; });
    if (!ok || missed > MAX_COUNT || booked > missed || worth > MAX_WORTH) return null;
    var week = booked * worth;
    return { week: week, month: Math.round(week * WEEKS / MONTHS) };
  }
  // "1,20,000" or "1 200" → 120000; anything that is not a plain whole number → NaN; empty → null.
  function read(text) {
    var t = String(text == null ? '' : text).trim().replace(/[,\s\u00a0]/g, '');
    if (t === '') return null;
    return /^\d{1,9}$/.test(t) ? Number(t) : NaN;
  }

  var WORDS = {
    en: {
      c_h: 'What do missed messages cost your shop?',
      c_p: 'Type your own three numbers. We add no averages and no guesses.',
      c_l1: 'Messages or calls you miss in a week',
      c_l2: 'How many of those would have booked',
      c_l3: 'What one booking is worth to you, in ₹',
      c_m: 'a month, by your own numbers',
      c_note: 'Nothing you type here is sent to us or saved.',
      c_cta: 'Now talk to the AI yourself',
      how: '{b} bookings × ₹{w} = ₹{x} a week. ₹{x} × 52 weeks ÷ 12 months = about ₹{y} a month.',
      e_num: 'Please type whole numbers only.',
      e_more: 'Bookings can\'t be more than the messages you miss.',
      e_big: 'That number is too large for this sum.',
      b_has: 'Your own number from above: about <b>₹{y}</b> a month in missed bookings. Compare it with the plan prices here. BotBhai will not win back every one of them.',
      b_none: 'Not sure what missed messages cost you?',
      b_link: 'Work it out with your own numbers',
      q6: 'Will it replace my staff?',
      a6: 'No. BotBhai answers the first message and books the slot. A customer can ask for a person at any time, messages it could not answer are shown to your staff, and your staff can pause BotBhai on any chat with one tap.',
      q7: 'Where is my customers\' data kept, and for how long?',
      a7: 'In a hosted database that no web page can read. Chat messages are kept for 180 days, and bookings while you are our client. When you stop, we send you an export if you ask and delete the rest within 30 days. We never sell it.',
      q8: 'What happens when it breaks?',
      a8: 'Bookings and prices come from fixed rules and your own details, so they do not depend on the AI. The AI only helps with messages the rules don\'t understand, and a backup AI takes over if the main one fails. If both fail, your customer still gets the normal menu and can ask for a person at any time. You then get an alert, and BotBhai pauses for that chat.',
      q9: "Why not Meta's own AI in the WhatsApp Business app?",
      a9: "If your customers only write to you on WhatsApp and Meta's Business AI does what you need, start there. It works inside the WhatsApp Business app, and you set it up yourself. With BotBhai a person sets it up with your prices and timings, and you write to the same person when they change. BotBhai also answers on your website and Telegram. It is not on WhatsApp yet: that starts once Meta approves your number.",
      q10: 'Are there message fees on top?',
      a10: 'Not today. BotBhai runs on your website and Telegram, and those have no message fees. When WhatsApp starts, Meta bills your own WhatsApp account directly: the first 1,000 replies a month are free, then about ₹0.115 a reply, and about ₹0.115 for each confirmation or reminder, before GST (Meta\'s India rates since 1 October 2026). We add nothing to Meta\'s fees.',
      d_salon: 'Or book a slot in our demo salon, the way your customer would'
    },
    te: {
      c_h: 'మిస్ అయిన మెసేజ్‌ల వల్ల మీ షాప్‌కు ఎంత నష్టం?',
      c_p: 'మీ సొంత మూడు సంఖ్యలు టైప్ చేయండి. మేము ఎలాంటి సగటులు, అంచనాలు కలపము.',
      c_l1: 'వారానికి మీరు మిస్ అయ్యే మెసేజ్‌లు లేదా కాల్స్',
      c_l2: 'వాటిలో ఎన్ని బుకింగ్ అయ్యేవి',
      c_l3: 'ఒక బుకింగ్ విలువ, ₹లో',
      c_m: 'నెలకు, మీ సొంత సంఖ్యల ప్రకారం',
      c_note: 'ఇక్కడ మీరు టైప్ చేసేది మాకు పంపబడదు, సేవ్ కాదు.',
      c_cta: 'ఇప్పుడు AIతో మీరే మాట్లాడి చూడండి',
      how: '{b} బుకింగ్‌లు × ₹{w} = వారానికి ₹{x}. ₹{x} × 52 వారాలు ÷ 12 నెలలు = నెలకు సుమారు ₹{y}.',
      e_num: 'దయచేసి పూర్ణ సంఖ్యలు మాత్రమే టైప్ చేయండి.',
      e_more: 'బుకింగ్‌లు మిస్ అయిన మెసేజ్‌ల కంటే ఎక్కువ ఉండకూడదు.',
      e_big: 'ఈ లెక్కకు ఆ సంఖ్య చాలా పెద్దది.',
      b_has: 'పైన మీ సొంత లెక్క: మిస్ అయిన బుకింగ్‌ల వల్ల నెలకు సుమారు <b>₹{y}</b>. ఇక్కడి ప్లాన్ ధరలతో పోల్చి చూడండి. BotBhai వాటన్నింటినీ తిరిగి తేలేదు.',
      b_none: 'మిస్ అయిన మెసేజ్‌ల నష్టం ఎంతో తెలియదా?',
      b_link: 'మీ సొంత సంఖ్యలతో లెక్కించండి',
      q6: 'ఇది నా సిబ్బంది స్థానంలో వస్తుందా?',
      a6: 'లేదు. BotBhai మొదటి మెసేజ్‌కు జవాబిచ్చి స్లాట్ బుక్ చేస్తుంది. కస్టమర్ ఎప్పుడైనా మనిషిని అడగవచ్చు, అది జవాబివ్వలేని మెసేజ్‌లు మీ సిబ్బందికి కనిపిస్తాయి, వారు ఒక్క ట్యాప్‌తో ఏ చాట్‌లోనైనా BotBhaiని ఆపవచ్చు.',
      q7: 'నా కస్టమర్ల డేటా ఎక్కడ, ఎంత కాలం ఉంటుంది?',
      a7: 'ఏ వెబ్ పేజీ చదవలేని హోస్టెడ్ డేటాబేస్‌లో ఉంటుంది. చాట్ మెసేజ్‌లు 180 రోజులు, బుకింగ్‌లు మీరు మా క్లయింట్‌గా ఉన్నంత కాలం ఉంటాయి. మీరు ఆపినప్పుడు, అడిగితే ఎగుమతి పంపి, మిగతాది 30 రోజుల్లో తొలగిస్తాం. మేము దాన్ని ఎప్పుడూ అమ్మము.',
      q8: 'ఇది పని చేయకపోతే ఏమవుతుంది?',
      a8: 'బుకింగ్‌లు, ధరలు స్థిరమైన నియమాలు, మీ సొంత వివరాల నుండి వస్తాయి, కాబట్టి అవి AI మీద ఆధారపడవు. నియమాలకు అర్థం కాని మెసేజ్‌లకు మాత్రమే AI సాయం చేస్తుంది, ప్రధాన AI విఫలమైతే బ్యాకప్ AI పని చేస్తుంది. రెండూ విఫలమైనా మీ కస్టమర్‌కు సాధారణ మెనూ వస్తుంది, ఎప్పుడైనా మనిషిని అడగవచ్చు. అప్పుడు మీకు అలర్ట్ వస్తుంది, ఆ చాట్‌కు BotBhai ఆగుతుంది.',
      q9: 'WhatsApp Business యాప్‌లో Meta సొంత AI ఉండగా BotBhai ఎందుకు?',
      a9: 'మీ కస్టమర్లు WhatsAppలో మాత్రమే మెసేజ్ చేస్తూ, Meta Business AI మీ అవసరానికి సరిపోతే, దానితోనే మొదలుపెట్టండి. అది WhatsApp Business యాప్‌లో పని చేస్తుంది, సెటప్ మీరే చేసుకోవాలి. BotBhaiలో ఒక మనిషి మీ ధరలు, టైమింగ్స్‌తో సెటప్ చేస్తారు, అవి మారినప్పుడు అదే మనిషికి మీరు రాయవచ్చు. BotBhai మీ వెబ్‌సైట్, Telegramలో కూడా జవాబిస్తుంది. ఇది ఇంకా WhatsAppలో లేదు: Meta మీ నంబర్‌ను ఆమోదించాక మొదలవుతుంది.',
      q10: 'మెసేజ్‌లకు అదనపు ఫీజులు ఉన్నాయా?',
      a10: 'ఇప్పుడు లేవు. BotBhai మీ వెబ్‌సైట్, Telegramలో నడుస్తుంది, వాటికి మెసేజ్ ఫీజులు లేవు. WhatsApp మొదలయ్యాక, Meta మీ సొంత WhatsApp ఖాతాకు నేరుగా బిల్ చేస్తుంది: నెలకు మొదటి 1,000 జవాబులు ఉచితం, తర్వాత ఒక్కో జవాబుకు సుమారు ₹0.115, ప్రతి కన్ఫర్మేషన్ లేదా రిమైండర్‌కు సుమారు ₹0.115, GST అదనం (1 అక్టోబర్ 2026 నుండి Meta ఇండియా రేట్లు). Meta ఫీజులపై మేము ఏమీ కలపము.',
      d_salon: 'లేదా మా డెమో సెలూన్‌లో, మీ కస్టమర్ లాగా, ఒక స్లాట్ బుక్ చేసి చూడండి'
    }
  };

  if (typeof module !== 'undefined' && module.exports) { module.exports = { sum: sum, read: read, WORDS: WORDS }; return; }
  if (typeof document === 'undefined') return;

  var $ = function (id) { return document.getElementById(id); };
  var box = $('loss'); if (!box) return;
  var inMiss = $('lossMiss'), inBook = $('lossBook'), inWorth = $('lossWorth');
  var out = $('lossOut'), big = $('lossMonth'), how = $('lossHow'), err = $('loss-err'), beside = $('lossBeside');
  var fmt = function (n) { return n.toLocaleString('en-IN'); };
  var lang = function () { return document.documentElement.lang === 'te' ? 'te' : 'en'; };
  var W = function (k) { return WORDS[lang()][k]; };
  var fill = function (text, vals) { return text.replace(/\{(\w)\}/g, function (_, k) { return vals[k]; }); };

  function words() { // the fixed words of the added parts, in the page's language
    document.querySelectorAll('[data-lk]').forEach(function (el) { var v = W(el.dataset.lk); if (v != null) el.textContent = v; });
  }
  function besidePrices(result) { // the same number again, next to the plan prices
    if (!beside) return;
    beside.replaceChildren();
    if (result) {
      var parts = W('b_has').split(/<b>|<\/b>/); // our own fixed words; the number goes in as text, never as HTML
      beside.append(parts[0]); var b = document.createElement('b'); b.textContent = fill(parts[1], { y: fmt(result.month) }); beside.append(b, parts[2]);
    } else {
      var a = document.createElement('a'); a.href = '#cost'; a.textContent = W('b_link');
      beside.append(W('b_none') + ' ', a);
    }
    beside.hidden = false;
  }
  function render() {
    var m = read(inMiss.value), b = read(inBook.value), w = read(inWorth.value), msg = '';
    [[inMiss, m], [inBook, b], [inWorth, w]].forEach(function (p) { p[0].removeAttribute('aria-invalid'); });
    var bad = function (el, text) { el.setAttribute('aria-invalid', 'true'); if (!msg) msg = text; };
    if (Number.isNaN(m)) bad(inMiss, W('e_num')); if (Number.isNaN(b)) bad(inBook, W('e_num')); if (Number.isNaN(w)) bad(inWorth, W('e_num'));
    if (!msg && m != null && m > MAX_COUNT) bad(inMiss, W('e_big'));
    if (!msg && w != null && w > MAX_WORTH) bad(inWorth, W('e_big'));
    if (!msg && m != null && b != null && b > m) bad(inBook, W('e_more'));
    err.textContent = msg; err.hidden = !msg;
    var r = !msg && m != null && b != null && w != null ? sum(m, b, w) : null;
    out.hidden = !r;
    if (r) {
      big.textContent = '₹' + fmt(r.month);
      how.textContent = fill(W('how'), { b: fmt(b), w: fmt(w), x: fmt(r.week), y: fmt(r.month) });
    }
    besidePrices(r);
  }
  [inMiss, inBook, inWorth].forEach(function (el) { el.addEventListener('input', render); });
  // app.js sets <html lang> when the language button is pressed; follow it without touching app.js
  new MutationObserver(function () { words(); render(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
  // the demo salon link: the place is on the page, and shows only once a link is put in its data-href
  var salon = $('demoSalon'), to = salon && salon.dataset.href || '';
  if (salon && /^(\/[^\/]|https:\/\/)/.test(to)) { salon.querySelector('a').href = to; salon.hidden = false; }
  words(); render();
})();
