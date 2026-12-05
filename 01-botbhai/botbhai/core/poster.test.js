// A286 counter poster: link building, hostile input, long names, 5 languages.
const assert = require("assert");
const P = require("./poster");
let n = 0; const ok = (name, fn) => { fn(); n++; console.log("ok -", name); };

ok("10-digit number gets 91", () => assert.strictEqual(P.chatLink("90000 00002"), "https://wa.me/919000000002?text=Hi"));
ok("+91 with spaces and dashes", () => assert.strictEqual(P.waNumber("+91 98123-45678"), "919812345678"));
ok("leading 0 trunk prefix", () => assert.strictEqual(P.waNumber("09812345678"), "919812345678"));
ok("bad numbers refused", () => ["", null, "12345", "abc9812345678", "+1 415 555 0100", "915812345678", "91981234567890"]
  .forEach((x) => assert.throws(() => P.waNumber(x))));
ok("prefill is encoded and capped", () => {
  const l = P.chatLink("9812345678", "Hi & book <now> " + "x".repeat(500));
  assert(l.includes("Hi%20%26%20book%20%3Cnow%3E")); assert(decodeURIComponent(l.split("text=")[1]).length === 200);
});
ok("business name escaped, never raw HTML", () => {
  const h = P.posterHTML({ business: '<img src=x onerror=alert(1)> "Glow"', phone: "9812345678" });
  assert(!h.includes("<img src=x")); assert(h.includes("&lt;img src=x onerror=alert(1)&gt; &quot;Glow&quot;"));
  assert(!/<script/i.test(h));
});
ok("empty name refused, control chars stripped, long names cut and shrunk", () => {
  assert.throws(() => P.cleanName("   "));
  assert.strictEqual(P.cleanName("Glow\u0000\n Studio"), "Glow Studio");
  const long = P.cleanName("Sri Venkateswara Ladies Beauty Parlour and Bridal Makeup Studio Kukatpally Branch Two");
  assert(long.length <= 80 && long.endsWith("…")); assert.strictEqual(P.nameSize(long), 30); assert.strictEqual(P.nameSize("Glow"), 64);
});
ok("emoji and Telugu names kept", () => {
  const h = P.posterHTML({ business: "💇 గ్లో స్టూడియో", phone: "9812345678" });
  assert(h.includes("💇 గ్లో స్టూడియో"));
});
ok("all 5 languages, one QR, A4 page, fonts embedded", () => {
  const h = P.posterHTML({ business: "Glow Studio", phone: "+91 90000 00002" });
  ["en", "te", "hi", "te-Latn", "hi-Latn"].forEach((l) => assert(h.includes(`lang="${l}"`), l));
  assert.strictEqual((h.match(/<svg /g) || []).length, 1); assert(h.includes("size:A4"));
  assert(h.includes("wa.me/919000000002")); assert(/Anek Telugu";font-weight:700;src:url\(data:font\/woff/.test(h));
});
console.log(`poster: ${n} checks PASS`);
