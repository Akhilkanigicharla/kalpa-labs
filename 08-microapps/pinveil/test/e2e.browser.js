// End-to-end proof for PinVeil v2 (Chromium, video on), against `dev/server.mjs`: the REAL API handler with an in-memory
// store and a fake secret, the PinVeil site and SDK, and the sample store-credit kiosk (examples/shop).
// 1. Kiosk, desktop 1280x800 and phone 390x844 (touch): the merchant sets a PIN through the API; the customer types it in
//    Shuffle, Earphone Shift and Phone Veil (a second browser context is the phone: it scans the QR off the kiosk's screen
//    with jsQR and the customer confirms the 4-digit code). "Approved" shows only after the merchant server's verify.
//    Also: 6 wrong PINs give the wait message, a replayed /tap is refused, a tampered page that fakes "done" isn't
//    approved, and no digit ever appears in the kiosk's DOM while a PIN is being typed.
// 2. Dashboard at 390 px with a virtual WebAuthn authenticator (CDP): passkey sign-up, project, test keys (secret shown
//    once), allowed origin, a signed webhook test checked by the shop with the node kit, usage and events.
// Screenshots and videos go to test-results/e2e/ (CI artifact "pinveil-e2e"). Run: `npm run test:e2e` after
// `(cd ../../00-hq/site && npm ci --ignore-scripts)` and `npm i --no-save playwright@1.56.0 jsqr@1.4.0 && npx playwright install chromium`.
"use strict";
const { test, before, after } = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const jsQR = require("jsqr");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "test-results", "e2e");
const VID = path.join(OUT, ".raw-video");
const PROFILES = [
  { tag: "desktop", ctx: { viewport: { width: 1280, height: 800 } } },
  { tag: "phone", ctx: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true } },
];
const PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
const PIN = "4821";

let dev, pv, browser;
const shot = (page, name) => page.screenshot({ path: path.join(OUT, name + ".png") });

before(async () => {
  fs.mkdirSync(VID, { recursive: true });
  dev = await (await import("../dev/server.mjs")).startDev({ apiPort: 0, shopPort: 0, log: () => {} });
  const { PinVeil } = await import("../packages/node/src/index.mjs");
  pv = new PinVeil(dev.secretKey, { apiBase: dev.apiBase });
  browser = await chromium.launch();
});
after(async () => {
  if (browser) await browser.close();
  if (dev) await dev.close();
  fs.rmSync(VID, { recursive: true, force: true });
});

async function newContext(opts, name) {
  const ctx = await browser.newContext({ ...opts, recordVideo: { dir: VID, size: opts.viewport } });
  const page = await ctx.newPage(), problems = [];
  page.setDefaultTimeout(20000);
  page.on("pageerror", (e) => problems.push("page error: " + e));
  page.on("console", (m) => { if (m.type() === "error" && /Content Security Policy|Refused to|Uncaught/.test(m.text())) problems.push(m.text()); });
  return { ctx, page, problems, async close() { await ctx.close(); await page.video().saveAs(path.join(OUT, name + ".webm")); } };
}

// Reads the pad picture the way the customer's eyes do (the page itself can't: it's a cross-origin image).
// Returns slot -> digit, from the SVG's text positions (slots 0-8 rows of three, slot 9 bottom middle).
function readPad(svg) {
  const out = new Array(10);
  for (const [, x, y, d] of svg.matchAll(/<text x="(\d+)" y="(\d+)">(\d)<\/text>/g)) {
    const col = (Number(x) - 50) / 100, row = (Number(y) - 64) / 100;
    out[row === 3 ? 9 : row * 3 + col] = d;
  }
  return out;
}
const keyAt = (page, slot) => page.locator(".pv-grid button").nth(slot < 9 ? slot : 10);   // grid: slots 0-8, [fn] 9 [fn]
const press = (loc, touch) => (touch ? loc.tap() : loc.click());

// Every piece of text a person or a script could read off the kiosk: the page, the pad's shadow DOM and its labels.
async function assertNoDigits(page, when) {
  const text = await page.evaluate(() => {
    const out = [document.body.innerText];
    const walk = (root) => root.querySelectorAll("*").forEach((e) => {
      for (const a of ["aria-label", "alt", "title", "placeholder"]) if (e.getAttribute(a)) out.push(e.getAttribute(a));
      if (e.shadowRoot) {
        out.push([...e.shadowRoot.childNodes].filter((n) => n.nodeName !== "STYLE").map((n) => n.textContent).join(" "));
        walk(e.shadowRoot);
      }
    });
    walk(document);
    return out.join(" | ");
  });
  assert.doesNotMatch(text, /[0-9]/, "a digit appeared in the kiosk DOM " + when + ": " + text.slice(0, 300));
}

async function padReady(page, i) {
  await page.waitForFunction((i) => {
    const r = document.querySelector(".pinveil-host") && document.querySelector(".pinveil-host").shadowRoot;
    const im = r && r.querySelector(".pv-img"), w = r && r.querySelector(".pv");
    return im && w && !w.classList.contains("pv-busy") && (im.getAttribute("src") || "").includes("&i=" + i) && im.complete && im.naturalWidth > 0;
  }, i);
  const src = await page.locator(".pv-img").getAttribute("src");
  return new URL(src).searchParams;
}

async function openKiosk(page, customer, mode, touch) {
  await page.goto(dev.shopOrigin + "/");
  await page.fill("#customer", customer);
  const started = page.waitForResponse((r) => r.url().endsWith("/start"));
  await press(page.locator(`[data-mode="${mode}"]`), touch);
  return (await (await started).json()).session;
}

// Types `pin` on a shuffle or shift pad: reads each picture, taps the key position that holds the right figure.
async function typeOnScreen(page, pin, touch, { onStep } = {}) {
  for (let i = 0; i < pin.length; i++) {
    const q = await padReady(page, i);
    await assertNoDigits(page, "at step " + i);
    const step = await (await fetch(`${dev.apiBase}/step?s=${q.get("s")}&t=${q.get("t")}`)).json();   // Earphones: what they hear
    const lay = readPad(await (await fetch(`${dev.apiBase}/pad?${q}`)).text());
    if (onStep) await onStep(i);
    await press(keyAt(page, lay.indexOf(String((Number(pin[i]) + (step.k || 0)) % 10))), touch);
  }
}

async function finished(page) {
  const fin = await page.waitForResponse((r) => r.url().endsWith("/finish"), { timeout: 20000 });
  const body = await fin.json();
  await page.waitForFunction(() => document.getElementById("status").textContent !== "");
  return { body, status: await page.locator("#status").textContent() };
}

for (const P of PROFILES) {
  const touch = !!P.ctx.hasTouch, t = P.tag;
  test(`kiosk ${t}: Shuffle, Earphones, Phone Veil approved only by the merchant server; lockout, replay and tamper refused`, { timeout: 300000 }, async () => {
    const k = await newContext(P.ctx, `${t}-kiosk`), page = k.page;
    const taps = [];
    page.on("request", (r) => { if (r.url().endsWith("/pinveil/api/v1/tap") && r.method() === "POST") taps.push(r.postData()); });
    try {
      // The merchant enrols customers through the API with its secret key (server side).
      for (const u of ["ok", "lock", "tamper"]) assert.deepStrictEqual(await pv.accounts.set(`${t}_${u}`, PIN), { user: `${t}_${u}`, length: 4 });

      // Shuffle: right PIN -> "Approved" only after the shop's server called /verify.
      await page.goto(dev.shopOrigin + "/");
      await shot(page, `${t}-01-kiosk`);
      let sid = await openKiosk(page, `${t}_ok`, "shuffle", touch);
      let fin = finished(page);
      await typeOnScreen(page, PIN, touch, { onStep: (i) => (i === 1 ? shot(page, `${t}-02-shuffle-pad`) : null) });
      let r = await fin;
      assert.deepStrictEqual(r.body, { approved: true, wait_s: 0 });
      assert.match(r.status, /^Approved/);
      await shot(page, `${t}-03-shuffle-approved`);
      await assert.rejects(pv.verify(sid), (e) => e.status === 404, "the shop already read the result once; it can't be read again");
      // Replay: the last /tap the kiosk sent, sent again by someone who copied it off the network.
      const replay = await fetch(dev.apiBase + "/tap", { method: "POST", headers: { "content-type": "application/json", origin: dev.shopOrigin }, body: taps[taps.length - 1] });
      assert.strictEqual(replay.status, 410, "replayed /tap refused");
      assert.strictEqual((await replay.json()).error.code, "expired");

      // Earphone Shift: the pad speaks "add k"; the customer taps the last figure of digit + k.
      sid = await openKiosk(page, `${t}_ok`, "shift", touch);
      await page.getByRole("button", { name: "My earphones are in" }).waitFor();
      await assertNoDigits(page, "at the earphones prompt");
      await shot(page, `${t}-04-shift-earphones`);
      await press(page.getByRole("button", { name: "My earphones are in" }), touch);
      fin = finished(page);
      await typeOnScreen(page, PIN, touch, { onStep: (i) => (i === 0 ? shot(page, `${t}-05-shift-pad`) : null) });
      r = await fin;
      assert.strictEqual(r.body.approved, true);
      assert.match(r.status, /^Approved/);

      // Phone Veil: the phone (second context) scans the QR on the kiosk's screen and the customer confirms the code.
      sid = await openKiosk(page, `${t}_ok`, "veil", touch);
      await page.locator(".pv-qr svg").waitFor();
      await assertNoDigits(page, "while the QR shows");
      await shot(page, `${t}-06-veil-qr`);
      const png = await page.locator(".pv-qr").screenshot();
      const ph = await newContext(PHONE, `${t}-phone`), phone = ph.page;
      try {
        const px = await phone.evaluate(async (b64) => {   // the phone's camera: pixels of the kiosk's screen
          const im = new Image(); im.src = "data:image/png;base64," + b64; await im.decode();
          const c = document.createElement("canvas"), m = 24; c.width = im.width + 2 * m; c.height = im.height + 2 * m;
          const x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(im, m, m);
          return { w: c.width, h: c.height, d: Array.from(x.getImageData(0, 0, c.width, c.height).data) };
        }, png.toString("base64"));
        const qr = jsQR(Uint8ClampedArray.from(px.d), px.w, px.h);
        assert.ok(qr, "QR code decoded from the kiosk screen");
        assert.match(qr.data, new RegExp("^" + dev.apiOrigin + "/pinveil/phone#s=ses_"));
        await phone.goto(qr.data);
        assert.strictEqual(new URL(phone.url()).hash, "", "pair code wiped from the phone's address bar");
        await phone.waitForSelector("#vMatch:not(.hidden)");
        assert.strictEqual(await phone.locator("#merchant").textContent(), "Corner Store");
        // Bug fixed 22 Dec: the hosted phone page told people to press "Codes match", a button the SDK pad doesn't have.
        assert.doesNotMatch(await phone.locator("#vMatch").innerText(), /Codes match/, "phone instructions fit the SDK's buttons");
        const sas = await phone.locator("#sas").textContent();
        assert.match(sas, /^[0-9]{4}$/);
        await page.locator(".pv-sas").waitFor();
        const words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
        const label = await page.locator(".pv-sas").getAttribute("aria-label");
        for (const d of sas) assert.ok(label.includes(words[d]), "the kiosk shows the same match code: " + label);
        await assertNoDigits(page, "while the match code shows");
        await shot(page, `${t}-07-veil-match-kiosk`);
        await shot(phone, `${t}-08-veil-match-phone`);
        await press(page.getByRole("button", { name: "They match" }), touch);
        await phone.waitForSelector("#vKeys:not(.hidden)");
        await page.locator(".pv-stage.blank").waitFor();
        fin = finished(page);
        for (let i = 0; i < PIN.length; i++) {
          await phone.waitForFunction((n) => document.getElementById("progress").getAttribute("aria-label").startsWith(n + " of"), i);
          const cells = await phone.$$eval("#grid .bigcell:not(.fn)", (cs) => cs.map((c) => c.textContent));
          await page.waitForFunction(() => { const w = document.querySelector(".pinveil-host").shadowRoot.querySelector(".pv"); return !w.classList.contains("pv-busy"); });
          await assertNoDigits(page, "on the blank veil pad, step " + i);
          if (i === 1) { await shot(phone, `${t}-09-veil-phone-keys`); await shot(page, `${t}-10-veil-kiosk-blank`); }
          await press(keyAt(page, cells.indexOf(PIN[i])), touch);
        }
        r = await fin;
        assert.strictEqual(r.body.approved, true);
        assert.match(r.status, /^Approved/);
        await phone.waitForSelector("#vEnd:not(.hidden)");
        await shot(phone, `${t}-11-veil-phone-done`);
        assert.deepStrictEqual(ph.problems, [], "phone page errors");
      } finally { await ph.close(); }
      await shot(page, `${t}-12-veil-approved`);

      // A tampered page: halfway through, its script tells the shop "done, it matched". The shop asks PinVeil and says no.
      sid = await openKiosk(page, `${t}_tamper`, "shuffle", touch);
      const q = await padReady(page, 0);
      const lay = readPad(await (await fetch(`${dev.apiBase}/pad?${q}`)).text());
      await press(keyAt(page, lay.indexOf(PIN[0])), touch);
      await padReady(page, 1);
      const forged = await page.evaluate((s) => fetch("/finish", { method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ session: s, result: "match", approved: true }) }).then((x) => x.json()), sid);
      assert.deepStrictEqual(forged, { approved: false }, "a faked 'done' is not approved");
      await page.evaluate(() => { document.getElementById("status").textContent = "Approved (written by a tampered page)"; });
      await shot(page, `${t}-13-tampered-page`);
      // ...and the real result, when it comes, is still only the merchant server's to read.
      const forged2 = await (await fetch(dev.shopOrigin + "/finish", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ session: "ses_" + "A".repeat(32) }) })).json();
      assert.deepStrictEqual(forged2, { approved: false }, "an invented session id is not approved");

      // Six wrong PINs: five free tries, then the shop shows the wait the server asks for; a new start is refused too.
      for (let n = 1; n <= 6; n++) {
        await openKiosk(page, `${t}_lock`, "shuffle", touch);
        fin = finished(page);
        await typeOnScreen(page, "9047", touch);
        r = await fin;
        assert.strictEqual(r.body.approved, false, "wrong PIN " + n);
        if (n < 6) assert.match(r.status, /didn't match/);
      }
      assert.strictEqual(r.body.wait_s, 30);
      assert.match(r.status, /Too many wrong tries\. Please wait 30 seconds/);
      await shot(page, `${t}-14-locked-wait`);
      await page.fill("#customer", `${t}_lock`);
      const again = page.waitForResponse((x) => x.url().endsWith("/start"));
      await press(page.locator('[data-mode="shuffle"]'), touch);
      assert.match((await (await again).json()).error, /Please wait \d+ seconds/);
      await assert.rejects(pv.sessions.create({ user: `${t}_lock`, mode: "shuffle" }), (e) => e.status === 423 && e.retryAfterS > 0);
      await shot(page, `${t}-15-locked-start-refused`);
      assert.deepStrictEqual(k.problems, [], "kiosk page errors or CSP violations");
    } finally { await k.close(); }
  });
}

test("dashboard 390 px: passkey sign-up, project, test keys once, allowed origin, signed webhook test, usage and events", { timeout: 300000 }, async () => {
  const d = await newContext(PHONE, "dashboard-390"), page = d.page;
  const cdp = await d.ctx.newCDPSession(page);
  await cdp.send("WebAuthn.enable");
  await cdp.send("WebAuthn.addVirtualAuthenticator", { options: { protocol: "ctap2", transport: "internal", hasResidentKey: true,
    hasUserVerification: true, isUserVerified: true, automaticPresenceSimulation: true } });
  const base = dev.apiOrigin + "/pinveil/dashboard/";
  const noSideways = async (name) => assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), name + ": no sideways scroll at 390 px");
  const secretDialog = async () => {
    await page.waitForSelector("#dlgSecret[open]");
    return page.$$eval("#secRows input", (xs) => xs.map((x) => x.value));
  };
  const closeSecret = async () => { await page.locator("#secOk").tap(); await page.locator("#secDone").tap(); await page.waitForSelector("#dlgSecret:not([open])", { state: "attached" }); };
  try {
    await page.goto(base);
    await page.waitForSelector("#auth:not(.hidden)");
    await shot(page, "dash-01-signed-out");
    await noSideways("signed out");

    // Sign up with a passkey (the virtual authenticator answers like Touch ID would).
    await page.fill("#bizName", "Corner Store");
    await page.locator("#signupBtn").tap();
    await page.waitForSelector("#empty:not(.hidden)");
    await shot(page, "dash-02-signed-up");

    // First project.
    await page.fill("#projName0", "Front desk");
    await page.locator("#emptyBtn").tap();
    await page.waitForSelector("#v-keys:not([hidden])");
    await shot(page, "dash-03-project");

    // Test keys: the secret is shown once, then only a hint.
    await page.getByRole("button", { name: "Create test keys" }).tap();
    const [sk, pk] = await secretDialog();
    assert.match(sk, /^pv_secret_test_[A-Za-z0-9_-]{43}$/);
    assert.match(pk, /^pv_pub_test_/);
    await shot(page, "dash-04-secret-once");
    await closeSecret();
    await page.getByText("Active").first().waitFor();
    assert.ok(!(await page.content()).includes(sk), "the full secret key isn't on the page after the dialog closes");
    await shot(page, "dash-05-keys-hint");
    await noSideways("keys");

    // Allowed website.
    await page.evaluate(() => { location.hash = "#settings"; });
    await page.waitForSelector("#v-settings:not([hidden])");
    await page.fill("#originIn", "https://shop.example.com");
    await page.locator("#originAdd").tap();
    await page.locator("#originList", { hasText: "https://shop.example.com" }).waitFor();

    // Test webhook: the shop's /webhook checks the signature with the node kit's verifyWebhook.
    await page.fill("#hook-test", `https://hooks.example.com/webhook`);
    await page.locator("#hooksBox form").first().getByRole("button", { name: "Add webhook" }).tap();
    const [whsec] = await secretDialog();
    assert.match(whsec, /^pv_hook_/);
    await closeSecret();
    const sendTest = () => page.locator("#hooksBox form").first().getByRole("button", { name: "Send test event" });
    await sendTest().tap();
    await page.locator("#hooksBox .msg.bad").waitFor();     // the shop doesn't know the secret yet: signature refused
    assert.match(await page.locator("#hooksBox .msg.bad").textContent(), /HTTP 400/);
    dev.setWebhookSecret(whsec);
    await sendTest().tap();
    await page.locator("#hooksBox .msg.ok").waitFor();
    assert.match(await page.locator("#hooksBox .msg.ok").textContent(), /Delivered: your endpoint answered HTTP 200/);
    assert.ok(dev.shop.events.some((e) => e.type === "webhook.test"), "the shop verified and kept the test event");
    await shot(page, "dash-06-origin-and-webhook");
    await noSideways("settings");

    // Use the new key from a server: one PIN entry, so usage and events have something to show.
    const { PinVeil } = await import("../packages/node/src/index.mjs");
    const mine = new PinVeil(sk, { apiBase: dev.apiBase });
    await mine.accounts.set("dash_user", PIN);
    const s = await mine.sessions.create({ user: "dash_user", mode: "shuffle" });
    for (const digit of PIN) {
      const st = await (await fetch(`${dev.apiBase}/step?s=${s.session}&t=${s.token}`)).json();
      const lay = readPad(await (await fetch(`${dev.apiBase}/pad?s=${s.session}&t=${s.token}&i=${st.i}`)).text());
      await fetch(dev.apiBase + "/tap", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ s: s.session, t: s.token, slot: lay.indexOf(digit) }) });
    }
    assert.strictEqual((await mine.verify(s.session)).result, "match");
    for (let n = 0; n < 50 && !dev.shop.events.some((e) => e.type === "pin.verified"); n++) await new Promise((ok) => setTimeout(ok, 100));
    assert.ok(dev.shop.events.some((e) => e.type === "pin.verified" && e.data.user === "dash_user"), "signed pin.verified webhook reached the shop");

    await page.evaluate(() => { location.hash = "#overview"; });
    await page.waitForSelector("#v-overview:not([hidden])");
    await page.waitForFunction(() => /1 test/.test((document.querySelector("#usageChart svg") || { getAttribute: () => "" }).getAttribute("aria-label") || ""));
    await shot(page, "dash-07-usage");
    await noSideways("overview");

    await page.evaluate(() => { location.hash = "#events"; });
    await page.waitForSelector("#v-events:not([hidden])");
    await page.locator('#evMode [data-mode="test"]').tap();
    await page.locator("#evRows tr", { hasText: "dash_user" }).first().waitFor();
    await shot(page, "dash-08-events");
    await noSideways("events");
    assert.deepStrictEqual(d.problems, [], "dashboard page errors or CSP violations");
  } finally { await d.close(); }
});
