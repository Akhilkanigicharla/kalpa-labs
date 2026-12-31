/*
 * BotBhai sample salon: one customer turn in the browser — Kalpa Labs
 * The same order the WhatsApp webhook uses (core/functions/salonturn.js): safety net (person / upset / stop) →
 * spelling → time words → rule engine → after-turn net (first miss: 3 buttons, second miss in a row: a person).
 * No model, no network: a visitor's messages never leave the page. demo.test.js checks that every reply here equals
 * the server's reply for the same conversation, so the sample cannot drift from what a real shop gets.
 */
(function (root, factory) {
  const core = (name) => require("../../core/" + name + ".js");
  if (typeof module === "object" && module.exports) module.exports = factory(core("guard"), core("spelling"), core("timewords"));
  else root.BotBhaiTurn = factory(root.BotBhaiGuard, root.BotBhaiSpelling, root.BotBhaiTime);
})(typeof self !== "undefined" ? self : this, function (Guard, Spell, Time) {
  "use strict";
  const WHY = { human: "asked for a person", angry: "sounds upset", miss: "wasn't understood twice in a row" };
  const langFor = (raw, state0) => Guard.guessLatn(raw) || Guard.langOf(state0 && state0.lang);
  const scriptLang = (raw) => (/[\u0C00-\u0C7F]/.test(raw) ? "te" : /[\u0900-\u097F]/.test(raw) ? "hi" : null);

  function handOver(bot, state0, kind, meta, lang) {
    const cfg = bot.config; const s = JSON.parse(JSON.stringify(state0));
    if (s.step >= 0) { if (s.prev) { s.data = s.prev.data; s.lead.status = s.prev.status; } delete s.prev; delete s.rescheduling; s.step = -1; }
    if (s.bridal) s.bridal.asking = null;
    delete s.pending; s.lang = lang; s.misses = 0;
    const out = bot.handle(s, "human", meta);
    out.replies = [{ text: Guard.say(kind === "angry" ? "angry" : kind === "miss" ? "miss2" : "human", lang, { business: cfg.business, hours: cfg.hours }) }];
    for (const e of out.events) if (e.type === "handoff") e.text = e.text.replace("wants to talk to a person", WHY[kind]);
    out.state.misses = 0;
    return out;
  }

  // True while the bot must not hand over on a guard word: a person already has the chat, the customer said STOP,
  // the visitor is under 18, or the bot has just asked for free text such as a name ("Human" can be a name).
  function holds(bot, state0, kind, now) {
    const step = state0.step >= 0 && bot.config.steps ? bot.config.steps[state0.step] : null;
    const freeText = !!step && ["name", "text", "phone"].includes(step.type);
    const paused = !!state0.humanUntil && new Date(state0.humanUntil).getTime() > now;
    return { freeText, stay: paused || !!state0.optedOut || !!state0.minor || (freeText && kind === "human") };
  }
  // What the engine is given: STOP as is, free text as typed, everything else after spelling and time words.
  function wording(bot, raw, kind, freeText) {
    if (kind === "stop") return "stop";
    if (freeText) return raw;
    return Time.normalize(Spell.normalize(raw), Time.hoursOf(bot.config));
  }
  // After the engine: nothing to add, the three retry buttons on a first miss, or a person on the second miss in a row.
  function afterEngine(bot, out, meta, lang) {
    const m = Guard.afterTurn(out.state, out.events, bot.config);
    if (!m) return out;
    if (m.kind === "retry") return Object.assign({}, out, { replies: [m.reply] });
    const h = handOver(bot, Object.assign({}, out.state, { humanUntil: null }), "miss", meta, Guard.langOf(lang));
    h.events = out.events.filter((e) => e.type === "unanswered").concat(h.events);
    return h;
  }
  // turn(bot, state, text, { now, busy }) → { replies, state, events, lead }
  function turn(bot, state0, text, meta) {
    const raw = String(text == null ? "" : text).slice(0, 2000);
    const lang = scriptLang(raw) || langFor(raw, state0);
    const kind = Guard.pre(raw);
    const hold = holds(bot, state0, kind, (meta.now || new Date()).getTime());
    if (kind && kind !== "stop" && !hold.stay) return handOver(bot, state0, kind, meta, lang);
    const out = bot.handle(state0, wording(bot, raw, kind, hold.freeText), meta);
    out.state.lang = out.state.lang || lang;
    return afterEngine(bot, out, meta, lang);
  }
  return { turn, WHY };
});
