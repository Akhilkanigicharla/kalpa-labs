// Ledger Peaks audit pack: opens with the buyer's own unlock (POST /ledger-peaks/api/pack), restore by payment ID
// (POST /apps/api/restore). Usage files are never sent; only the unlock or the payment ID is.
import { $, h, read, write, download, within } from "./dom.js";
import { st, KEYS, SUPPORT, opts } from "./state.js";
import { day, evidence, fill, packValues, packMarkdown } from "./view.js";
import { drawPii } from "./panels.js";

const PID = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/;
function getUnlock() { const u = read(KEYS.unlock, null); return u && typeof u.pid === "string" && u.item === "ledgerpeaks" ? u : null; }
export async function checkPack() {
  const u = getUnlock();
  if (!u) { st.packState = "locked"; drawPackShell(); return; }
  st.packState = "checking"; drawPackShell();
  try {
    const r = await fetch("/ledger-peaks/api/pack", { method: "POST", signal: within(20000), headers: { "content-type": "application/json" }, body: JSON.stringify({ unlock: u }) });
    const j = await r.json().catch(() => ({}));
    if (r.ok && j.ok && j.pack) { st.pack = j.pack; st.packState = "open"; }
    else { st.packState = j.refunded ? "refunded" : r.status === 503 ? "paused" : r.status === 429 ? "busy" : "failed"; st.packError = typeof j.error === "string" ? j.error.slice(0, 240) : ""; }
  } catch (e) { st.packState = e?.name === "TimeoutError" ? "slow" : "offline"; }
  drawPackShell();
}
function drawPackShell() {
  const buy = $("#pack-buy"), open = $("#pack-open");
  buy.hidden = st.packState === "open";
  open.hidden = st.packState === "locked";
  if (st.packState === "locked") return;
  if (st.packState === "checking") { open.replaceChildren(h("div", { class: "skeleton", "aria-hidden": "true" }, h("div"), h("div", { class: "wide" })), h("p", { class: "muted", role: "status", text: "Checking your payment…" })); return; }
  if (st.packState === "open") { drawPack(); return; }
  const msg = { refunded: "This payment was refunded, so the pack is closed.", paused: "The audit pack is paused for a moment. Your payment is safe.",
    busy: "Too many checks in a minute. Please wait and try again.", offline: "You seem to be offline. Your payment is safe: try again when you are back online.",
    slow: "That took too long. Your payment is safe: please try again.", failed: "We could not confirm this payment." }[st.packState];
  open.replaceChildren(h("div", { class: "alert", role: "alert" }, h("p", { text: msg }), st.packError ? h("p", { class: "small", text: st.packError }) : null,
    h("div", { class: "row" }, h("button", { type: "button", class: "btn", text: "Try again", on: { click: checkPack } }),
      h("a", { class: "btn ghost", href: `mailto:${SUPPORT}?subject=${encodeURIComponent("Ledger Peaks audit pack")}`, text: "Write to support" }))));
  buy.hidden = st.packState !== "refunded";
}
function packCtx() {
  const r = st.result;
  if (!r || !r.summary) return null;
  drawPii();
  return { summary: r.summary, providers: r.providers, period: `${day(r.summary.first)} to ${day(r.summary.last)}`, records: r.quality.records,
    files: [...st.files.entries()].filter(([id, f]) => !st.hidden.has(id) && f.status === "done").length, piiTotal: st.pii ? st.pii.total : 0, piiTypes: st.pii ? st.pii.types : "" };
}
export function drawPack() {
  const p = st.pack, open = $("#pack-open"), x = packCtx(), vals = packValues(x, st.form, opts());
  const input = (k, label, extra = {}) => h("label", { class: "field" }, h("span", { text: label }),
    h("input", { ...extra, value: st.form[k] || "", maxlength: "80", on: { input: (e) => { st.form[k] = e.target.value; write(KEYS.form, st.form); clearTimeout(drawPack._t); drawPack._t = setTimeout(redrawPackBody, 250); } } }));
  if (!open.querySelector(".pack-form")) {
    const u = getUnlock();
    open.replaceChildren(...[
      h("div", { class: "pack-ok", role: "status" }, h("b", { text: "Your audit pack is open." }), h("span", { class: "small muted", text: ` Payment ${u ? u.pid : ""} · pack version ${p.version}` })),
      h("div", { class: "pack-form row wrap" }, input("company", "Company name", { autocomplete: "organization" }), input("owner", "Owner (name or role)", { autocomplete: "off" }),
        input("budget", `Monthly AI budget (${st.settings.currency === "INR" && opts().fx ? "₹" : "$"})`, { type: "number", min: "0", inputmode: "decimal" })),
      h("div", { class: "row" },
        h("button", { type: "button", class: "btn primary", text: "Download pack (Markdown)", on: { click: () => download(`ledger-peaks-audit-pack-${new Date().toLocaleDateString("en-CA")}.md`, packMarkdown(p, packValues(packCtx(), st.form, opts()), packCtx()), "text/markdown;charset=utf-8") } }),
        h("button", { type: "button", class: "btn", text: "Save pack as PDF", on: { click: () => window.print() } }),
        h("a", { class: "btn ghost", href: `mailto:${SUPPORT}?subject=${encodeURIComponent(`Ledger Peaks review call (${u ? u.pid : "audit pack"})`)}`, text: "Book the review call by e-mail" })),
      x ? null : h("p", { class: "alert", id: "pack-need", text: "Add your usage files in the X-ray above: the pack fills in with your numbers." }),
      h("article", { class: "pack-doc", id: "pack-doc" })].filter(Boolean));
  }
  const need = $("#pack-need"); if (need) need.hidden = !!x;
  redrawPackBody(vals, x);
}
function redrawPackBody(vals, x) {
  const p = st.pack; x = x || packCtx(); vals = vals || packValues(x, st.form, opts());
  const doc = $("#pack-doc"); if (!doc || !p) return;
  doc.replaceChildren(...[
    h("p", { class: "notice", text: p.notice }),
    h("h3", { text: "1. Controls and evidence" }),
    h("div", { class: "tscroll", tabindex: "0", role: "region", "aria-label": "Controls table" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Framework", "Ref", "Control", "Evidence from your X-ray"].map((t) => h("th", { scope: "col", text: t })))),
      h("tbody", {}, p.controls.map((c) => h("tr", { class: c.evidence === "you" ? "you" : "" }, h("td", { text: c.framework }), h("td", { text: c.ref }), h("td", { text: c.title }), h("td", { text: evidence(c.evidence, x) })))))),
    h("h3", { text: "2. Guardrails policy set" }),
    p.policies.map((pol) => h("section", { class: "policy" }, h("h4", { text: fill(pol.title, vals) }), (pol.paras || []).map((t) => h("p", { text: fill(t, vals) })),
      pol.list && pol.list.length ? h("ul", {}, pol.list.map((t) => h("li", { text: fill(t, vals) }))) : null)),
    h("h3", { text: "3. EU AI Act dates" }),
    h("div", { class: "tscroll", tabindex: "0", role: "region", "aria-label": "EU AI Act dates" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", { scope: "col", text: "Date" }), h("th", { scope: "col", text: "What applies" }))),
      h("tbody", {}, p.ai_act.map((a) => h("tr", {}, h("td", { class: "nowrap", text: a.date }), h("td", { text: a.what })))))),
    h("h3", { text: "4. 30-day monitoring setup (free, self-hosted)" }),
    h("ol", {}, p.monitoring.map((t) => h("li", { text: fill(t, vals) }))),
    h("h4", { text: "Sources" }), h("ul", { class: "small" }, p.sources.map((t) => h("li", { text: t }))),
    h("p", { class: "notice", text: p.notice })].flat());
}
export function wireRestore() {
  const form = $("#restore"), pid = $("#pid"), err = $("#pid-err");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const v = pid.value.trim();
    if (!PID.test(v)) { err.textContent = "A payment ID starts with pay_ (Razorpay e-mail), pp_ (PayPal) or dd_ (Dodo)."; pid.setAttribute("aria-invalid", "true"); pid.focus(); return; }
    pid.setAttribute("aria-invalid", "false"); err.textContent = "Checking…";
    const btn = form.querySelector("button"); btn.disabled = true; btn.setAttribute("aria-busy", "true");
    try {
      const r = await fetch("/apps/api/restore", { method: "POST", signal: within(20000), headers: { "content-type": "application/json" }, body: JSON.stringify({ payment_id: v, unlocks: "ledgerpeaks" }) });
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.unlock) { write(KEYS.unlock, j.unlock); err.textContent = ""; await checkPack(); }
      else err.textContent = (typeof j.error === "string" && j.error.slice(0, 240)) || (typeof j.message === "string" && j.message.slice(0, 240)) || "We could not restore that payment. Please try again.";
    } catch (e) { err.textContent = e?.name === "TimeoutError" ? "That took too long. Your payment is safe: please try again." : "You seem to be offline. Try again when you are back online."; }
    finally { btn.disabled = false; btn.removeAttribute("aria-busy"); }
  });
  pid.addEventListener("input", () => { if (pid.getAttribute("aria-invalid") === "true" && PID.test(pid.value.trim())) { pid.setAttribute("aria-invalid", "false"); err.textContent = ""; } });
  window.addEventListener("storage", (e) => { if (e.key === KEYS.unlock) checkPack(); });
}
