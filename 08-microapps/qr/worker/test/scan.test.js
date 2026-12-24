// Scans: redirect or check page, which scans count, and the numbers the owner sees (day window, CSV buckets).
import test from "node:test";
import assert from "node:assert/strict";
import { DESK, IPAD, IPHONE, PHONE, setup } from "./helpers.js";
import { device } from "../src/scan.js";

test("a normal code redirects straight away with 302", async () => {
  const { signup, code, call } = setup();
  const c = (await code(await signup(), { target: "example.com/menu?t=1" })).json;
  const r = await call("GET", `/${c.slug}`, { ua: PHONE });
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("Location"), "https://example.com/menu?t=1");
  assert.equal((await call("HEAD", `/${c.slug}`)).status, 302);
  assert.equal((await call("GET", `/${c.slug.toLowerCase() === c.slug ? c.slug.toUpperCase() : c.slug.toLowerCase()}`)).status, 404, "names are exact");
});

test("after a re-point the check page shows the new site for 7 days, in the phone's language", async () => {
  const { signup, code, call, db } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com" })).json;
  await call("PATCH", `/api/codes/${c.id}`, { key, body: { target: "https://shop.example.org/pay" } });
  const r = await call("GET", `/${c.slug}`, { headers: { "Accept-Language": "hi-IN,hi;q=0.9,en;q=0.5" } });
  assert.equal(r.status, 200);
  const html = await r.text();
  assert.match(html, /यह कोड खोलेगा/);
  assert.match(html, /shop\.example\.org/);
  assert.match(html, /href="https:\/\/shop\.example\.org\/pay"/);
  assert.match(html, new RegExp(`/report\\?c=${c.slug}`));
  assert.ok(!/<script/i.test(html), "no scripts on the page");
  db.raw.prepare("UPDATE codes SET check_until = ? WHERE id = ?").run(Date.now() - 1, c.id);
  assert.equal((await call("GET", `/${c.slug}`)).status, 302, "after 7 days it redirects again");
});

test("UPI, phone and email codes always get the page with the right button; flagged and interstitial codes too", async () => {
  const { signup, code, call, makePro, db } = setup();
  const key = await signup();
  await makePro(key);
  const upi = (await code(key, { target: "upi://pay?pa=ravi@okaxis&pn=Ravi%20Kirana&cu=INR" })).json;
  const page = await (await call("GET", `/${upi.slug}`)).text();
  assert.match(page, /Open payment app/);
  assert.match(page, /Ravi Kirana/);
  assert.match(await (await call("GET", `/${(await code(key, { target: "tel:+919848022338" })).json.slug}`)).text(), /Call/);
  assert.match(await (await call("GET", `/${(await code(key, { target: "mailto:a@example.com" })).json.slug}`)).text(), /Write email/);
  const inter = (await code(key, { target: "example.com", interstitial: true })).json;
  assert.equal((await call("GET", `/${inter.slug}`)).status, 200);
  const flagged = (await code(key, { target: "example.org" })).json;
  db.raw.prepare("UPDATE codes SET flagged = 1 WHERE id = ?").run(flagged.id);
  assert.equal((await call("GET", `/${flagged.slug}`)).status, 200);
});

test("switched-off codes answer 410 with a warning; unknown ones 404", async () => {
  const { signup, code, call, db } = setup();
  const c = (await code(await signup(), { target: "example.com" })).json;
  db.raw.prepare("UPDATE codes SET disabled = 1 WHERE id = ?").run(c.id);
  const r = await call("GET", `/${c.slug}`);
  assert.equal(r.status, 410);
  assert.match(await r.text(), /pay or sign in through it/);
  assert.equal((await call("GET", "/XXXXXXX")).status, 404);
});

test("labels and targets are escaped on pages", async () => {
  const { signup, code, call, makePro } = setup();
  const key = await signup();
  await makePro(key);
  const c = (await code(key, { target: "https://example.com/?q=\"><script>alert(1)</script>", interstitial: true })).json;
  const html = await (await call("GET", `/${c.slug}`)).text();
  assert.ok(!html.includes("<script>alert"), "no raw script from the link");
});

test("device classes; bots, link previews and empty user agents are not counted", () => {
  assert.equal(device(PHONE), "mobile");
  assert.equal(device(IPHONE), "mobile");
  assert.equal(device(IPAD), "tablet");
  assert.equal(device("Mozilla/5.0 (Linux; Android 14; SM-X710) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"), "tablet");
  assert.equal(device(DESK), "desktop");
  for (const ua of ["", "Googlebot/2.1", "WhatsApp/2.23", "facebookexternalhit/1.1", "TelegramBot (like TwitterBot)", "Slackbot-LinkExpanding 1.0",
    "curl/8.5", "python-requests/2.31", "Mozilla/5.0 HeadlessChrome/120", "UptimeRobot/2.0", "Discordbot/2.0"]) assert.equal(device(ua), null, ua);
});

test("scans counted by day, country and device; bots and HEAD not counted; no IP or user agent stored", async () => {
  const { signup, code, call, db } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com" })).json;
  await call("GET", `/${c.slug}`, { ua: PHONE, cf: { country: "IN" } });
  await call("GET", `/${c.slug}`, { ua: IPHONE, cf: { country: "IN" } });
  await call("GET", `/${c.slug}`, { ua: DESK, cf: { country: "US" } });
  await call("GET", `/${c.slug}`, { ua: PHONE, cf: { country: "T1" } });
  await call("GET", `/${c.slug}`, { ua: PHONE });
  await call("GET", `/${c.slug}`, { ua: "WhatsApp/2.23" });
  await call("HEAD", `/${c.slug}`, { ua: PHONE });
  const s = await (await call("GET", `/api/codes/${c.id}/stats`, { key })).json();
  assert.equal(s.total, 5);
  assert.deepEqual(Object.fromEntries(s.byCountry.map((r) => [r.country, r.n])), { IN: 2, XX: 2, US: 1 });
  assert.deepEqual(Object.fromEntries(s.byDevice.map((r) => [r.device, r.n])), { mobile: 4, desktop: 1 });
  const dump = JSON.stringify(db.raw.prepare("SELECT * FROM scans").all());
  assert.ok(!/Mozilla|10\.0\.|203\./.test(dump));
});

test("a failed count never breaks the redirect", async () => {
  const { signup, code, call, db } = setup();
  const c = (await code(await signup(), { target: "example.com" })).json;
  const orig = db.prepare.bind(db);
  db.prepare = (sql) => (sql.startsWith("INSERT INTO scans") ? { bind: () => ({ run: async () => { throw new Error("write limit"); } }) } : orig(sql));
  const logs = [];
  const ol = console.log;
  console.log = (s) => logs.push(s);
  try { assert.equal((await call("GET", `/${c.slug}`, { ua: PHONE })).status, 302); } finally { console.log = ol; }
  assert.ok(logs.some((l) => l.includes("count_fail")));
});

test("stats window: free up to 30 days, Pro up to 730", async () => {
  const { signup, code, call, makePro, db } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com" })).json;
  const day = (ago) => new Date(Date.now() - ago * 86_400_000).toISOString().slice(0, 10);
  for (const ago of [0, 29, 30, 400, 800]) db.raw.prepare("INSERT INTO scans (code_id, day, country, device, n) VALUES (?, ?, 'IN', 'mobile', 1)").run(c.id, day(ago));
  let s = await (await call("GET", `/api/codes/${c.id}/stats?days=365`, { key })).json();
  assert.equal(s.days, 30);
  assert.equal(s.capped, true);
  assert.equal(s.total, 2);
  await makePro(key);
  s = await (await call("GET", `/api/codes/${c.id}/stats?days=9999`, { key })).json();
  assert.equal(s.days, 730);
  assert.equal(s.total, 4);
  s = await (await call("GET", `/api/codes/${c.id}/stats?days=abc`, { key })).json();
  assert.equal(s.days, 30);
});

test("stats CSV: numbers under 10 shown as <10, cells safe", async () => {
  const { signup, code, call, db } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com" })).json;
  const today = new Date().toISOString().slice(0, 10);
  db.raw.prepare("INSERT INTO scans (code_id, day, country, device, n) VALUES (?, ?, 'IN', 'mobile', 25), (?, ?, 'US', 'desktop', 3)").run(c.id, today, c.id, today);
  const r = await call("GET", `/api/codes/${c.id}/stats?format=csv`, { key });
  assert.match(r.headers.get("Content-Disposition"), new RegExp(`kalpa-qr-${c.slug}-scans.csv`));
  const text = await r.text();
  assert.match(text, new RegExp(`${today},28`));
  assert.match(text, /IN,25/);
  assert.match(text, /US,<10/);
  assert.match(text, /desktop,<10/);
});
