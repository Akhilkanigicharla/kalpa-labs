// What a code may point to: schemes, credentials, private networks, loops, blocked hosts, UPI, labels and names.
import test from "node:test";
import assert from "node:assert/strict";
import { cleanLabel, cleanSlug, cleanTarget, isSlugish } from "../src/validate.js";

const env = { SHORT_ORIGIN: "https://q.example", BLOCKED_HOSTS: "evil.example, Phish.Test" };
const bad = (raw, code) => assert.throws(() => cleanTarget(raw, env), (e) => e.code === code, `${raw} should be ${code}`);

test("good links are kept, a bare domain gets https://", () => {
  assert.equal(cleanTarget("kalpalabs.in/menu", env), "https://kalpalabs.in/menu");
  assert.equal(cleanTarget("  https://Example.com/a?b=1#c ", env), "https://example.com/a?b=1#c");
  assert.equal(cleanTarget("http://example.com", env), "http://example.com/");
  assert.equal(cleanTarget("tel:+919848022338", env), "tel:+919848022338");
  assert.equal(cleanTarget("mailto:hello@example.com", env), "mailto:hello@example.com");
  assert.equal(cleanTarget("https://తెలుగు.example/మెనూ", env).startsWith("https://xn--"), true, "IDN shown as punycode, so look-alikes stand out");
});

test("dangerous schemes are refused", () => {
  for (const s of ["javascript:alert(1)", "JaVaScRiPt:alert(1)", "data:text/html,<script>alert(1)</script>", "file:///etc/passwd",
    "vbscript:msgbox(1)", "intent://x#Intent;end", "blob:https://a.example/1", "ftp://example.com"]) bad(s, "target_scheme");
});

test("hidden characters, spaces, empty and very long input are refused", () => {
  bad("", "target_empty");
  bad("   ", "target_empty");
  bad(undefined, "target_empty");
  bad("https://exa mple.com", "target_bad");
  bad("https://example.com/\u0000x", "target_bad");
  bad("https://example.com/\nSet-Cookie:x", "target_bad");
  bad(`https://example.com/${"a".repeat(2100)}`, "target_long");
  bad("https://", "target_bad");
});

test("user name or password inside a link is refused", () => {
  const at = "@"; // built at run time so secret scanners don't read a test link as a leaked password
  bad(`https://user:pass${at}example.com`, "target_creds");
  bad(`https://paypal.com${at}evil.example`, "target_creds");
});

test("private and local networks are refused", () => {
  for (const h of ["localhost", "app.localhost", "printer.local", "10.0.0.1", "127.0.0.1", "169.254.169.254", "172.16.0.1", "172.31.255.255",
    "192.168.1.1", "100.64.0.1", "0.0.0.0", "224.0.0.1", "[::1]", "[fd00::1]", "[fe80::1]", "[::ffff:127.0.0.1]", "intranet", "db.internal",
    "2130706433", "0x7f000001", "017700000001"]) bad(`http://${h}/`, "target_private");
  assert.equal(cleanTarget("http://172.32.0.1/", env), "http://172.32.0.1/", "172.32 is public");
});

test("loops back to our own short links and blocked hosts are refused", () => {
  bad("https://q.example/abc1234", "target_loop");
  bad("q.example/x", "target_loop");
  bad("https://evil.example/login", "target_blocked");
  bad("https://pay.evil.example/", "target_blocked");
  bad("https://PHISH.test/", "target_blocked");
  assert.equal(cleanTarget("https://notevil.example/", env), "https://notevil.example/", "suffix match only on a dot boundary");
});

test("UPI links must be upi://pay with a real UPI ID", () => {
  assert.equal(cleanTarget("upi://pay?pa=ravi.kirana@okaxis&pn=Ravi&cu=INR", env), "upi://pay?pa=ravi.kirana@okaxis&pn=Ravi&cu=INR");
  bad("upi://mandate?pa=a@b", "target_bad");
  bad("upi://pay?pn=Ravi", "target_bad");
  bad("upi://pay?pa=nobank", "target_bad");
});

test("labels keep Telugu, Hindi and emoji, drop control and direction-trick characters, cut at 80 letters", () => {
  assert.equal(cleanLabel("  మెనూ 🍛 मेन्यू  "), "మెనూ 🍛 मेन्यू");
  assert.equal(cleanLabel("a\u202Eb\u0007c"), "abc");
  const long = cleanLabel("🙏".repeat(100));
  assert.equal([...long].length, 80);
  assert.ok(!/[\uD800-\uDBFF]$/.test(long), "no half emoji at the end");
  assert.equal(cleanLabel(undefined), "");
  assert.equal(cleanLabel("O'Brien's \"Café\" <b>"), "O'Brien's \"Café\" <b>", "kept as text; pages escape it");
});

test("custom short names: 3-32 letters, numbers, single hyphens, not reserved", () => {
  assert.equal(cleanSlug("Cafe-Menu"), "cafe-menu");
  for (const s of ["ab", "-abc", "abc-", "a--b", "a b", "café", "a".repeat(33), "../etc", "x_y"]) {
    assert.throws(() => cleanSlug(s), (e) => e.code === "slug_bad", s);
  }
  for (const s of ["api", "admin", "report", "health"]) assert.throws(() => cleanSlug(s), (e) => e.code === "slug_taken", s);
  assert.ok(isSlugish("Ab3xYz9") && !isSlugish("ab") && !isSlugish("a/b") && !isSlugish("a.b"));
});
