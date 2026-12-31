// Ledger Peaks panels under the tables: savings what-ifs, personal-data scan and data quality.
import { $, h } from "./dom.js";
import { st, $m } from "./state.js";
import { pct, num, splitKey } from "./view.js";
import { setSetting } from "./dash.js";

export function fillModelList() {
  let dl = $("#lp-models");
  if (!dl) { dl = h("datalist", { id: "lp-models" }); document.body.append(dl); }
  if (!st.table) return;
  const keys = Object.keys(st.table.m).filter((k) => !k.includes("|")).sort();
  dl.replaceChildren(...keys.map((k) => h("option", { value: k })));
}
export function drawWhatif(r) {
  const w = r.whatif, S = st.settings, box = $("#whatif");
  if (!w.topModel) { box.replaceChildren(h("p", { class: "muted", text: "What-ifs need at least one model with a list price. Your models are all unpriced or billed only." })); return; }
  let sec = box.querySelector(".wi-switch");
  if (!sec) {
    const from = h("select", { id: "wi-from", on: { change: (e) => setSetting({ switchFrom: e.target.value }, { now: true }) } });
    const to = h("input", { id: "wi-to", list: "lp-models", maxlength: "120", autocomplete: "off", spellcheck: "false", placeholder: "e.g. gpt-5-mini",
      on: { change: (e) => { const v = e.target.value.trim(); const ok = !v || (st.table && st.table.m[v]);
        $("#wi-to-err").textContent = ok ? "" : "That model is not in the price list. Pick one from the suggestions.";
        e.target.setAttribute("aria-invalid", ok ? "false" : "true"); if (ok) setSetting({ switchTo: v }, { now: true }); } } });
    const bs = h("input", { type: "range", id: "wi-batch", min: "0", max: "100", step: "5", on: { input: (e) => setSetting({ batchShare: Number(e.target.value) / 100 }) } });
    const hr = h("input", { type: "range", id: "wi-hit", min: "0", max: "95", step: "5", on: { input: (e) => setSetting({ hitRate: Number(e.target.value) / 100 }) } });
    box.replaceChildren(
      h("div", { class: "wi wi-switch" }, h("h4", { text: "Same tokens on another model" }),
        h("div", { class: "row wrap" }, h("label", { class: "field" }, h("span", { text: "Your model" }), from),
          h("label", { class: "field" }, h("span", { text: "Also compare" }), to, h("small", { class: "err", id: "wi-to-err", "aria-live": "polite" }))),
        h("div", { id: "wi-sw" }),
        h("p", { class: "small muted", text: "List prices only; quality is not checked here. Research on model routing (FrugalGPT, RouteLLM; preprints) finds cheaper models keep quality on some requests, not all: test on your own prompts before you switch." })),
      h("div", { class: "wi" }, h("h4", { text: "Batch the work that can wait 24 hours" }),
        h("label", { class: "field" }, h("span", { id: "wi-batch-l" }), bs), h("p", { id: "wi-b" })),
      h("div", { class: "wi" }, h("h4", { text: "Prompt caching on long prompts" }),
        h("label", { class: "field" }, h("span", { id: "wi-hit-l" }), hr), h("p", { id: "wi-c" }),
        h("p", { class: "small muted", text: "Only rows whose average prompt reaches the provider's minimum cacheable length (1,024 tokens; 4,096 for Google), on models with a published cache price. Shown before cache-write charges. Source: “Don't Break the Cache” (arXiv 2601.06007, preprint)." })));
  }
  const from = $("#wi-from"), want = w.fromChoices || [];
  if (from.options.length !== want.length || [...from.options].some((o, i) => o.value !== want[i])) from.replaceChildren(...want.map((k) => h("option", { value: k, text: splitKey(k).model })));
  from.value = w.topModel;
  const to = $("#wi-to"); if (document.activeElement !== to) to.value = S.switchTo || "";
  const rows = w.switch.slice(0, 8);
  $("#wi-sw").replaceChildren(rows.length ? h("ul", { class: "sw" }, rows.map((x) => {
    const save = x.diff, p = x.now ? save / x.now : 0;
    return h("li", { class: save > 0 ? "cheaper" : "dearer" }, h("span", { class: "nm", text: x.to }), h("b", { text: $m(x.then) }),
      h("small", { text: save > 0 ? `${$m(save)} less (−${pct(p)}) on ${num(x.rows)} rows` : `${$m(-save)} more` }));
  })) : h("p", { class: "muted", text: "None of the comparison models is in today's price list." }));
  $("#wi-batch").value = String(Math.round(S.batchShare * 100));
  $("#wi-batch-l").textContent = `Share of traffic that can wait: ${Math.round(S.batchShare * 100)}%`;
  const b = w.batch;
  $("#wi-b").textContent = b.rows ? `Batch prices on ${pct(b.share)} of ${$m(b.eligibleCost)} eligible spend: ${$m(b.saving)} less. (All eligible traffic: ${$m(b.fullSaving)} less.)`
    : "None of your models has a published batch price in today's list, or all your traffic is already batched.";
  $("#wi-hit").value = String(Math.round(S.hitRate * 100));
  $("#wi-hit-l").textContent = `Cache hit rate you expect: ${Math.round(S.hitRate * 100)}%`;
  const c = w.cache;
  $("#wi-c").textContent = c.models.length ? `At a ${pct(c.hitRate)} hit rate: ${$m(c.saving)} less, mostly on ${c.models.slice(0, 2).map((m) => splitKey(m.key).model).join(" and ")}.`
    : "No rows reach the minimum cacheable prompt length on a model with a cache price, so caching would not lower this bill.";
}

export function drawPii() {
  const box = $("#pii"), all = {}; let cells = 0, files = 0;
  for (const [id, f] of st.files) {
    if (st.hidden.has(id) || f.status !== "done" || !f.info.pii) continue;
    files++; cells += f.info.pii.cells;
    for (const [k, v] of Object.entries(f.info.pii.hits)) {
      const a = (all[k] ||= { count: 0, cols: new Set() });
      a.count += v.count; Object.keys(v.columns || {}).forEach((c) => a.cols.add(`${f.name}: ${c}`));
    }
  }
  const ents = Object.entries(all).sort((a, b) => b[1].count - a[1].count);
  st.pii = { total: ents.reduce((s, [, v]) => s + v.count, 0), types: ents.map(([k]) => label(k)).join(", ") };
  if (!ents.length) { box.replaceChildren(h("p", { class: "ok-line", text: `No personal-data patterns in ${num(cells)} cells across ${files} file${files === 1 ? "" : "s"}.` }),
    h("p", { class: "small muted", text: "Checked: e-mail, phone, card (Luhn), Aadhaar (Verhoeff), PAN, GSTIN, UPI, IFSC, IBAN, US SSN." })); return; }
  box.replaceChildren(h("p", { class: "bad-line", text: `${num(st.pii.total)} possible personal-data values found. Prompts or logs with these need a retention and masking rule.` }),
    h("ul", { class: "pii" }, ents.map(([k, v]) => h("li", {}, h("b", { text: `${label(k)}: ${num(v.count)}` }), h("small", { class: "muted", text: [...v.cols].slice(0, 3).join(" · ") })))),
    h("p", { class: "small muted", text: "Only counts and column names are kept. The values never leave this page's memory and are never shown." }));
}
const label = (k) => ({ EMAIL: "E-mail", IN_MOBILE: "Indian mobile", PHONE_INTL: "Phone", CARD: "Card number", AADHAAR: "Aadhaar", PAN: "PAN", GSTIN: "GSTIN",
  UPI_ID: "UPI ID", IFSC: "IFSC", IBAN: "IBAN", US_SSN: "US SSN" }[k] || k);

export function drawQuality(r) {
  const q = r.quality, box = $("#dq");
  const items = [h("li", { text: `${num(q.records)} usage rows: ${num(q.billed)} from your bill's own amounts, ${num(q.list)} at list prices, ${num(q.unpriced.length ? q.records - q.billed - q.list : 0)} unpriced.` })];
  if (q.recon && q.recon.list > 0) {
    const d = (q.recon.billed - q.recon.list) / q.recon.list;
    items.push(h("li", { text: `Your bill vs list prices on ${num(q.recon.rows)} rows: billed ${$m(q.recon.billed)}, list ${$m(q.recon.list)} (${d >= 0 ? "+" : "−"}${pct(Math.abs(d), 1)}). Gaps come from discounts or credits, long-prompt price tiers, reasoning tokens or price changes; the bill is what the X-ray uses.` }));
  }
  if (q.otherCur) items.push(h("li", { text: `${num(q.otherCur)} billed rows were not in US dollars, so list prices were used for them.` }));
  for (const [id, f] of st.files) {
    if (st.hidden.has(id) || f.status !== "done") continue;
    const i = f.info;
    const li = h("li", {}, h("b", { text: f.name }), ` · ${i.label}: ${num(i.rows)} row${i.rows === 1 ? "" : "s"} read`, i.merged ? `, ${num(i.merged)} merged` : "", i.dropped ? `, ${num(i.dropped)} over the row cap` : "");
    if (i.skipped) li.append(h("details", {}, h("summary", { text: `${num(i.skipped)} row${i.skipped === 1 ? "" : "s"} skipped, with reasons` }),
      h("ul", {}, i.skippedSample.map(([row, why]) => h("li", { class: "small", text: `Row ${row}: ${why}` })))));
    items.push(li);
  }
  if (q.unpriced.length) items.push(h("li", {}, h("b", { text: "Unpriced models (not guessed): " }), q.unpriced.map((k) => splitKey(k).model).join(", ")));
  box.replaceChildren(h("ul", { class: "dq" }, items));
}
