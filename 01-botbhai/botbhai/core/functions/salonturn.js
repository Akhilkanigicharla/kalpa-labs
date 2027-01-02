/*
 * BotBhai booking turn helpers for the WhatsApp webhook (whatsapp.js) — Kalpa Labs
 * Keeps whatsapp.js small: everything that runs before the rule engine (spelling, safety net, reminder taps) and
 * after it (miss counter, hand-over transcript, reminder outcomes, opt-in record, freed slots).
 * Order on every message: reminder tap? → stale tap check → safety net (person / upset / stop) → spelling → time words → engine.
 * The safety net runs before the engine and before any LLM call, so "insaan se baat" never reaches a model.
 */
const Spell = require("../spelling.js");
const Time = require("../timewords.js"); // "4 baje", "5 ki", "shaam 4" → "4 pm" (31 Dec 2026)
const Guard = require("../guard.js");
const RF = require("../reminderflow.js");
const L = require("./_lib.js");

// Engine language code for this message: script first, then the Latin-letter guess, then what the chat used before.
function langFor(raw, detected, state0) {
  if (detected === "te" || detected === "hi") return detected;
  if (detected === "te-latn") return "tg";
  if (detected === "hi-latn") return "hg";
  return Guard.guessLatn(raw) || Guard.langOf(state0 && state0.lang);
}

/*
 * prepare(bot, state0, msg, text, ctx) → { text, kind, final? }
 *   text: what the engine should read; kind: "human" | "angry" | "stop" | "tap" | null
 *   final: a finished turn ({ replies, state, events, lead }) that skips the engine, AI and translation.
 */
function prepare(bot, state0, msg, text, ctx) {
  const now = ctx.nowMs || Date.now(); const lang = langFor(text, ctx.detected, state0);
  const tap = RF.parseTap(msg);
  if (tap) {
    const d = state0.data || {};
    const live = state0.lead && state0.lead.status === "booked" && d.date_iso && RF.ref(ctx.contact, d.date_iso, d.slot) === tap.ref;
    if (!live) return { kind: "tap", final: { replies: [{ text: Guard.say("stale", lang) }], state: Object.assign({}, state0), events: [], lead: null } };
    return { kind: "tap", text: RF.ENGINE_TEXT[tap.action] };
  }
  const step = state0.step >= 0 && bot.config && bot.config.steps ? bot.config.steps[state0.step] : null;
  const freeText = !!(step && (step.type === "name" || step.type === "text" || step.type === "phone"));
  const paused = state0.humanUntil && new Date(state0.humanUntil).getTime() > now;
  const kind = Guard.pre(text);
  if (kind === "stop") return { kind, text: "stop" };                 // the engine's own opt-out path
  if (kind && !paused && !state0.optedOut && !state0.minor && !(freeText && kind === "human")) return { kind, text, final: null, guard: kind };
  return { kind: null, text: freeText ? text : Time.normalize(Spell.normalize(text), Time.hoursOf(bot.config)) };
}

// A person takes over: the engine's own "human" path (lead status, pause timer, alert), with our localised line.
function handOver(bot, state0, kind, meta, cfg0, lang, why) {
  const cfg = Object.assign({}, bot.config, cfg0); // setup defaults (business, hours) under the client's own values
  const s = JSON.parse(JSON.stringify(state0));
  if (s.step >= 0) { if (s.prev) { s.data = s.prev.data; s.lead.status = s.prev.status; } delete s.prev; delete s.rescheduling; s.step = -1; }
  if (s.bridal) s.bridal.asking = null;
  delete s.pending; // a half-asked "cancel? YES" must not read "human" as "keep it"
  s.lang = lang; s.misses = 0;
  const out = bot.handle(s, "human", meta);
  out.replies = [{ text: Guard.say(kind === "angry" ? "angry" : kind === "miss" ? "miss2" : "human", lang, { business: cfg.business, hours: cfg.hours }) }];
  for (const e of out.events) if (e.type === "handoff") e.text = e.text.replace("wants to talk to a person", why);
  out.state.misses = 0;
  return out;
}
const WHY = { human: "asked for a person", angry: "sounds upset", miss: "wasn't understood twice in a row" };

// After the engine (and AI rescue): a miss gets an empathy line + 3 buttons; a second miss in a row goes to a person.
function afterEngine(bot, out, meta, cfg, lang) {
  out.state.lang = out.state.lang || lang;
  const m = Guard.afterTurn(out.state, out.events, Object.assign({}, bot.config, cfg));
  if (!m) return out;
  if (m.kind === "retry") return Object.assign({}, out, { replies: [m.reply], final: true });
  const h = handOver(bot, Object.assign({}, out.state, { humanUntil: null }), "miss", meta, cfg, Guard.langOf(lang), WHY.miss);
  h.events = out.events.filter((e) => e.type === "unanswered").concat(h.events);
  return Object.assign(h, { final: true });
}

// The last lines of the chat for the owner's hand-over alert (oldest first), plus this message.
async function transcript(client, contact, latest) {
  try {
    const rows = await L.db(`messages?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&select=direction,body,created_at&order=created_at.desc&limit=10`);
    const lines = Guard.transcript((rows || []).slice().reverse().concat(latest ? [{ direction: "in", body: latest }] : []), 10);
    return lines ? `\n— last messages —\n${lines}` : "";
  } catch (e) { return ""; } // an alert without the transcript still goes out
}

// After the turn is decided: opt-in record + notice on a new booking, opt-out record, reminder outcomes, freed slots.
async function record(client, contact, out, lang) {
  const now = new Date().toISOString(); const jobs = []; const extra = [];
  const booked = out.events.find((e) => e.type === "booking");
  if (booked) {
    const wording = Guard.say("optin", lang);
    extra.push({ text: wording });
    jobs.push(L.db("consents", { method: "POST", prefer: "return=minimal", body: { client_id: client.id, contact, kind: "reminders", status: "granted", wording, source: "whatsapp_booking", at: now } }));
  }
  if (out.events.some((e) => e.type === "opt_out"))
    jobs.push(L.db("consents", { method: "POST", prefer: "return=minimal", body: { client_id: client.id, contact, kind: "reminders", status: "revoked", wording: "STOP", source: "whatsapp", at: now } }));
  for (const o of RF.outcomes(contact, out.events))
    jobs.push(L.db(`reminder_log?client_id=eq.${client.id}&contact=eq.${L.enc(contact)}&ref=eq.${o.ref}&action=is.null`, { method: "PATCH", prefer: "return=minimal", body: { action: o.action, acted_at: now } }));
  const freed = out.events.filter((e) => e.type === "cancel_booking" || (e.type === "booking" && e.replaces)).map((e) => (e.type === "cancel_booking" ? e.booking : e.replaces));
  for (const f of freed) { // one owner message: add the note to the engine's own cancel / move alert when there is one
    const note = `🔓 ${f.date_iso} ${f.slot} is free again; the bot is offering it to new customers.`;
    const alert = out.events.find((e) => e.type === "notify_owner" && !/is free again/.test(e.text));
    if (alert) alert.text += `\n${note}`; else out.events.push({ type: "notify_owner", text: note });
  }
  await Promise.all(jobs.map((j) => j.catch((e) => console.error("salonturn record", e.message.slice(0, 80)))));
  return extra;
}

// Reminder delivery receipts (Meta status webhooks) → reminder_log.status. Only moves forward: sent → delivered → read.
async function reminderStatuses(statuses) {
  const next = { delivered: "status=eq.sent", read: "status=in.(sent,delivered)", failed: "status=eq.sent" };
  for (const s of (statuses || []).slice(0, 100)) {
    if (!s || !next[s.status] || !/^[\w.=+\-/]{4,200}$/.test(String(s.id || ""))) continue;
    await L.db(`reminder_log?wamid=eq.${L.enc(s.id)}&${next[s.status]}`, { method: "PATCH", prefer: "return=minimal", body: { status: s.status, status_at: new Date().toISOString() } })
      .catch((e) => console.error("reminder status", e.message.slice(0, 80)));
  }
}

module.exports = { prepare, handOver, afterEngine, transcript, record, reminderStatuses, langFor, WHY };
