// Pro: the tier chip, the Pro sheet and restoring a purchase by payment ID.

import { checkPro, describe as tierText, saveUnlock } from "../licence/tier.js";
import { $, on, show, text } from "../ui/dom.js";
import { app } from "./ctx.js";
import { draw } from "./preview.js";

export async function refreshPro() {
  app.pro = await checkPro({ storage: localStorage }).catch(() => ({ pro: false, why: "offline" }));
  const chip = $("ms-tier");
  text(chip, app.pro.pro ? "Pro" : "Free");
  chip.title = tierText(app.pro);
  if (app.pro.pro) chip.dataset.pro = ""; else delete chip.dataset.pro;
  text($("d-pro-state"), app.pro.pro ? `You have ${tierText(app.pro)}. Thank you.` : tierText(app.pro) === "Free" ? "You're on the free plan." : `You're on the free plan: ${tierText(app.pro).replace(/^Free · /, "")}.`);
  show($("d-pro-skill"), app.pro.pro && app.pro.item === "mapstory-pro");
  draw();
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
        if (j.paid && saveUnlock(localStorage, j.unlock)) { await refreshPro(); btn.disabled = false; msg.className = "okmsg"; text(msg, app.pro.pro ? "Pro is back on this device." : "Restored, but this unlock has ended."); return; }
        if (typeof j.error === "string") last = j.error.slice(0, 200);
        if (r.status === 429 || r.status === 503) break;
      } catch { last = "No connection. Please try again."; break; }
    }
    btn.disabled = false; msg.className = "err"; text(msg, last);
  });
}
