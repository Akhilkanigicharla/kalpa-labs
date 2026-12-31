// A633: the sale line to Akhil names what is owed by hand (a setup call, a made-for-you video, a printed stand).
// Telegram is faked; no network. Run: node --test 00-hq/site/tests/app-owed.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import CATALOG from "../netlify/functions/_apps/catalog.json" with { type: "json" };
import { recordSale, endSale, owed, OWED, _reset } from "../netlify/functions/_apps/sales.mjs";

const TG = `1234567890:AA${"x".repeat(33)}`;   // BotFather shape, made up
const env = { OPS_ALERT_BOT_TOKEN: TG, OPS_ALERT_CHAT_ID: "42" };
const tg = () => { const sent = []; const f = async (url, init) => { sent.push(JSON.parse(init.body).text); return new Response("{}", { status: 200 }); }; return { sent, f }; };
const sale = async (item, pid, extra = {}) => { const t = tg(); await recordSale({ pid, item, provider: "razorpay", amount: 49900, currency: "INR", mode: "live", ...extra }, { env, fetchImpl: t.f, now: Date.UTC(2026, 11, 31, 10, 0) }); return t.sent; };
const site = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");

beforeEach(() => _reset());

test("a sale with a setup call tells Akhil a call is owed, never 'Nothing to do'", async () => {
  for (const item of ["agentteam-setup-in", "agentteam-setup-intl"]) {
    const [line] = await sale(item, `pay_CALL${item.length}00001`);
    assert.match(line, /^📞 Setup call owed: agentteam-setup-/);
    assert.match(line, /20-minute setup call is owed within 14 days/);
    assert.match(line, /pay_CALL/);
    assert.doesNotMatch(line, /Nothing to do/);
  }
});

test("a made-for-you video sale tells Akhil a video is owed within 24 hours of the brief", async () => {
  const [line] = await sale("mapstory-video-in", "pay_VIDEO000001");
  assert.match(line, /^🎬 Video owed: mapstory-video-in · ₹499 via razorpay · pay_VIDEO000001 · 15:30 IST\./);
  assert.match(line, /within 24 hours of the buyer's brief, with one free change/);
  assert.doesNotMatch(line, /Nothing to do/);
});

test("the printed stand keeps its line, and a plain download still says nothing is owed", async () => {
  assert.match((await sale("qr-stand", "pay_STAND00001"))[0], /^📦 Stand order: qr-stand .*\n.*Razorpay → Payments → this payment → Notes/s);
  assert.match((await sale("agentteam-in", "pay_PLAIN00001"))[0], /^🧾 App sale: agentteam-in .*\nUnlocked in the buyer's browser automatically\. Nothing to do\.$/s);
  assert.match((await sale("mapstory-in", "pay_PLAIN00002", { mode: "test" }))[0], /^🧾 App sale \(TEST MODE\): mapstory-in/);
});

test("the same payment seen twice sends one line", async () => {
  const t = tg(), a = { pid: "pay_TWICE00001", item: "agentteam-setup-in", provider: "razorpay", amount: 49900, currency: "INR", mode: "live" };
  await recordSale(a, { env, fetchImpl: t.f }); await recordSale(a, { env, fetchImpl: t.f });
  assert.equal(t.sent.length, 1);
});

test("a refund says the hand work is no longer owed", async () => {
  const say = async (item, pid) => { await sale(item, pid); const t = tg(); await endSale({ pid, state: "refunded", provider: "razorpay", item }, { env, fetchImpl: t.f }); return t.sent[0]; };
  assert.match(await say("agentteam-setup-in", "pay_REFCALL0001"), /setup call is no longer owed.*cancel it\. The unlock for this payment has stopped\./s);
  assert.match(await say("mapstory-video-in", "pay_REFVID00001"), /video is no longer owed.*don't make it/s);
  assert.match(await say("qr-stand", "pay_REFSTAND001"), /don't print or post it/);
  assert.match(await say("chartstory-in", "pay_REFPLAIN001"), /The unlock for this payment now stops working\. Nothing to do\./);
});

test("no line carries a buyer's details", async () => {
  for (const o of OWED) for (const text of [o.todo, o.refund]) assert.doesNotMatch(text, /@|\+91|\d{10}/, text);
});

test("every offer whose own words promise hand work has an entry, and each entry matches what its page promises", () => {
  const byHand = /setup call|made for you|We make one|printed and posted/i;   // the catalog's own promise words
  for (const [id, it] of Object.entries(CATALOG.items)) {
    assert.equal(!!owed(id), byHand.test(`${it.name} ${it.what}`), `${id}: "${it.name}"`);
  }
  assert.match(CATALOG.items["agentteam-setup-in"].what, /20-minute setup call with us within 14 days/);
  assert.match(site("agent-team/download/index.html"), /reply within one working day and hold the call within 14 days/);
  assert.match(CATALOG.items["mapstory-video-in"].what, /Ready within 24 hours, with one free change/);
});
