// The Apps Script kit mailer run in Node with fake Google services: node --test 03-kits/delivery/kit-mailer.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("./kit-mailer.gs", import.meta.url), "utf8");
const SECRET = "s".repeat(32), LINK = "https://docs.google.com/spreadsheets/d/1FakeSheetId0123456789/copy";

function google({ secret = SECRET, quota = 99, sendThrows = false } = {}) {
  const sent = [], cache = new Map();
  const ctx = {
    sent, cache,
    PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => (k === "KIT_MAIL_SECRET" ? secret : null) }) },
    CacheService: { getScriptCache: () => ({ get: (k) => cache.get(k) ?? null, put: (k, v) => cache.set(k, v) }) },
    MailApp: { getRemainingDailyQuota: () => quota - sent.length, sendEmail: (m) => { if (sendThrows) throw new Error("Service invoked too many times"); sent.push(m); } },
    ContentService: { MimeType: { JSON: "json" }, createTextOutput: (t) => ({ t, setMimeType() { return this; } }) },
  };
  vm.createContext(ctx);
  vm.runInContext(SRC, ctx);
  ctx.post = (body) => JSON.parse(ctx.doPost({ postData: { contents: JSON.stringify(body), type: "application/json" } }).t);
  return ctx;
}
const good = (o = {}) => ({ secret: SECRET, to: "O'Neil@Example.com", kit: "SSC CGL exam kit", pid: "pay_Live0000001",
  links: [{ name: "SSC CGL exam kit", url: LINK }], ...o });

test("a good request sends one email from the script itself: subject, button, plain link, receipt, reply-to support", () => {
  const g = google();
  assert.deepEqual(g.post(good()), { ok: true, left: 98 });
  assert.equal(g.sent.length, 1);
  const m = g.sent[0];
  assert.equal(m.to, "o'neil@example.com");
  assert.equal(m.subject, "Your Kalpa kit: SSC CGL exam kit");
  assert.equal(m.replyTo, "hustlerlobo29@gmail.com");
  assert.equal(m.name, "Kalpa Labs");
  assert.ok(m.body.includes(LINK) && m.body.includes("pay_Live0000001"));
  assert.ok(m.htmlBody.includes(`href="${LINK}"`) && m.htmlBody.includes("Open your SSC CGL exam kit"));
});

test("the same payment ID twice (webhook retries) sends one email", () => {
  const g = google();
  g.post(good());
  assert.equal(g.post(good()).duplicate, true);
  assert.equal(g.sent.length, 1);
});

test("wrong or missing secret, or no secret set in the script: denied, nothing sent", () => {
  for (const [g, b] of [[google(), good({ secret: "x".repeat(32) })], [google(), good({ secret: undefined })], [google({ secret: "" }), good({ secret: "" })], [google({ secret: "short" }), good({ secret: "short" })]]) {
    assert.deepEqual(g.post(b), { ok: false, error: "denied" });
    assert.equal(g.sent.length, 0);
  }
});

test("a leaked secret still cannot send other mail: non-Google links, extra recipients, bad IDs and HTML are refused or escaped", () => {
  const g = google();
  for (const b of [good({ links: [{ name: "x", url: "https://evil.example/" }] }), good({ to: "a@b.in, c@d.in" }), good({ to: "a@b.in\nBcc: c@d.in" }),
    good({ pid: "anything" }), good({ kit: "" }), good({ links: [] }), good({ links: [{ url: 'https://docs.google.com/x"><script>' }] })]) {
    assert.deepEqual(g.post(b), { ok: false, error: "bad_request" });
  }
  assert.equal(g.sent.length, 0);
  g.post(good({ kit: "<b>Kit</b>", links: [{ name: "<img src=x>", url: LINK }] }));
  assert.ok(!g.sent[0].htmlBody.includes("<img") && !g.sent[0].htmlBody.includes("<b>Kit</b>"));
});

test("quota used up or Gmail refusing: a clear ok:false, so the site tells Akhil to send by hand", () => {
  assert.deepEqual(google({ quota: 0 }).post(good()), { ok: false, error: "quota" });
  assert.deepEqual(google({ sendThrows: true }).post(good()), { ok: false, error: "script_error" });
  const g = google();
  assert.deepEqual(JSON.parse(g.doPost({ postData: { contents: "not json" } }).t), { ok: false, error: "script_error" });
  assert.deepEqual(JSON.parse(g.doGet().t), { ok: false, error: "use_post" });
});
