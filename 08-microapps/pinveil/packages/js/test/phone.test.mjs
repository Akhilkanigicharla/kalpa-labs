// The phone page (dist/pinveil-phone.min.js): pair, wipe the fragment, merchant + match code, live layouts.
import test from "node:test";
import assert from "node:assert/strict";
import { createFakeApi } from "../../testing/fake-api.mjs";
import { browser, waitFor, API } from "./helpers.mjs";

async function phonePage(fake, url) {
  const b = browser({ url, file: "dist/pinveil-phone.min.js" });
  const ctl = b.w.PinVeilPhone.startPhone(b.d.getElementById("pad"), { apiBase: API, fetch: fake.fetch, pollMs: 20 });
  return { b, ctl, root: b.d.querySelector("#pad > div").shadowRoot };
}

test("phone: pairs once, wipes the fragment, shows merchant + code, then each layout", async () => {
  const fake = createFakeApi({ merchant: "Corner Café" }); fake.setPin("u1", "2468");
  const ses = await fake.createSession("u1", "veil");
  const p = await phonePage(fake, ses.pair_url);
  assert.equal(p.b.w.location.hash, "", "pair code wiped from the address bar");
  const s = fake.session(ses.session);
  await waitFor(() => p.root.querySelector(".pv-code"));
  assert.equal(p.root.querySelector(".pv-code").textContent, s.sas);
  assert.equal(p.root.querySelector(".pv-merchant").textContent, "Corner Café");
  await fake.handle("POST", "/confirm", {}, JSON.stringify({ s: ses.session, t: ses.token, match: true }));
  await waitFor(() => p.root.querySelectorAll(".pv-cell").length === 12);
  const shown = () => [...p.root.querySelectorAll(".pv-cell")].map((c) => c.textContent);
  const expect = () => { const l = s.layout; return [...l.slice(0, 9), "", l[9], ""]; };
  assert.deepEqual(shown(), expect());
  await fake.handle("POST", "/tap", {}, JSON.stringify({ s: ses.session, t: ses.token, slot: 0 }));
  await waitFor(() => shown().join() === expect().join(), 2000, "new layout after a tap");
  for (let i = 0; i < 3; i++) await fake.handle("POST", "/tap", {}, JSON.stringify({ s: ses.session, t: ses.token, slot: 0 }));
  await waitFor(() => /All done/.test(p.root.textContent));
  p.ctl.stop(); p.b.close();
});

test("phone: a second scan of the same code is refused (and kills the session)", async () => {
  const fake = createFakeApi(); fake.setPin("u1", "2468");
  const ses = await fake.createSession("u1", "veil");
  const one = await phonePage(fake, ses.pair_url);
  await waitFor(() => one.root.querySelector(".pv-code"));
  const two = await phonePage(fake, ses.pair_url);
  await waitFor(() => /already used/.test(two.root.textContent));
  await waitFor(() => /ended/.test(one.root.textContent), 2000, "first phone told too");
  one.ctl.stop(); two.ctl.stop(); one.b.close(); two.b.close();
});

test("phone: no or broken fragment", async () => {
  const fake = createFakeApi();
  const p = await phonePage(fake, "https://kalpalabs.test/pinveil/phone#s=<script>&p=x");
  assert.match(p.root.textContent, /Scan the code/);
  assert.equal(fake.calls.length, 0);
  p.b.close();
});
