// Paying without leaving the studio: the shared Kalpa pay sheet (site: /pay/sheet.js) over the page. When the payment is in, Pro
// goes on and whatever the buyer asked for carries on by itself. A payment whose page closed is finished on the next visit.
// The links to the full checkout pages stay as they are, for a browser where the sheet can't load.
import { closePro, keepUnlock, refreshPro } from "./pro-sheet.js";
import { on, toast } from "../ui/dom.js";

const NAMES = ["mapstory-pro", "mapstory-pass"]; // in the order of the sheet's offers
const LINK = /^\/apps\/pay\/mapstory-(pro|pass)-(in|intl)\/$/;

async function unlocked(r, then) {
  if (r.unlock) keepUnlock(r.unlock);
  const s = await refreshPro();
  closePro();
  if (!s.pro) {
    toast("Your payment is in. Pro turns on as soon as we can check it; please reload in a minute.", { ms: 9000 });
    return;
  }
  toast("Paid. Pro is on.");
  if (r.want && then) then(r.want);
}
// want: what to carry on with, like { quality: "1080p" }. then(want) does it. Returns false when there is no sheet to show.
export function pay({ offer = 0, side = "", want = null, then = null } = {}) {
  if (!window.KalpaPay) return false;
  const region = side || (document.documentElement.dataset.region === "in" ? "in" : ""),
    page = `/apps/pay/mapstory-${offer ? "pass" : "pro"}-${region || "intl"}/`;
  window.KalpaPay.open({
    group: "mapstory-pro",
    unlocks: NAMES,
    offer,
    side: region,
    page,
    want,
    onPaid: (r) => unlocked(r, then),
  });
  return true;
}
// The price links on this page open the sheet instead of leaving it.
export function bindPay(then) {
  on(document, "click", (e) => {
    const a = e.target.closest && e.target.closest("a[href]"),
      m = a && LINK.exec(a.getAttribute("href"));
    if (!m || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if (pay({ offer: m[1] === "pass" ? 1 : 0, side: m[2], then })) e.preventDefault();
  });
}
// On every start: was there a payment this browser never heard back from? With the 30-day pass on, a lifetime payment still counts.
export async function finishPayment(state, then) {
  const names = NAMES.slice(0, state.pro ? NAMES.indexOf(state.item) : NAMES.length);
  if (!names.length || !window.KalpaPay) return;
  const r = await window.KalpaPay.resume(names);
  if (r && r.state === "paid") await unlocked({ unlock: r.unlock, want: r.order.want }, then);
}
