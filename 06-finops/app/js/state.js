// Ledger Peaks page state, settings keys and the X-ray engine (worker.js, a module Web Worker on this device).
import { read, showAlert } from "./dom.js";
import { money } from "./view.js";

export const SUPPORT = "hustlerlobo29@gmail.com";
export const KEYS = { settings: "lp-settings", form: "lp-pack-form", theme: "lp-theme", unlock: "kalpa-unlock:ledgerpeaks" };
const inIndia = (() => { try { return /^Asia\/(Kolkata|Calcutta)$/.test(Intl.DateTimeFormat().resolvedOptions().timeZone); } catch { return false; } })();
const DEFAULTS = { currency: inIndia ? "INR" : "USD", harness: 0, mask: true, from: "", to: "", provider: "", switchFrom: "", switchTo: "", batchShare: 0.25, hitRate: 0.5 };
export const st = {
  files: new Map(), seq: 0, result: null, table: null, live: false, settings: { ...DEFAULTS, ...read(KEYS.settings, {}) },
  hidden: new Set(), undo: null, form: read(KEYS.form, {}), pack: null, packState: "locked", chartSel: -1, sort: {},
};
export const opts = () => ({ currency: st.settings.currency, fx: st.result && st.result.prices.fx });
export const $m = (usd, d) => money(usd, { ...opts(), digits: d });

let worker = null;
export function startWorker(onMessage) {
  const fail = () => showAlert("The X-ray engine could not start in this browser. Please use a current Chrome, Edge, Firefox or Safari.");
  try {
    worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
    worker.onmessage = ({ data }) => onMessage(data);
    worker.onerror = fail;
  } catch { fail(); }
}
export const send = (m) => worker && worker.postMessage(m);
