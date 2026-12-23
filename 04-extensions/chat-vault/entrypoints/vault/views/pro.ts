import { BRAND } from "../../../lib/brand";

import { render, settings, updateSettings } from "../state";
import { day, h, put, toast, } from "../ui";
import { OFFERS, PAYMENTS_ON, PRO_LINES, payUrl, proState, restoreFromPayment } from "../../../lib/pro";

// ---------- passes (payments switched off until Akhil says go; while off, this page is not in the side bar and every feature is free)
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
      toast("Payment confirmed. Your pass is on. Thank you!"); render();
    } finally { restore.removeAttribute("disabled"); }
  });
  const offers = (region: "in" | "intl") => OFFERS.filter((o) => o.region === region).map((o) => h("div", { class: "card offer stack" },
    h("div", {}, h("strong", {}, o.label)), h("div", { class: "price" }, o.price, h("span", { class: "small muted" }, ` ${o.per}`)), h("p", { class: "small muted" }, o.note),
    PAYMENTS_ON ? h("a", { class: "btn primary", href: payUrl(o.item), target: "_blank", rel: "noopener" }, `Buy the ${o.label}`) : h("button", { class: "btn", type: "button", disabled: true }, "Opens soon")));
  put(
    h("h1", {}, st.pro ? "You have Pro" : `${BRAND.name} Pro`),
    st.pro ? h("p", { class: "notice" }, `Your pass runs until ${day(st.endsAt!)}. It ends by itself; nothing renews. Thank you for your support.`) : st.reason === "ended" ? h("p", { class: "notice" }, `Your pass ended on ${day(st.endsAt!)}. Everything you saved is still here.`) : null,
    h("ul", { class: "ticks" }, ...PRO_LINES.map((l) => h("li", {}, l))),
    h("p", { class: "small muted" }, "Saving, search, stars and single-chat exports are never limited. When a pass ends, nothing is deleted."),
    !PAYMENTS_ON ? h("p", { class: "notice" }, "Everything is free while we're in early access.") : null,
    h("p", { class: "small" }, "A pass is one payment for a set number of days. It never renews and never charges you again."),
    h("h2", { style: "margin-top:16px" }, "Pay with Razorpay (rupees)"), h("div", { class: "offers" }, ...offers("in")),
    h("h2", { style: "margin-top:16px" }, "Pay with PayPal (US dollars)"), h("div", { class: "offers" }, ...offers("intl")),
    h("section", { class: "card stack", style: "margin-top:16px" }, h("h3", {}, "Already paid?"), h("p", { class: "small" }, "Paste the payment ID from your Razorpay email (starts pay_) or the PayPal success page (starts pp_). It also moves your pass to a new computer."), h("div", { class: "row" }, pid, restore), msg),
    h("p", { class: "small muted" }, "Kalpa Labs is the seller, not Google. Prices include all charges. Passes never renew, so there is nothing to cancel; refunds follow our refund policy. Questions: hustlerlobo29@gmail.com"),
  );
}

