// React, Vue and Svelte wrappers (dist/esm) mounted in jsdom against the fake API.
import test from "node:test";
import assert from "node:assert/strict";
import { createFakeApi } from "../../testing/fake-api.mjs";
import { JSDOM, VirtualConsole, waitFor, API, slotButton } from "./helpers.mjs";

const vc = new VirtualConsole();
vc.on("jsdomError", (e) => { if (!/Not implemented/.test(e.message)) console.error(e); });
const dom = new JSDOM("<!doctype html><html><body></body></html>", { url: "https://shop.test/", pretendToBeVisual: true, virtualConsole: vc });
const w = dom.window;
w.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} });
for (const k of ["window", "document", "HTMLElement", "Element", "Node", "CustomEvent", "Event", "customElements", "CSSStyleSheet", "getComputedStyle", "matchMedia", "MutationObserver", "SVGElement", "requestAnimationFrame", "cancelAnimationFrame"]) {
  Object.defineProperty(globalThis, k, { value: k === "window" ? w : w[k], configurable: true, writable: true });
}
// the pad updates React state from network replies, outside act(): tell React this is not an act() test
globalThis.IS_REACT_ACT_ENVIRONMENT = false;

async function fresh() {
  const fake = createFakeApi(); fake.setPin("cust_42", "4071");
  const ses = await fake.createSession("cust_42", "shuffle");
  const box = document.createElement("div"); document.body.appendChild(box);
  return { fake, ses, box };
}
async function enter(fake, ses, box, getCtlBusy) {
  const root = () => box.querySelector(".pinveil-host").shadowRoot;
  for (const d of "4071") {
    const s = fake.session(ses.session), i = s.i;
    slotButton(root(), s.layout.indexOf(d)).click();
    await waitFor(() => s.i > i && !getCtlBusy(), 2000, "tap");
  }
}
const busyOf = (box) => () => box.querySelector(".pinveil-host").shadowRoot.querySelector(".pv").classList.contains("pv-busy");

test("React: <PinVeilPad> and usePinVeil mount, report count-only progress and done, unmount cleanly", async () => {
  const React = await import("react");
  const { createRoot } = await import("react-dom/client");
  const { flushSync } = await import("react-dom");
  const { PinVeilPad, usePinVeil } = await import("../dist/esm/react.js");
  const { fake, ses, box } = await fresh();
  const done = [];
  let hookState = null;
  function App() {
    const pad = usePinVeil({ session: ses.session, token: ses.token, apiBase: API, fetch: fake.fetch, onDone: (d) => done.push(d) });
    hookState = pad;
    return React.createElement("div", { ref: pad.ref });
  }
  const r = createRoot(box);
  flushSync(() => r.render(React.createElement(App)));
  await waitFor(() => box.querySelector(".pinveil-host"), 2000, "pad");
  await waitFor(() => hookState && hookState.length === 4, 2000, "hook length");
  await enter(fake, ses, box, busyOf(box));
  await waitFor(() => done.length === 1 && hookState.done, 2000, "done");
  assert.equal(done[0].session, ses.session);
  assert.equal(hookState.count, 4);
  flushSync(() => r.unmount());
  assert.equal(box.querySelector(".pinveil-host"), null);

  const second = await fresh();
  const r2 = createRoot(second.box);
  flushSync(() => r2.render(React.createElement(PinVeilPad, { session: second.ses.session, token: second.ses.token, apiBase: API, fetch: second.fake.fetch, className: "pad" })));
  await waitFor(() => second.box.querySelector("div.pad .pinveil-host"), 2000, "component");
  flushSync(() => r2.unmount());
});

test("Vue: <PinVeilPad> emits change and done", async () => {
  const { createApp, h } = await import("vue");
  const { PinVeilPad } = await import("../dist/esm/vue.js");
  const { fake, ses, box } = await fresh();
  const changes = [], done = [];
  const app = createApp({ render: () => h(PinVeilPad, { session: ses.session, token: ses.token, apiBase: API, onChange: (d) => changes.push(d.count), onDone: (d) => done.push(d) }) });
  // the Vue wrapper has no fetch prop; give the page a fetch that reaches the fake
  globalThis.fetch = fake.fetch;
  app.mount(box);
  await waitFor(() => box.querySelector(".pinveil-host"), 2000, "pad");
  await waitFor(() => box.querySelector(".pinveil-host").shadowRoot.querySelector(".pv-img").getAttribute("src"), 2000, "picture");
  await enter(fake, ses, box, busyOf(box));
  await waitFor(() => done.length === 1, 2000, "done");
  assert.deepEqual(changes.slice(-1), [4]);
  app.unmount();
  assert.equal(box.querySelector(".pinveil-host"), null);
});

test("Svelte action: mounts, restarts on a new session, destroys", async () => {
  const { pinveil } = await import("../dist/esm/svelte.js");
  const { fake, ses, box } = await fresh();
  const act = pinveil(box, { session: ses.session, token: ses.token, apiBase: API, fetch: fake.fetch });
  const first = await waitFor(() => box.querySelector(".pinveil-host"), 2000, "pad");
  act.update({ session: ses.session, token: ses.token, apiBase: API, fetch: fake.fetch });
  assert.equal(box.querySelector(".pinveil-host"), first, "same session: same pad");
  const ses2 = await fake.createSession("cust_42", "shuffle");
  act.update({ session: ses2.session, token: ses2.token, apiBase: API, fetch: fake.fetch });
  assert.notEqual(box.querySelector(".pinveil-host"), first, "new session: new pad");
  act.destroy();
  assert.equal(box.querySelector(".pinveil-host"), null);
});
