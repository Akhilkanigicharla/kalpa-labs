// Lead alert (FORM-CHECKS 4, 11). Run: node --test 00-hq/site/tests/lead-alert.test.mjs   (Telegram faked, nothing is sent)
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { leadAlert, _reset } from "../netlify/functions/_forms/lead-alert.mjs";

const ENV = { OPS_ALERT_BOT_TOKEN: "123456789:" + "A".repeat(35), OPS_ALERT_CHAT_ID: "1" };
const T0 = Date.parse("2026-12-24T09:00:00Z");
const lead = (data = {}, form_name = "contact") => ({ payload: { form_name, data: { name: "Ravi Kumar", phone: "9876543210", interest: "salon", notes: "", ...data } } });
const fake = (status = 200) => { const calls = []; return { calls, fetchImpl: async (u, o) => { calls.push(JSON.parse(o.body).text); return new Response("{}", { status }); } }; };

test("a new request sends one line, with no name, number or note in it", async () => {
  _reset(); const f = fake();
  assert.equal((await leadAlert(lead({ notes: "call my wife Sita" }), { env: ENV, now: T0, ...f })).sent, true);
  assert.match(f.calls[0], /BotBhai pilot · 14:30 IST/);
  assert.doesNotMatch(f.calls[0], /Ravi|98765|Sita/);
});
test("chat callbacks are named, an unknown or hostile interest is never echoed", async () => {
  for (const interest of ["<script>http://evil", "__proto__", "constructor", undefined]) {
    _reset(); const f = fake();
    await leadAlert(lead({ interest, notes: "[chat] hi" }), { env: ENV, now: T0, ...f });
    assert.match(f.calls[0], /website chat\): something else/);
    assert.doesNotMatch(f.calls[0], /evil|function/);
  }
});
test("at most one a minute and 40 a day; a failed send does not use up the slot", async () => {
  _reset(); const f = fake();
  await leadAlert(lead(), { env: ENV, now: T0, ...f });
  assert.equal((await leadAlert(lead(), { env: ENV, now: T0 + 30_000, ...f })).reason, "throttled");
  for (let i = 1; i < 60; i++) await leadAlert(lead(), { env: ENV, now: T0 + i * 61_000, ...f });
  assert.equal(f.calls.length, 40);
  _reset(); const bad = fake(401);
  assert.equal((await leadAlert(lead(), { env: ENV, now: T0, ...bad })).sent, false);
  assert.equal((await leadAlert(lead(), { env: ENV, now: T0 + 1000, ...fake() })).sent, true);
});
test("off without env; other forms and broken payloads are ignored; it never throws", async () => {
  _reset(); const f = fake();
  assert.equal((await leadAlert(lead(), { env: {}, now: T0, ...f })).reason, "off");
  for (const b of [null, {}, { payload: null }, lead({}, "other")]) assert.equal((await leadAlert(b, { env: ENV, now: T0, ...f })).reason, "not_contact");
  const down = async () => { throw new Error("net"); };
  assert.equal((await leadAlert(lead(), { env: ENV, now: T0, fetchImpl: down })).sent, false);
  assert.equal(f.calls.length, 0);
});
test("the file is named after Netlify's form event, or it would never run", () => {
  assert.match(readFileSync(new URL("../netlify/functions/submission-created.mjs", import.meta.url), "utf8"), /leadAlert/);
});
