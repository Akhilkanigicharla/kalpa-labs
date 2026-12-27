import test from "node:test";
import assert from "node:assert/strict";
import { handleVoiceCall, extractLeadHints, pcm16ToWavBase64, handler } from "../netlify/functions/voice-call.mjs";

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

test("rejects non-POST HTTP methods with 405", async () => {
  const res = await handler({ httpMethod: "GET" });
  assert.equal(res.statusCode, 405);
});

test("lead capture enforces explicit consent and valid phone", async () => {
  const noConsent = await handleVoiceCall({ action: "lead", name: "Ravi", phone: "9876543210", need: "BotBhai salon", consent: false }, "1.1.1.1");
  assert.equal(noConsent.statusCode, 400);

  const badPhone = await handleVoiceCall({ action: "lead", name: "Ravi", phone: "123", need: "BotBhai salon", consent: true }, "1.1.1.2");
  assert.equal(badPhone.statusCode, 400);

  const ok = await handleVoiceCall({ action: "lead", name: "Ravi", phone: "9876543210", need: "BotBhai salon", business: "salon", consent: true }, "1.1.1.3");
  assert.equal(ok.statusCode, 200);
  const body = JSON.parse(ok.body);
  assert.equal(body.ok, true);
});

test("turn handles Telugu/Tenglish detection and empty transcript rejection", async () => {
  const empty = await handleVoiceCall({ action: "turn", transcript: "" }, "2.2.2.1");
  assert.equal(empty.statusCode, 400);

  const te = await handleVoiceCall({ action: "turn", transcript: "repu slot undi aa? price entha? 9876543210" }, "2.2.2.2");
  assert.equal(te.statusCode, 200);
  const body = JSON.parse(te.body);
  assert.equal(body.ok, true);
  assert.equal(body.lang, "te-latn");
  assert.equal(body.hints.phone, "9876543210");
});
