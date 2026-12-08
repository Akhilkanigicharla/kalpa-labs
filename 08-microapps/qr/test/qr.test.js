const test = require("node:test");
const assert = require("node:assert");
const P = require("../src/payload.js");
const R = require("../src/render.js");
const jsQR = require("jsqr");

// Paint the matrix (plus quiet zone) at 4 px per module and decode it with jsQR: proves the code scans.
function scan(text, level) {
  const rows = R.matrix(text, level), q = 4, s = 4, n = rows.length, w = (n + q * 2) * s;
  const px = new Uint8ClampedArray(w * w * 4).fill(255);
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (rows[r][c])
    for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) {
      const i = (((r + q) * s + y) * w + (c + q) * s + x) * 4; px[i] = px[i + 1] = px[i + 2] = 0;
    }
  const got = jsQR(px, w, w);
  return got && got.data;
}

test("round trip: URL, Telugu, Hindi, emoji, UPI and Wi-Fi codes scan back exactly", () => {
  const samples = [
    P.url("kalpalabs.in/qr?a=1&b=2").text,
    "నమస్కారం, మా దుకాణానికి స్వాగతం",
    "नमस्ते, हमारी दुकान में आपका स्वागत है 🙏",
    P.upi({ vpa: "Shop.Name@okaxis", name: "Ravi Kirana & Sons", amount: "49.5", note: "Bill #12" }).text,
    P.wifi({ ssid: "Cafe;Wifi", pass: 'p@ss:"word"', security: "WPA" }).text,
  ];
  for (const t of samples) for (const lv of R.LEVELS) assert.strictEqual(scan(t, lv), t, `${lv}: ${t}`);
});

test("url: adds https, refuses script, data, file and credential links", () => {
  assert.strictEqual(P.url("example.com").text, "https://example.com/");
  assert.strictEqual(P.url(" http://a.in/x ").text, "http://a.in/x");
  for (const bad of ["javascript:alert(1)", "data:text/html,<b>", "file:///etc/passwd", "https://u:p@a.in", "not a url", "intranet", ""])
    assert.strictEqual(P.url(bad).ok, false, bad);
  assert.strictEqual(P.url("a.in/" + "x".repeat(1001)).error, "tooLong");
});

test("upi: valid NPCI link, rupees with 2 decimals, bad VPA and amounts refused", () => {
  assert.strictEqual(P.upi({ vpa: "ravi@ybl" }).text, "upi://pay?pa=ravi%40ybl&cu=INR");
  assert.strictEqual(P.upi({ vpa: "ravi@ybl", amount: "100" }).text, "upi://pay?pa=ravi%40ybl&am=100.00&cu=INR");
  for (const vpa of ["ravi", "@ybl", "ra vi@ybl", "ravi@y", "r@ybl", "ravi@ybl;x"]) assert.strictEqual(P.upi({ vpa }).error, "badVpa", vpa);
  for (const amount of ["0", "-5", "1.234", "abc", "100001", "1e3"]) assert.strictEqual(P.upi({ vpa: "ravi@ybl", amount }).error, "badAmount", amount);
  assert.strictEqual(P.upi({ vpa: "ravi@ybl", name: "x".repeat(61) }).error, "tooLong");
});

test("wifi: escapes special characters, checks password length and security type", () => {
  assert.strictEqual(P.wifi({ ssid: 'a;b,c:d"e\\f', pass: "12345678" }).text, 'WIFI:T:WPA;S:a\\;b\\,c\\:d\\"e\\\\f;P:12345678;;');
  assert.strictEqual(P.wifi({ ssid: "Open", security: "nopass", hidden: true }).text, "WIFI:T:nopass;S:Open;H:true;;");
  assert.strictEqual(P.wifi({ ssid: "Home", pass: "short" }).error, "shortPass");
  assert.strictEqual(P.wifi({ ssid: "Home", pass: "12345678", security: "WPA3x" }).error, "badWifi");
  assert.strictEqual(P.wifi({ ssid: "" }).error, "empty");
});

test("phone: Indian 10-digit gets +91, junk refused", () => {
  assert.strictEqual(P.phone("98480 22338").text, "tel:+919848022338");
  assert.strictEqual(P.phone("+44 20 7946 0958").text, "tel:+442079460958");
  for (const bad of ["12345", "abc", "+91 98480 2233x", ""]) assert.strictEqual(P.phone(bad).ok, false, bad);
});

test("text: control characters stripped, limits enforced, unknown kind refused", () => {
  assert.strictEqual(P.text("a\u0000b\u0007c").text, "abc");
  assert.strictEqual(P.text("x".repeat(901)).error, "tooLong");
  assert.strictEqual(P.build("sms", {}).error, "badKind");
  assert.strictEqual(P.build("url", { url: "a.in" }).ok, true);
});

test("render: quiet zone, fixed dark-on-white colours, title escaped, overflow throws", () => {
  const rows = R.matrix("hello", "M"), out = R.svg(rows, { title: '<script>"x"</script>' });
  assert.ok(out.includes(`viewBox="0 0 ${rows.length + 8} ${rows.length + 8}"`));
  assert.ok(out.includes('fill="#FFFFFF"') && out.includes('fill="#111111"'));
  assert.ok(!out.includes("<script>"));
  assert.throws(() => R.matrix("x".repeat(3000), "H"));
  assert.strictEqual(R.matrix("a", "bogus").length, R.matrix("a", "M").length);
});
