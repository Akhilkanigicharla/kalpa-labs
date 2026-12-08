// A155 growth agents: consent gate, lead follow-up, referral/review, owner-approved posts, owner growth inbox.
"use strict";
const assert = require("assert");
const G = require("./growth.js");

const H = 3.6e6, D = 24 * H;
// 2026-12-08 12:00 IST = 06:30 UTC (inside polite hours)
const NOON = Date.UTC(2026, 11, 8, 6, 30);
const NIGHT = Date.UTC(2026, 11, 8, 17, 0); // 22:30 IST
let n = 0; const t = (name, fn) => { fn(); n++; };

// ---------- consent gate
const lead = (over = {}) => Object.assign({ contact: "919876543210", optedOut: false, consent: { whatsapp: true, source: "meta_form", at: NOON - H }, marketing: { optIn: false, sent: [] }, lastInboundMs: 0 }, over);

t("STOP blocks every purpose, even transactional", () => {
  for (const p of G.PURPOSES) assert.strictEqual(G.canMessage(lead({ optedOut: true }), p, NOON).ok, false);
  assert.strictEqual(G.canMessage(lead({ optedOut: true }), "lead_followup", NOON).reason, "opted_out");
});
t("unknown purpose refused", () => assert.strictEqual(G.canMessage(lead(), "blast", NOON).reason, "unknown_purpose"));
t("lead follow-up needs a recorded WhatsApp consent with source + time", () => {
  assert.strictEqual(G.canMessage(lead({ consent: null }), "lead_followup", NOON).reason, "no_consent");
  assert.strictEqual(G.canMessage(lead({ consent: { whatsapp: true } }), "lead_followup", NOON).reason, "no_consent");
  assert.strictEqual(G.canMessage(lead(), "lead_followup", NOON).ok, true);
});
t("outside the 24 h window a template is required; inside, free text", () => {
  assert.strictEqual(G.canMessage(lead(), "lead_followup", NOON).via, "template");
  assert.strictEqual(G.canMessage(lead({ lastInboundMs: NOON - 2 * H }), "lead_followup", NOON).via, "session");
});
t("polite hours: nothing outbound at 22:30 IST unless the customer just wrote", () => {
  assert.strictEqual(G.canMessage(lead(), "lead_followup", NIGHT).reason, "quiet_hours");
  assert.strictEqual(G.canMessage(lead({ lastInboundMs: NIGHT - 60000 }), "lead_followup", NIGHT).ok, true);
});
t("referral (marketing) needs a marketing opt-in and max 2 a month", () => {
  assert.strictEqual(G.canMessage(lead(), "referral", NOON).reason, "no_marketing_optin");
  const m = { optIn: true, at: NOON - 40 * D, sent: [NOON - 3 * D, NOON - 10 * D] };
  assert.strictEqual(G.canMessage(lead({ marketing: m }), "referral", NOON).reason, "monthly_cap");
  m.sent = [NOON - 3 * D, NOON - 31 * D];
  assert.strictEqual(G.canMessage(lead({ marketing: m }), "referral", NOON).ok, true);
});
t("review ask is a service message for completed visits: needs consent, no marketing opt-in", () => {
  const r = G.canMessage(lead({ consent: { whatsapp: true, source: "booking", at: NOON - D } }), "review", NOON);
  assert.strictEqual(r.ok, true);
});
t("hostile input: missing fields never throw and never allow", () => {
  for (const bad of [null, undefined, {}, { optedOut: "no" }, "x"]) assert.strictEqual(G.canMessage(bad, "lead_followup", NOON).ok, false);
});

// ---------- new-customer agent: ad lead follow-up
t("fresh lead: instant hello, then day 1, day 3, then stop", () => {
  const l = lead({ createdMs: NOON - 2 * 60000, followups: {} });
  assert.deepStrictEqual(G.leadFollowups(l, NOON), ["instant"]);
  l.followups.instant = NOON;
  assert.deepStrictEqual(G.leadFollowups(l, NOON + 25 * H), ["day1"]);
  l.followups.day1 = NOON + 25 * H;
  assert.deepStrictEqual(G.leadFollowups(l, NOON + 3 * D + H), ["day3"]);
  l.followups.day3 = 1;
  assert.deepStrictEqual(G.leadFollowups(l, NOON + 10 * D), []);
});
t("follow-ups stop once the lead replies, books or says STOP", () => {
  const base = { createdMs: NOON - 25 * H, followups: { instant: 1 } };
  assert.deepStrictEqual(G.leadFollowups(lead(Object.assign({ status: "booked" }, base)), NOON), []);
  assert.deepStrictEqual(G.leadFollowups(lead(Object.assign({ lastInboundMs: NOON - 20 * H }, base)), NOON), []);
  assert.deepStrictEqual(G.leadFollowups(lead(Object.assign({ optedOut: true }, base)), NOON), []);
});
t("a stale lead (> 1 h old, never greeted) gets no 'instant' message", () => {
  assert.deepStrictEqual(G.leadFollowups(lead({ createdMs: NOON - 3 * H, followups: {} }), NOON), []);
});

// ---------- texts: 5 languages, no incentive for reviews
t("every message exists in en, te, hi, tenglish, hinglish", () => {
  for (const k of ["instant", "day1", "day3", "referral", "review"]) for (const lang of G.LANGS) {
    const s = G.text(k, lang, { business: "Glow Salon", name: "Ravi", link: "https://g.page/r/x", code: "GLOW7" });
    assert.ok(s && s.length > 10 && !/\{\w+\}/.test(s), k + " " + lang);
    assert.ok(/STOP/.test(s) || k === "review" || k === "instant", "opt-out hint in " + k + " " + lang);
  }
  assert.ok(/[ఀ-౿]/.test(G.text("day1", "te", {})), "Telugu script");
  assert.ok(/[ऀ-ॿ]/.test(G.text("day1", "hi", {})), "Hindi script");
});
t("review asks never offer a reward or filter happy customers (Google review policy)", () => {
  for (const lang of G.LANGS) assert.ok(!/discount|free|off|reward|if you liked|నచ్చితే|पसंद आया तो/i.test(G.text("review", lang, { business: "B", link: "L" })));
});
t("unknown language falls back to English", () => assert.strictEqual(G.text("day1", "fr", { business: "B" }), G.text("day1", "en", { business: "B" })));

// ---------- social media agent: owner approves every post
const post = (over = {}) => Object.assign({ id: "p1", vertical: "salon", caption: "Bridal makeup slots open this Sunday", media: "a.jpg", state: "draft" }, over);
t("draft → approve → publishable; nothing publishes without owner OK", () => {
  const p = post();
  assert.strictEqual(G.publishable(p, NOON).ok, false);
  const a = G.approvePost(p, "owner:9198", NOON);
  assert.strictEqual(a.state, "approved"); assert.strictEqual(G.publishable(a, NOON).ok, true);
});
t("editing after approval needs a fresh OK", () => {
  const a = G.approvePost(post(), "owner:9198", NOON);
  const edited = Object.assign({}, a, { caption: a.caption + "!" });
  assert.strictEqual(G.publishable(edited, NOON).reason, "changed_after_approval");
});
t("only the owner/staff role can approve; agents cannot approve their own drafts", () => {
  assert.throws(() => G.approvePost(post(), "agent:social", NOON));
  assert.throws(() => G.approvePost(post(), "", NOON));
});
t("real estate posts are held without the RERA number (RERA Act s.11(2))", () => {
  const re = post({ vertical: "real_estate", caption: "2BHK in Kokapet, book a visit" });
  assert.deepStrictEqual(G.postChecks(re).blocked, ["rera_number_missing"]);
  assert.throws(() => G.approvePost(re, "owner:9198", NOON));
  const ok = post({ vertical: "real_estate", caption: "2BHK in Kokapet. TS RERA No. P02400001234, rera.telangana.gov.in" });
  assert.deepStrictEqual(G.postChecks(ok).blocked, []);
});
t("gym posts with health guarantees are held; prices without ₹ total flagged", () => {
  assert.ok(G.postChecks(post({ vertical: "gym", caption: "Lose 10 kg in 10 days guaranteed" })).blocked.includes("health_claim"));
  assert.deepStrictEqual(G.postChecks(post({ vertical: "gym", caption: "New Zumba batch 7 AM" })).blocked, []);
});
t("empty or huge captions are held", () => {
  assert.ok(G.postChecks(post({ caption: "" })).blocked.includes("empty"));
  assert.ok(G.postChecks(post({ caption: "x".repeat(2300) })).blocked.includes("too_long"));
});

// ---------- owner growth inbox (Chatwoot ideas: one queue, statuses, counts)
t("growth inbox groups what needs the owner, newest first, with counts", () => {
  const items = [
    { kind: "post", id: "p1", state: "draft", at: NOON - H },
    { kind: "post", id: "p2", state: "approved", at: NOON - 2 * H },
    { kind: "lead", id: "l1", status: "new", hot: true, at: NOON - 10 * 60000 },
    { kind: "lead", id: "l2", status: "booked", at: NOON - D },
    { kind: "blocked", id: "m1", reason: "no_marketing_optin", at: NOON - 3 * H },
  ];
  const box = G.ownerInbox(items);
  assert.deepStrictEqual(box.counts, { approve: 1, hot_leads: 1, held: 1 });
  assert.deepStrictEqual(box.items.map((x) => x.id), ["l1", "p1", "m1"]);
});
t("owner inbox survives junk rows", () => assert.deepStrictEqual(G.ownerInbox([null, 5, { kind: "zzz" }]).counts, { approve: 0, hot_leads: 0, held: 0 }));

console.log(`growth tests passed (${n})`);
