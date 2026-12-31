// The Pro sheet shared by the story studio and the trip maker: the tier chip, the sheet and restoring a purchase by payment ID.
import { checkPro, describe as tierText, saveUnlock } from "../licence/tier.js";
import { $, on, show, text } from "../ui/dom.js";

let tell = () => {}, state = { pro: false, why: "none" };
export const onPro = (fn) => { tell = fn; };
export async function refreshPro() {
  state = await checkPro({ storage: localStorage }).catch(() => ({ pro: false, why: "offline" }));
  const chip = $("ms-tier");
  text(chip, state.pro ? "Pro" : "Free");
  chip.title = tierText(state);
  if (state.pro) chip.dataset.pro = ""; else delete chip.dataset.pro;
  text($("d-pro-state"), state.pro ? `You have ${tierText(state)}. Thank you.` : tierText(state) === "Free" ? "You're on the free plan." : `You're on the free plan: ${tierText(state).replace(/^Free · /, "")}.`);
  show($("d-pro-skill"), state.pro && state.item === "mapstory-pro");
  tell(state);
  return state;
}
export function openPro() { if (!$("d-pro").open) $("d-pro").showModal(); }
export function bindPro() {
  on($("d-pro-go"), "click", async () => {
    const id = $("d-pro-pid").value.trim(), msg = $("d-pro-msg"), btn = $("d-pro-go");
    if (!/^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/.test(id)) { msg.className = "err"; text(msg, "A payment ID starts with pay_, pp_ or dd_ and is on your receipt."); return; }
    btn.disabled = true; msg.className = ""; text(msg, "Checking your payment…");
    let last = "We could not restore it. Please try again.";
    for (const unlocks of ["mapstory-pro", "mapstory-pass"]) {
      try {
        const r = await fetch("/apps/api/restore", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ payment_id: id, unlocks }), signal: AbortSignal.timeout ? AbortSignal.timeout(20000) : undefined });
        const j = await r.json().catch(() => ({}));
        if (j.paid && saveUnlock(localStorage, j.unlock)) { await refreshPro(); btn.disabled = false; msg.className = "okmsg"; text(msg, state.pro ? "Pro is back on this device." : "Restored, but this unlock has ended."); return; }
        if (typeof j.error === "string") last = j.error.slice(0, 200);
        if (r.status === 429 || r.status === 503) break;
      } catch { last = "No connection. Please try again."; break; }
    }
    btn.disabled = false; msg.className = "err"; text(msg, last);
  });
}
