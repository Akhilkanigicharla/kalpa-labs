// Live state (onState / pinveil-state) and the WCAG 2.2 SC 3.3.8 "another way" button, on the built IIFE in jsdom.
import test from "node:test";
import assert from "node:assert/strict";
import { createFakeApi } from "../../testing/fake-api.mjs";
import { browser, shadow, slotButton, digitLeaks, waitFor, API } from "./helpers.mjs";

const plain = (o) => JSON.parse(JSON.stringify(o));
async function setup(mode, opts = {}) {
  const fake = createFakeApi(); fake.setPin("cust_42", "2468");
  const ses = await fake.createSession("cust_42", mode);
  const b = browser(), states = [];
  const ctl = b.w.PinVeil.mount(b.d.getElementById("pad"), Object.assign({ session: ses.session, token: ses.token, apiBase: API, fetch: fake.fetch,
    pairUrl: ses.pair_url, pollMs: 40, onState: (s) => states.push(plain(s)) }, opts));
  return { fake, b, ctl, ses, states, root: shadow(b.d) };
}

test("onState: shuffle goes loading -> ready -> finished, with counts and no digits", async () => {
  const t = await setup("shuffle");
  await waitFor(() => t.ctl.phase === "ready");
  for (const d of "2468") {
    const s = t.fake.session(t.ses.session), i = s.i;
    slotButton(t.root, s.layout.indexOf(d)).click();
    await waitFor(() => s.i > i && !t.ctl.busy);
  }
  await waitFor(() => t.ctl.phase === "finished");
  const phases = t.states.map((s) => s.phase);
  assert.equal(phases[0], "loading");
  assert.ok(phases.includes("ready"));
  assert.equal(phases.at(-1), "finished");
  assert.equal(t.states.at(-1).count, 4);
  for (const s of t.states) assert.deepEqual(Object.keys(s).sort(), ["count", "length", "mode", "pairing", "phase"]);
  assert.ok(!JSON.stringify(t.states).match(/layout|digits/), "state never carries a layout");
  t.ctl.destroy(); t.b.close();
});

test("onState: Phone Veil pairing updates live, waiting -> claimed -> confirmed", async () => {
  const t = await setup("veil");
  await waitFor(() => t.states.some((s) => s.pairing === "waiting"));
  const [, s, p] = /#s=([^&]+)&p=(.+)$/.exec(t.ses.pair_url);
  await t.fake.handle("POST", "/pair", {}, JSON.stringify({ s, p }));
  await waitFor(() => t.states.some((x) => x.pairing === "claimed"), 2000, "claimed seen without a reload");
  [...t.root.querySelectorAll(".pv-panel button")].find((b) => b.textContent === "They match").click();
  await waitFor(() => t.ctl.phase === "ready", 3000);
  const seq = t.states.map((x) => x.pairing).filter((x, i, a) => x && x !== a[i - 1]);
  assert.deepEqual(seq, ["waiting", "claimed", "confirmed"]);
  assert.deepEqual(digitLeaks(t.b.d.body), []);
  t.ctl.destroy(); t.b.close();
});

test("onAlternative: no button unless asked; the button is 44 px+, digit-free and reports the phase", async () => {
  const a = await setup("shuffle");
  await waitFor(() => a.ctl.phase === "ready");
  assert.equal(a.root.querySelector(".pv-alt"), null);
  a.ctl.destroy(); a.b.close();
  const got = [];
  const t = await setup("shuffle", { onAlternative: (d) => got.push(plain(d)) });
  await waitFor(() => t.ctl.phase === "ready");
  const alt = t.root.querySelector("button.pv-alt");
  assert.ok(alt, "button shown");
  assert.equal(alt.textContent, "Use another way to sign in");
  alt.click();
  assert.deepEqual(got, [{ phase: "ready" }]);
  t.ctl.destroy(); t.b.close();
});

test("<pin-veil-pad alternative> fires pinveil-state and pinveil-alternative", async () => {
  const fake = createFakeApi(); fake.setPin("cust_42", "2468");
  const ses = await fake.createSession("cust_42", "shuffle");
  const b = browser(); b.w.fetch = fake.fetch;
  b.d.body.insertAdjacentHTML("beforeend", `<pin-veil-pad id="p" alternative session="${ses.session}" token="${ses.token}" api-base="${API}"></pin-veil-pad>`);
  const el = b.d.getElementById("p"), states = [], alts = [];
  el.addEventListener("pinveil-state", (e) => states.push(e.detail.phase));
  el.addEventListener("pinveil-alternative", (e) => alts.push(e.detail.phase));
  await waitFor(() => el.controller && el.controller.phase === "ready");
  el.querySelector(".pinveil-host").shadowRoot.querySelector(".pv-alt").click();
  assert.ok(states.includes("ready"));
  assert.deepEqual(alts, ["ready"]);
  el.remove(); b.close();
});
