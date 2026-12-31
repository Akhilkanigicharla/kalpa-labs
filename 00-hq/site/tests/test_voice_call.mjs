import test from "node:test";
import assert from "node:assert/strict";
import { handleVoiceCall, extractLeadHints, buildFollowupEmail, pcm16ToWavBase64, handler } from "../netlify/functions/voice-call.mjs";

// No test may reach the real site, mail or Telegram: every call goes to this fake, which answers as `reply` says.
const sent = [];
let reply = () => new Response("ok");
globalThis.fetch = async (url, opts) => { sent.push(String(url)); return reply(String(url), opts); };
const lead = { action: "lead", name: "Ravi", email: "ravi@example.com", phone: "9876543210", need: "Teach me Exam Kits", product: "kits", consent: true };

test("pcm16ToWavBase64 wraps PCM16 bytes in a valid RIFF WAVE header", () => {
  const wavB64 = pcm16ToWavBase64(Buffer.alloc(32).toString("base64"), 24000);
  const buf = Buffer.from(wavB64, "base64");
  assert.equal(buf.subarray(0, 4).toString("ascii"), "RIFF");
  assert.equal(buf.subarray(8, 12).toString("ascii"), "WAVE");
  assert.equal(buf.length, 44 + 32);
});

test("extractLeadHints finds Indian mobile numbers and emails", () => {
  const h = extractLeadHints("My number is +91 9876543210 and mail ravi@example.com");
  assert.equal(h.phone, "+919876543210");
  assert.equal(h.email, "ravi@example.com");
});

test("buildFollowupEmail tailors product guide and URL for Kalpa Labs products", () => {
  const mail = buildFollowupEmail({ name: "Ravi", email: "ravi@example.com", product: "map-story", need: "Need history reels", bestTime: "6 PM IST" });
  assert.equal(mail.to, "ravi@example.com");
  assert.match(mail.subject, /Map Story/);
  assert.match(mail.text, /kalpalabs\.dpdns\.org\/map-story\//);
});

test("rejects non-POST HTTP methods with 405", async () => {
  const res = await handler({ httpMethod: "GET" });
  assert.equal(res.statusCode, 405);
});

test("lead capture enforces consent, email, and valid phone, and routes to Brain", async () => {
  const noConsent = await handleVoiceCall({ action: "lead", name: "Ravi", email: "ravi@example.com", phone: "9876543210", need: "Map Story", consent: false }, "1.1.1.1");
  assert.equal(noConsent.statusCode, 400);

  const badEmail = await handleVoiceCall({ action: "lead", name: "Ravi", email: "not-an-email", phone: "9876543210", need: "Map Story", consent: true }, "1.1.1.2");
  assert.equal(badEmail.statusCode, 400);

  const badPhone = await handleVoiceCall({ action: "lead", name: "Ravi", email: "ravi@example.com", phone: "123", need: "Map Story", consent: true }, "1.1.1.3");
  assert.equal(badPhone.statusCode, 400);

  const ok = await handleVoiceCall({ action: "lead", name: "Ravi", email: "ravi@example.com", phone: "9876543210", need: "Teach me Exam Kits", product: "kits", consent: true }, "1.1.1.4");
  assert.equal(ok.statusCode, 200);
  const body = JSON.parse(ok.body);
  assert.equal(body.ok, true);
  assert.match(body.followupSubject, /Exam Kits/);
  assert.doesNotMatch(body.message, /in your mail/, "no guide was mailed, so the page must not say so");
});

test("an enquiry that reached nobody says so, names another way and does not use up a try", async () => {
  process.env.BRAIN_INBOX_URL = "https://brain.example/inbox"; process.env.TELEGRAM_BOT_TOKEN = "t";
  const log = console.error, logged = []; console.error = (l) => logged.push(l);
  try {
    for (const down of [() => new Response("no", { status: 500 }), () => { throw new Error("network down"); }]) {
      reply = down; sent.length = 0;
      for (let i = 0; i < 4; i++) {
        const res = await handleVoiceCall({ ...lead }, "3.3.3.1");
        assert.equal(res.statusCode, 503, "a failed send never counts towards the daily limit");
        const body = JSON.parse(res.body);
        assert.equal(body.ok, false);
        assert.match(body.error, /could not send/); assert.match(body.error, /hustlerlobo29@gmail\.com/);
        assert.doesNotMatch(body.error, /Sent|queued/);
      }
      assert.equal(new Set(sent).size, 3, "the brain, Telegram and the contact form were all tried");
    }
    assert.ok(logged.length === 8 && !logged.join().includes("ravi"), "logged without personal details");
    reply = (url) => new Response("", { status: url.startsWith("https://api.telegram.org") ? 200 : 500 });
    assert.equal((await handleVoiceCall({ ...lead }, "3.3.3.1")).statusCode, 200, "one channel is enough");
  } finally { console.error = log; reply = () => new Response("ok"); delete process.env.BRAIN_INBOX_URL; delete process.env.TELEGRAM_BOT_TOKEN; }
});

test("turn handles Telugu/Tenglish detection and empty transcript rejection", async () => {
  const empty = await handleVoiceCall({ action: "turn", transcript: "" }, "2.2.2.1");
  assert.equal(empty.statusCode, 400);

  const te = await handleVoiceCall({ action: "turn", transcript: "repu slot undi aa? price entha? 9876543210", product: "kalpa" }, "2.2.2.2");
  assert.equal(te.statusCode, 200);
  const body = JSON.parse(te.body);
  assert.equal(body.ok, true);
  assert.equal(body.lang, "te-latn");
  assert.equal(body.hints.phone, "9876543210");
});
