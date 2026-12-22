// Phone Veil, the phone side: the page the QR code opens (pair_url = https://…/pinveil/phone#s=..&p=..).
// 1. read s and p from the #fragment and wipe it at once (not left in history, screenshots or referrers)
// 2. POST /pair: one use only; shows the merchant name and the 4-digit match code
// 3. after the person presses "They match" on the big screen, poll GET /phone and draw each layout
// This page shows digits on purpose: it is the person's own phone. It never takes taps.
import { createApi, PinVeilError } from "./api.js";
import { CSS as PAD_CSS } from "./styles.js";

const CELLS = [0, 1, 2, 3, 4, 5, 6, 7, 8, null, 9, null];

export const PHONE_LABELS = {
  pairing: "Connecting to the keypad…",
  merchant: "You are entering your PIN at",
  checkCode: "Check the big screen shows this same code, then press “They match” there.",
  waiting: "Waiting for you to confirm on the big screen…",
  tapSame: "Tap the same spot on the big screen.",
  progress: (n, len) => n + " of " + len + " entered",
  done: "All done. You can close this page.",
  noLink: "Scan the code on the PinVeil keypad to open this page.",
  reused: "This code was already used. Start again on the big screen.",
  expired: "This pairing has ended. Start again on the big screen.",
  offline: "Can't reach PinVeil. Trying again…",
  failed: "Something went wrong. Start again on the big screen.",
};

export function readFragment(hash) {
  const m = /^#?s=([A-Za-z0-9_-]{8,64})&p=([A-Za-z0-9_-]{8,64})$/.exec(String(hash || ""));
  return m ? { s: m[1], p: m[2] } : null;
}

const PHONE_CSS = PAD_CSS + `
.pv-ph{max-width:420px;margin:0 auto;padding:16px;display:flex;flex-direction:column;gap:14px;text-align:center}
.pv-merchant{font-size:1.25rem;font-weight:700;margin:0}
.pv-code{font:700 2.4rem/1 ui-monospace,Menlo,monospace;letter-spacing:.3em;margin:0}
.pv-lay{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.pv-cell{min-height:64px;display:flex;align-items:center;justify-content:center;font:700 1.8rem/1 ui-monospace,Menlo,monospace;border-radius:12px;background:var(--pv-key-bg,#F2EEE3);border:1px solid var(--pv-border,#DCD5C3)}
.pv-cell.fn{background:transparent;border-color:transparent}
@media (prefers-color-scheme:dark){.pv-cell{background:var(--pv-key-bg,#1D2C21);border-color:var(--pv-border,#2A3A2D)}}
`;

export function startPhone(target, options) {
  const o = Object.assign({ pollMs: 1000 }, options || {});
  const el = typeof target === "string" ? document.querySelector(target) : target;
  if (!el) throw new PinVeilError("no_element", "PinVeil phone: element not found.", 0);
  const L = Object.assign({}, PHONE_LABELS, o.labels || {});
  const loc = o.location || window.location;
  const frag = readFragment(loc.hash);
  // wipe the one-time pair code from the address bar before anything else can read it
  try { if (loc.hash && window.history && history.replaceState) history.replaceState(null, "", loc.pathname + loc.search); } catch (e) { /* ignore */ }

  const host = document.createElement("div");
  const root = host.attachShadow ? host.attachShadow({ mode: "open" }) : host;
  const style = document.createElement("style");
  if (o.styleNonce) style.setAttribute("nonce", o.styleNonce);
  style.textContent = PHONE_CSS;
  const box = document.createElement("div"); box.className = "pv-ph";
  const info = document.createElement("p"); info.className = "pv-msg"; info.setAttribute("role", "status"); info.setAttribute("aria-live", "polite");
  root.append(style, box);
  el.appendChild(host);
  let dead = false, timer = null, fails = 0;
  const node = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const show = (...kids) => { box.textContent = ""; box.append(...kids); };
  const stop = () => { dead = true; clearTimeout(timer); };
  const end = (text, bad) => { stop(); info.textContent = text; info.classList.toggle("bad", !!bad); show(info); if (o.onEnd) o.onEnd({ reason: text }); };

  if (!frag) { end(L.noLink, true); return { stop }; }
  const api = createApi({ apiBase: o.apiBase, fetch: o.fetch, session: frag.s, token: "-" });
  info.textContent = L.pairing; show(info);

  let paired = null;
  function layoutGrid(layout, i, len) {
    const g = node("div", "pv-lay");
    g.setAttribute("aria-label", L.tapSame);
    CELLS.forEach((c) => {
      const v = c == null ? "" : String(layout[c] == null ? "" : layout[c]).replace(/[^0-9]/g, "").slice(0, 1);
      g.appendChild(node("div", "pv-cell" + (c == null ? " fn" : ""), v));
    });
    info.textContent = L.tapSame + " " + L.progress(i, len) + ".";
    return g;
  }

  async function poll() {
    if (dead) return;
    try {
      const r = await api.phone(frag.s, paired.phone);
      fails = 0;
      if (dead) return;
      if (r.done) return end(L.done);
      if (!r.confirmed) { info.textContent = L.waiting; }
      else if (Array.isArray(r.layout) && r.layout.length === 10) show(node("p", "pv-merchant", paired.merchant), layoutGrid(r.layout, r.i | 0, r.length | 0 || paired.length), info);
    } catch (e) {
      if (e.status === 410 || e.status === 404) return end(L.expired, true);
      if (e.status === 409) return end(L.reused, true);
      if (++fails > 5) return end(L.failed, true);
      info.textContent = L.offline;
    }
    timer = setTimeout(poll, o.pollMs);
  }

  api.pair(frag.s, frag.p).then((r) => {
    if (dead) return;
    if (!r || !r.phone || !/^[0-9]{4}$/.test(String(r.sas))) throw new PinVeilError("bad_response", "Unexpected answer.", 0);
    paired = { phone: r.phone, merchant: String(r.merchant || "").slice(0, 80), length: r.length | 0 };
    info.textContent = L.checkCode;
    show(node("p", null, L.merchant), node("p", "pv-merchant", paired.merchant), node("p", "pv-code", String(r.sas)), info);
    timer = setTimeout(poll, o.pollMs);
  }).catch((e) => {
    if (e.status === 409) return end(L.reused, true);
    if (e.status === 410 || e.status === 404) return end(L.expired, true);
    end(e.code === "network" ? L.offline.replace(" Trying again…", "") : L.failed, true);
  });

  window.addEventListener("pagehide", stop, { once: true });
  return { stop };
}
