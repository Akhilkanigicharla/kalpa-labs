// The Pro sheet shared by the story studio and the trip maker: the tier chip, the sheet and restoring a purchase by payment ID.
import { checkPro, describe as tierText, saveUnlock, storedUnlocks } from "../licence/tier.js";
import { $, on, show, text } from "../ui/dom.js";

// Where unlocks are kept: this browser's storage, or this tab's memory when a private window blocks storage.
const memo = new Map();
const storage = {
  getItem(k) { try { const v = localStorage.getItem(k); if (v !== null) return v; } catch { /* blocked: use the memory */ } return memo.has(k) ? memo.get(k) : null; },
  setItem(k, v) { memo.set(k, v); try { localStorage.setItem(k, v); } catch { /* blocked: the memory has it */ } },
  removeItem(k) { memo.delete(k); try { localStorage.removeItem(k); } catch { /* blocked */ } },
};
let tell = () => {}, state = { pro: false, why: "none" };
export const onPro = (fn) => { tell = fn; };
export async function refreshPro() {
  state = await checkPro({ storage }).catch(() => ({ pro: false, why: "offline" }));
  const chip = $("ms-tier");
  text(chip, state.pro ? "Pro" : "Free");
  chip.title = tierText(state);
  if (state.pro) chip.dataset.pro = ""; else delete chip.dataset.pro;
  text($("d-pro-state"), state.pro ? `You have ${tierText(state)}. Thank you.` : tierText(state) === "Free" ? "You're on the free plan." : `You're on the free plan: ${tierText(state).replace(/^Free · /, "")}.`);
  show($("d-pro-skill"), state.pro && state.item === "mapstory-pro");
  paidWith();
  tell(state);
  return state;
}
// With Pro on: the receipt's payment ID, and the way to open Pro on another device.
function paidWith() {
  const u = state.pro ? storedUnlocks(storage).find((x) => x.item === state.item) : null, box = $("d-pro-move");
  show(box, !!u && !!window.KalpaMove);
  for (const el of $("d-pro").querySelectorAll(".plans, .plans ~ p:not([id])")) el.classList.toggle("owned", !!u && u.item === "mapstory-pro"); // nothing left to buy
  show($("d-pro-id"), !!u);
  if (!u) return;
  text($("d-pro-id"), `Payment ID: ${u.pid}`);
  if (window.KalpaMove) window.KalpaMove.fill(box, u);
}
export function closePro() { if ($("d-pro").open) $("d-pro").close(); }
export function keepUnlock(u) { return saveUnlock(storage, u); }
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
        if (j.paid && saveUnlock(storage, j.unlock)) { await refreshPro(); btn.disabled = false; msg.className = "okmsg"; text(msg, state.pro ? "Pro is back on this device." : "Restored, but this unlock has ended."); return; }
        if (typeof j.error === "string") last = j.error.slice(0, 200);
        if (r.status === 429 || r.status === 503) break;
      } catch { last = "No connection. Please try again."; break; }
    }
    btn.disabled = false; msg.className = "err"; text(msg, last);
  });
}
