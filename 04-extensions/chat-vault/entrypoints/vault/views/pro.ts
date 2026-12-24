import { BRAND } from "../../../lib/brand";

import { render, settings, updateSettings } from "../state";
import { day, h, put, toast, } from "../ui";
import { OFFERS, PAYMENTS_ON, PRO_LINES, payUrl, proState, restoreFromPayment } from "../../../lib/pro";

// ---------- Pro (payments switched off until Akhil says go)
export function viewPro() {
  const st = proState(settings.pro);
  const pid = h("input", { type: "text", placeholder: "pay_… or pp_…", "aria-label": "Payment ID", autocomplete: "off", spellcheck: "false" }) as HTMLInputElement;
  const msg = h("p", { class: "small", "aria-live": "polite" });
  const restore = h("button", { class: "btn", type: "button" }, "Unlock with my payment ID");
  restore.addEventListener("click", async () => {
    restore.setAttribute("disabled", "");   // one request at a time (UX pattern 8)
    try {
      if (PAYMENTS_ON && !(await browser.permissions.request({ origins: ["https://kalpalabs.dpdns.org/*"] }))) { msg.textContent = "To check a payment, allow the extension to contact kalpalabs.dpdns.org. It sends only the payment ID."; return; }
      const r = await restoreFromPayment(pid.value);
      if (!r.ok) { msg.textContent = r.message; return; }
      await updateSettings({ pro: r.record });
      toast("Payment complete. Pro is on. Thank you!"); render();
    } finally { restore.removeAttribute("disabled"); }
  });
  const offers = (region: "in" | "intl") => OFFERS.filter((o) => o.region === region).map((o) => h("div", { class: "card offer stack" },
    h("div", {}, h("strong", {}, o.label)), h("div", { class: "price" }, o.price, h("span", { class: "small muted" }, ` ${o.per}`)), h("p", { class: "small muted" }, o.note),
    PAYMENTS_ON ? h("a", { class: "btn primary", href: payUrl(o.item), target: "_blank", rel: "noopener" }, `Get Pro ${o.label.toLowerCase()}`) : h("button", { class: "btn", type: "button", disabled: true }, "Opens soon")));
  put(
    h("h1", {}, st.pro ? "You have Pro" : `${BRAND.name} Pro`),
    st.pro ? h("p", { class: "notice" }, `${st.endsAt === null ? "Pro is on for good" : `Pro is on until ${day(st.endsAt)}`}. Thank you for supporting a small Indian team.`) : st.reason === "ended" ? h("p", { class: "notice" }, `Your Pro ended on ${day(st.endsAt!)}. Everything you saved is still here.`) : null,
    h("ul", { class: "ticks" }, ...PRO_LINES.map((l) => h("li", {}, l))),
    h("p", { class: "small muted" }, "Free keeps working for good: saving, search, stars and single-chat exports are never limited. If Pro ends, nothing is deleted."),
    !PAYMENTS_ON ? h("p", { class: "notice" }, "Pro isn't on sale yet. Everything above that's free works fully now.") : null,
    h("h2", { style: "margin-top:16px" }, "In India"), h("div", { class: "offers" }, ...offers("in")),
    h("h2", { style: "margin-top:16px" }, "Outside India"), h("div", { class: "offers" }, ...offers("intl")),
    h("section", { class: "card stack", style: "margin-top:16px" }, h("h3", {}, "Already paid?"), h("p", { class: "small" }, "Paste the payment ID from your Razorpay email (starts pay_) or the PayPal success page (starts pp_). It also moves Pro to a new computer."), h("div", { class: "row" }, pid, restore), msg),
    h("p", { class: "small muted" }, "Kalpa Labs is the seller, not Google. Prices include all charges. Cancel any time from your receipt email; refunds follow our refund policy. Questions: hustlerlobo29@gmail.com"),
  );
}

