/*
 * BotBhai reminder buttons — Kalpa Labs
 * The two booking reminders (day before, 2–3 h before) are approved WhatsApp template messages with three quick
 * replies: Confirm / Reschedule / Cancel. Each button carries a payload "R1:<action>:<ref>", where ref names the
 * booking (contact + date + time), so a tap on an old reminder for a booking that has since moved changes nothing.
 * Research (01-botbhai/research/salon-booking-research-2026-12-23.md): reminders cut no-shows (Guy et al. 2012,
 * pooled OR 1.48); more than one reminder helps (BMJ Open 2016); saying the slot is held for them, in their own
 * language, helps (Werner et al. 2023).
 *
 *   ref(contact, date_iso, slot)        → 8 hex characters
 *   variant(tpl, lang)                  → the template to send for a customer language (te / hi / tg / hg / en)
 *   buttonComponents(tpl, ref)          → the "button" components with the payloads, for the send call
 *   parseTap(msg)                       → { action, ref } for a tap on one of these buttons, else null
 *   ENGINE_TEXT[action]                 → the words the rule engine already understands
 */
"use strict";

const ACTIONS = ["confirm", "reschedule", "cancel"];
const ENGINE_TEXT = { confirm: "confirm", reschedule: "reschedule", cancel: "cancel" };
const TAP = /^R1:(confirm|reschedule|cancel):([0-9a-f]{8})$/;

// FNV-1a, 32 bit. Not a secret: the tap already arrives on a signed webhook from the same customer's number.
function ref(contact, dateIso, slot) {
  let h = 0x811c9dc5;
  for (const ch of `${contact}|${dateIso}|${String(slot || "").toUpperCase().replace(/\s+/g, " ").trim()}`) {
    h ^= ch.codePointAt(0); h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, "0");
}

// templates.json entry → the version for this language. A variant may change name, language, body and buttons;
// everything else (params order, category, card) stays the base template's.
function variant(tpl, lang) {
  if (!tpl) return null;
  const v = tpl.variants && tpl.variants[lang];
  return v ? Object.assign({}, tpl, v, { variants: undefined }) : tpl;
}

function buttonComponents(tpl, r) {
  if (!tpl || !Array.isArray(tpl.actions) || !/^[0-9a-f]{8}$/.test(String(r))) return [];
  return tpl.actions.slice(0, 3).filter((a) => ACTIONS.includes(a)).map((a, i) => ({
    type: "button", sub_type: "quick_reply", index: String(i), parameters: [{ type: "payload", payload: `R1:${a}:${r}` }] }));
}

function parseTap(msg) {
  if (!msg || msg.type !== "button" || !msg.button) return null;
  const m = TAP.exec(String(msg.button.payload || ""));
  return m ? { action: m[1], ref: m[2] } : null;
}

// Which reminder_log rows an engine turn settles, and how: confirm / cancel / reschedule (old booking's ref).
function outcomes(contact, events) {
  const out = [];
  for (const e of events || []) {
    const b = e.booking || {};
    if (e.type === "confirmed" && b.date_iso) out.push({ ref: ref(contact, b.date_iso, b.slot), action: "confirmed" });
    if (e.type === "cancel_booking" && b.date_iso) out.push({ ref: ref(contact, b.date_iso, b.slot), action: "cancelled" });
    if (e.type === "booking" && e.replaces && e.replaces.date_iso) out.push({ ref: ref(contact, e.replaces.date_iso, e.replaces.slot), action: "rescheduled" });
  }
  return out;
}

// Owner dashboard numbers from reminder_log rows (one row per reminder sent).
function summary(rows) {
  const s = { sent: 0, delivered: 0, read: 0, failed: 0, confirmed: 0, rescheduled: 0, cancelled: 0, no_reply: 0 };
  const acted = new Map();
  for (const r of rows || []) {
    s.sent++;
    if (r.status === "delivered" || r.status === "read") s.delivered++;
    if (r.status === "read") s.read++;
    if (r.status === "failed") s.failed++;
    if (!acted.has(r.ref) || r.action) acted.set(r.ref, r.action || acted.get(r.ref) || null);
  }
  for (const a of acted.values()) { if (a && s[a] !== undefined) s[a]++; else s.no_reply++; }
  return s;
}

module.exports = { ACTIONS, ENGINE_TEXT, ref, variant, buttonComponents, parseTap, outcomes, summary };
