// Run: node core/guard.test.js   (safety net, miss counter, reminder buttons, reminder templates; no network)
const assert = require("assert");
const G = require("./guard.js");
const RF = require("./reminderflow.js");
const tpl = require("../setups/salon/templates.json");
let n = 0; const ok = (name, fn) => { fn(); n++; console.log("  ✓", name); };
console.log("BotBhai safety net + reminder button tests");

ok("asks for a person in 5 languages → human (before any model)", () => {
  for (const t of ["human", "Talk to a person", "insaan se baat karni hai", "kisi insaan se baat", "manishi tho matladali", "owner ni pilavandi",
    "call me back pls", "malik se baat karao", "మనిషితో మాట్లాడాలి", "యజమాని కావాలి", "इंसान से बात", "मालिक से बात करनी है", "Manishitho matladali", "Insaan se baat"])
    assert.strictEqual(G.pre(t), "human", t);
});
ok("upset customers → angry (Telugu/Hindi script and Latin)", () => {
  for (const t of ["worst service", "pathetic", "bakwas", "ghatiya kaam", "chetta service", "mosam chesaru", "చాలా చెత్త", "बकवास", "धोखा दिया", "I want a refund"])
    assert.strictEqual(G.pre(t), "angry", t);
});
ok("STOP and its everyday forms → stop; 'stop booking' is not an opt-out", () => {
  for (const t of ["STOP", "stop", "Stop.", "unsubscribe", "stop messages please", "dont message me", "messages vaddu", "band karo", "mat bhejo", "ఆపండి", "बंद करो"]) assert.strictEqual(G.pre(t), "stop", t);
  for (const t of ["stop booking", "bus stop near salon?", "can you stop by"]) assert.notStrictEqual(G.pre(t), "stop", t);
});
ok("ordinary booking talk is left to the engine", () => {
  for (const t of ["book haircut tomorrow", "repu 5 ki facial kavali", "price entha", "hi", "", null, "x".repeat(3000)]) assert.strictEqual(G.pre(t), null, String(t).slice(0, 20));
});
ok("a skin problem goes straight to a person", () => { assert.strictEqual(G.pre("I got a rash after the facial"), "human"); });

ok("miss 1 → empathy line + 3 buttons in the customer's language; miss 2 → hand-over; never a third 'didn't get that'", () => {
  for (const lang of ["en", "te", "hi", "tg", "hg", "te-latn"]) {
    const st = { lang }; const miss = [{ type: "unanswered", text: "??" }];
    const a = G.afterTurn(st, miss, { business: "Glow" });
    assert.strictEqual(a.kind, "retry"); assert.strictEqual(a.reply.options.length, 3); assert.ok(a.reply.options.every((o) => o.length <= 20), lang);
    const b = G.afterTurn(st, miss, { business: "Glow" });
    assert.strictEqual(b.kind, "handoff"); assert.ok(/Glow/.test(b.reply.text)); assert.strictEqual(st.misses, 0);
  }
});
ok("an understood turn (or an AI rescue) resets the count", () => {
  const st = { lang: "en" };
  G.afterTurn(st, [{ type: "unanswered" }], {}); assert.strictEqual(st.misses, 1);
  assert.strictEqual(G.afterTurn(st, [{ type: "booking" }], {}), null); assert.strictEqual(st.misses, 0);
  G.afterTurn(st, [{ type: "unanswered" }], {});
  assert.strictEqual(G.afterTurn(st, [{ type: "unanswered" }, { type: "ai_fallback" }], {}), null, "AI rescued it");
});
ok("every line exists in all 5 languages and fills its placeholders", () => {
  for (const lang of G.LANGS) for (const k of ["miss1", "miss2", "human", "angry", "optin", "stale"]) {
    const s = G.say(k, lang, { business: "Glow Studio", hours: "10 AM – 9 PM" });
    assert.ok(s && !/\{\w+\}/.test(s), `${lang}.${k}`);
  }
  assert.ok(/STOP/.test(G.say("optin", "te")) && /2/.test(G.say("optin", "hi")), "opt-in names STOP and the 2 reminders");
  assert.strictEqual(G.say("human", "xx", { business: "B" }), G.say("human", "en", { business: "B" }), "unknown language → English");
});
ok("transcript: last lines only, one line each, customer vs bot marked", () => {
  const rows = Array.from({ length: 15 }, (_, i) => ({ direction: i % 2 ? "out" : "in", body: `line ${i}\nwith newline` }));
  const t = G.transcript(rows, 10).split("\n");
  assert.strictEqual(t.length, 10); assert.ok(t[0].startsWith("🤖 line 5")); assert.ok(t[9].startsWith("👤 line 14 with newline"));
  assert.strictEqual(G.transcript([], 10), "");
});

ok("reminder ref: same booking → same ref; moved booking → new ref; case/spacing of the time doesn't matter", () => {
  const a = RF.ref("919800000001", "2026-12-25", "4:00 PM");
  assert.match(a, /^[0-9a-f]{8}$/); assert.strictEqual(a, RF.ref("919800000001", "2026-12-25", "4:00  pm"));
  assert.notStrictEqual(a, RF.ref("919800000001", "2026-12-25", "5:00 PM")); assert.notStrictEqual(a, RF.ref("919800000002", "2026-12-25", "4:00 PM"));
});
ok("buttons carry R1:<action>:<ref>; a tap is read back; forged payloads are ignored", () => {
  const c = RF.buttonComponents(tpl.day_before, "a1b2c3d4");
  assert.deepStrictEqual(c.map((x) => x.parameters[0].payload), ["R1:confirm:a1b2c3d4", "R1:reschedule:a1b2c3d4", "R1:cancel:a1b2c3d4"]);
  assert.deepStrictEqual(c.map((x) => x.index), ["0", "1", "2"]);
  assert.deepStrictEqual(RF.parseTap({ type: "button", button: { payload: "R1:cancel:a1b2c3d4", text: "Cancel" } }), { action: "cancel", ref: "a1b2c3d4" });
  for (const p of ["R1:delete:a1b2c3d4", "R1:cancel:../../x", "R1:cancel:A1B2C3D4", "", null]) assert.strictEqual(RF.parseTap({ type: "button", button: { payload: p } }), null);
  assert.strictEqual(RF.parseTap({ type: "text", text: { body: "R1:cancel:a1b2c3d4" } }), null, "typed text is not a tap");
  assert.deepStrictEqual(RF.buttonComponents(tpl.after_visit, "a1b2c3d4"), [], "templates without actions get no buttons");
  assert.deepStrictEqual(RF.buttonComponents(tpl.day_before, "bad"), []);
});
ok("engine outcomes: confirm, cancel and reschedule settle the right reminder rows", () => {
  const ref = RF.ref("9198", "2026-12-25", "4:00 PM");
  assert.deepStrictEqual(RF.outcomes("9198", [{ type: "confirmed", booking: { date_iso: "2026-12-25", slot: "4:00 PM" } }]), [{ ref, action: "confirmed" }]);
  assert.deepStrictEqual(RF.outcomes("9198", [{ type: "cancel_booking", booking: { date_iso: "2026-12-25", slot: "4:00 PM" } }]), [{ ref, action: "cancelled" }]);
  assert.deepStrictEqual(RF.outcomes("9198", [{ type: "booking", booking: {}, replaces: { date_iso: "2026-12-25", slot: "4:00 PM" } }]), [{ ref, action: "rescheduled" }]);
  assert.deepStrictEqual(RF.outcomes("9198", [{ type: "booking", booking: {} }]), [], "a first booking settles nothing");
});
ok("owner numbers: per booking, the action counts once even with two reminders", () => {
  const s = RF.summary([{ ref: "a", status: "read", action: "confirmed" }, { ref: "a", status: "delivered" }, { ref: "b", status: "failed" }, { ref: "c", status: "sent", action: "cancelled" }]);
  assert.deepStrictEqual(s, { sent: 4, delivered: 2, read: 1, failed: 1, confirmed: 1, rescheduled: 0, cancelled: 1, no_reply: 1 });
});

ok("reminder templates: 5 languages, params match {{n}}, 3 quick replies ≤ 25 chars, 'held for you' wording", () => {
  for (const key of ["day_before", "two_hours"]) {
    const base = tpl[key]; assert.strictEqual(base.category, "UTILITY"); assert.deepStrictEqual(base.actions, ["confirm", "reschedule", "cancel"]);
    assert.deepStrictEqual(Object.keys(base.variants).sort(), ["hg", "hi", "te", "tg"]);
    const names = new Set();
    for (const lang of ["en", "te", "hi", "tg", "hg"]) {
      const v = RF.variant(base, lang); const nums = (v.body.match(/\{\{(\d+)\}\}/g) || []).map((x) => +x.slice(2, -2));
      assert.deepStrictEqual([...new Set(nums)].sort(), base.params.map((_, i) => i + 1), `${key}.${lang} params`);
      assert.ok(!/^\s*\{\{|\}\}\s*$/.test(v.body), `${key}.${lang}: Meta refuses a body that starts or ends with a parameter`);
      assert.ok(!/\}\}\s*\{\{/.test(v.body), `${key}.${lang}: two parameters side by side`);
      assert.strictEqual(v.buttons.length, 3); assert.ok(v.buttons.every((b) => b.length <= 25), `${key}.${lang} buttons`);
      assert.ok(v.body.length <= 1024); assert.ok(/held|holding|ఉంచాము|रखा|unchamu|rakha/i.test(v.body), `${key}.${lang} says the slot is held`);
      names.add(`${v.name}|${v.language}`);
    }
    assert.strictEqual(names.size, 5, `${key}: each language is its own template (name + language pair)`);
  }
  assert.strictEqual(RF.variant(tpl.day_before, "fr").name, tpl.day_before.name, "unknown language → English template");
});
console.log(`safety net + reminder tests passed (${n})`);
