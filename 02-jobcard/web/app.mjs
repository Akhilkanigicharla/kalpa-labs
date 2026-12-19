// "My customers" PWA (b2.q15): phone-OTP sign-in, due services with wa.me reminders, customers, bills, record.
import config from "./config.js";
import { parseTranscript } from "./vendor/parse.mjs";
import { createApi, demoData, filterCustomers, istToday, normPhone, rupees, views } from "./logic.mjs";
import { okLang, pickLang, t } from "./i18n.mjs";

const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const store = (() => { try { localStorage.setItem("jc.t", "1"); localStorage.removeItem("jc.t"); return localStorage; } catch { const m = new Map(); return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v), removeItem: (k) => m.delete(k) }; } })();
const params = new URLSearchParams(location.search);
let lang = okLang(params.get("lang")) || okLang(store.getItem("jc.lang")) || pickLang(navigator.language);
const api = config.demo ? null : createApi({ url: config.supabaseUrl, anonKey: config.anonKey, store });
const TABS = ["due", "customers", "bills", "record"];
let data = null; let tab = TABS.includes(params.get("tab")) ? params.get("tab") : "due"; let query = "";
let unpaidOnly = store.getItem("jc.unpaid") === "1";
const L = (k, v) => t(lang, k, v);
let toastTimer; let armed = null; let qTimer;
function toast(msg) { const el = $("#toast"); el.textContent = msg; el.hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.hidden = true; }, 4200); }
const nice = (iso) => { const d = new Date(iso + "T00:00:00Z"), o = { day: "numeric", month: "short", timeZone: "UTC" };
  try { return d.toLocaleDateString(lang === "en" ? "en-IN" : `${lang}-IN`, o); } catch { return d.toLocaleDateString("en-IN", o); } };
// One sign-in code a minute from this phone (check 2): every code is a paid SMS. Supabase's own limits are the server side.
const OTP_GAP_MS = 60000;
const otpWait = () => Math.max(0, Math.ceil((Number(store.getItem("jc.otpAt") || 0) + OTP_GAP_MS - Date.now()) / 1000));
const $heard = (html) => { const el = $("#heard"); if (el) el.innerHTML = html; else if (html) toast(L("error")); }; // tab may have changed

function chrome() {
  document.documentElement.lang = lang;
  for (const el of document.querySelectorAll("[data-t]")) el.textContent = L(el.dataset.t);
  for (const b of document.querySelectorAll(".tabs button")) { if (b.dataset.tab === tab) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); }
  const banner = $("#banner");
  const msg = config.demo ? L("demo") : !navigator.onLine ? L("offline") : "";
  banner.hidden = !msg; banner.textContent = msg;
}

function signInView(step = "phone", phone = "", err = "") {
  $("#tabs").hidden = true; $("#signout").hidden = true;
  $("#main").innerHTML = `<section class="card gap-top"><h2>${esc(L("signIn"))}</h2>
    <form id="f" novalidate>
      ${step === "phone"
        ? `<label class="field"><span>${esc(L("phone"))}</span><input id="ph" type="tel" inputmode="numeric" autocomplete="tel-national" enterkeyhint="send" placeholder="90000 00000" value="${esc(phone)}" required></label>
           <button class="btn wide">${esc(L("sendCode"))}</button>`
        : `<label class="field"><span>${esc(L("code"))}</span><input id="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}" enterkeyhint="done" required></label>
           <button class="btn wide">${esc(L("verify"))}</button>
           <button type="button" class="ghost wide gap-top-s" id="resend">${esc(L("resend"))}</button>`}
      <p class="err" id="err" role="alert">${esc(err)}</p></form></section>`;
  const ph = $("#ph");  // check the number when they leave the field; clear the error as soon as it is right
  if (ph) {
    ph.addEventListener("blur", () => { if (ph.value.trim() && !normPhone(ph.value)) { ph.setAttribute("aria-invalid", "true"); $("#err").textContent = L("badPhone"); } });
    ph.addEventListener("input", () => { if (ph.getAttribute("aria-invalid") === "true" && normPhone(ph.value)) { ph.removeAttribute("aria-invalid"); $("#err").textContent = ""; } });
  }
  const send = async (p) => {
    const w = otpWait(); if (w) throw new Error(L("wait", { s: w }));
    await api.sendOtp(p); store.setItem("jc.otpAt", String(Date.now()));
  };
  // show the user's language, never Supabase's English text (e.g. "Token has expired or is invalid")
  const say = (x, verifying) => (x && x.auth ? (verifying && x.status < 500 ? L("badCode") : L("error")) : (x && x.name === "TimeoutError") || !x || !x.message ? L("error") : x.message);
  $("#f").addEventListener("submit", async (e) => {
    e.preventDefault(); const btn = $("#f button"); btn.disabled = true;
    try {
      if (step === "phone") { const p = normPhone($("#ph").value); if (!p) throw new Error(L("badPhone")); await send(p); return signInView("code", p); }
      await api.verifyOtp(phone, $("#code").value); await start();
    } catch (x) { btn.disabled = false; $("#err").textContent = say(x, step === "code"); }
  });
  const re = $("#resend");
  if (re) re.addEventListener("click", async () => { try { await send(phone); toast(L("sendCode")); } catch (x) { $("#err").textContent = say(x, false); } });
}

// First sign-in: no profile row yet, so ask for the two things a bill needs (audit 17 Dec 2026, UX 15).
function profileView(err = "") {
  $("#tabs").hidden = true; $("#signout").hidden = false; $("#signout").textContent = L("signOut");
  $("#main").innerHTML = `<section class="card gap-top"><h2>${esc(L("profile"))}</h2><form id="pf" novalidate>
    <label class="field"><span>${esc(L("yourName"))}</span><input id="pname" autocomplete="name" maxlength="80" required></label>
    <label class="field"><span>${esc(L("business"))}</span><input id="pbiz" autocomplete="organization" maxlength="80"></label>
    <button class="btn wide">${esc(L("save"))}</button><p class="err" id="err" role="alert">${esc(err)}</p></form></section>`;
  $("#pf").addEventListener("submit", async (e) => {
    e.preventDefault(); const btn = $("#pf button"); const name = $("#pname").value.trim();
    if (!name) { $("#pname").setAttribute("aria-invalid", "true"); $("#err").textContent = L("needName"); return; }
    btn.disabled = true;
    try { await api.createProfile({ name, business_name: $("#pbiz").value, language: lang }); await start(); }
    catch (x) { if (x.signedOut) return signInView(); btn.disabled = false; $("#err").textContent = L("saveFail"); }
  });
}

function dueView(v) {
  const amc = v.amc.length ? `<h2>${esc(L("amc"))}</h2><ul class="list">${v.amc.map((a) => `<li class="card row"><div><p class="name">${esc(a.customer.name)}</p><p class="meta">${esc(a.customer.area || "")}</p></div><span class="tag">${esc(nice(a.ends_on))}</span></li>`).join("")}</ul>` : "";
  return `<h2>${esc(L("due"))} · ${v.due.length}</h2>
    ${v.due.length ? `<ul class="list">${v.due.map((d) => `<li class="card">
      <div class="row"><div><p class="name">${esc(d.name)}</p><p class="meta">${esc(d.area)} · ${esc(d.phone)}</p></div>
      <span class="tag ${d.overdue ? "late" : ""}">${esc(d.overdue ? L("overdue") : L("dueOn"))} ${esc(nice(d.due))}</span></div>
      <div class="actions"><a class="btn wa" href="${esc(d.wa)}" target="_blank" rel="noopener">${esc(L("remind"))}</a><a class="btn quiet" href="tel:+91${esc(d.phone)}">${PHONE_ICO}${esc(L("call"))}</a></div></li>`).join("")}</ul>`
    : `<p class="card meta">${esc(L("none"))}</p>`}
    ${v.notOpted ? `<p class="meta gap-top-s">${esc(L("notOpted", { n: v.notOpted }))}</p>` : ""}${amc}`;
}

function customersView(v) {
  const list = filterCustomers(v.customers, query);
  return `<label class="field gap-top"><input id="q" type="search" enterkeyhint="search" placeholder="${esc(L("search"))}" value="${esc(query)}" aria-label="${esc(L("search"))}"></label>
    ${list.length ? "" : `<p class="card empty">${esc(query ? L("noMatch") : L("none"))}</p>`}<ul class="list">${list.map((c) => `<li class="card"><div class="row"><div><p class="name">${esc(c.name)}</p><p class="meta">${esc(c.area || "")}${c.phone ? " · " + esc(c.phone) : ""}</p></div>
      <div class="end"><p class="num">${esc(rupees(c.spentPaise))}</p><p class="meta">${c.lastVisit ? esc(nice(c.lastVisit)) : ""}</p></div></div>
      ${c.phone ? `<label class="tick"><input type="checkbox" data-opt="${esc(c.id)}" ${c.opted_in_whatsapp ? "checked" : ""}>${esc(L("optIn"))}</label>` : ""}</li>`).join("")}</ul>`;
}

function billsView(v) {
  return `<section class="card stat gap-top"><span>${esc(L("unpaid"))}</span><span class="num">${esc(rupees(v.unpaidPaise))}</span></section>
    <div class="row gap-top"><h2>${esc(L("bills"))} · ${v.billCount}</h2><label class="tick"><input type="checkbox" id="unpaidOnly" ${unpaidOnly ? "checked" : ""}>${esc(L("unpaidOnly"))}</label></div>
    ${v.billCount > v.bills.length ? `<p class="meta">${esc(L("latest", { n: v.bills.length }))}</p>` : ""}
    ${v.bills.length ? "" : `<p class="card empty">${esc(L("noBills"))}</p>`}<ul class="list">${v.bills.map((b) => `<li class="card"><div class="row"><div><p class="name">${esc(b.customer)}</p><p class="meta"><span class="code">${esc(b.number)}</span> · ${esc(nice(b.issued_on))}</p></div>
      <div class="end"><p class="num">${esc(rupees(b.payable_paise))}</p><span class="tag ${b.paid ? "ok" : "late"}">${esc(b.paid ? L("paid") : L("notPaid"))}</span></div></div>
      ${b.id ? `<button class="btn line wide gap-top-s" data-paid="${esc(b.id)}">${esc(b.paid ? L("markUnpaid") : L("markPaid"))}</button>` : ""}</li>`).join("")}</ul>`;
}

let rec = null;
// Call is the quiet second action beside the one filled WhatsApp button (pro pass 18 Dec 2026)
const PHONE_ICO = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6.5 3h3l1.5 4.5-2 1.5a12 12 0 0 0 6 6l1.5-2 4.5 1.5v3a2 2 0 0 1-2 2A17 17 0 0 1 4.5 5a2 2 0 0 1 2-2z"/></svg>';
const MIC_ICO = '<svg viewBox="0 0 24 24" width="48" height="48" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4"/></svg>';
const STOP_ICO = '<svg viewBox="0 0 24 24" width="40" height="40" aria-hidden="true"><rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/></svg>';
function recordView(v) {
  return `<button class="mic ${rec ? "on" : ""}" id="mic" aria-label="${esc(rec ? L("stop") : L("hold"))}">${rec ? STOP_ICO : MIC_ICO}</button>
    <p class="center strong">${esc(rec ? L("stop") : L("hold"))}</p>
    <p class="center meta">${esc(L("minutes", { used: Math.round(v.quota.usedSeconds / 60), limit: v.quota.limitSeconds / 60 }))}</p>
    <div id="heard"></div>`;
}

function showCard(text) {
  const c = parseTranscript(text); const sum = c.parts.reduce((s, p) => s + (p.rate || 0), 0);
  $heard(`<section class="card"><h2>${esc(L("heard"))}</h2><p class="meta">${esc(text)}</p>
    <ul class="list gap-top-s">${c.parts.map((p) => `<li class="row"><span>${esc(p.desc)}</span><span class="num">${p.rate == null ? "₹ ?" : esc(rupees(p.rate * 100))}</span></li>`).join("")}
    <li class="row"><strong>${esc(L("spent"))}</strong><span class="num">${esc(rupees(sum * 100))}</span></li></ul>
    <p class="meta gap-top-s">${esc(L("saveHint"))}</p></section>`);
}

let starting = false; // a second tap while the mic permission prompt is open must not open a second recorder
async function toggleRecord() {
  if (rec) { rec.stop(); return; }
  if (starting) return;
  if (!navigator.mediaDevices || !window.MediaRecorder) { $heard(`<p class="err">${esc(L("noMic"))}</p>`); return; }
  starting = true;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true }); const chunks = [];
    rec = new MediaRecorder(stream); rec.ondataavailable = (e) => chunks.push(e.data);
    const cap = setTimeout(() => rec && rec.stop(), 120000); // 2-minute cap (PLAN §3)
    rec.onstop = async () => {
      clearTimeout(cap); stream.getTracks().forEach((tr) => tr.stop()); const blob = new Blob(chunks, { type: rec.mimeType }); rec = null; render();
      const b64 = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",")[1]); r.onerror = no; r.readAsDataURL(blob); });
      try { const out = await api.transcribe(b64, blob.type, lang); showCard(out.text || ""); } catch { $heard(`<p class="err">${esc(navigator.onLine ? L("error") : L("offline"))}</p>`); }
    };
    rec.start(); render();
  } catch { rec = null; $heard(`<p class="err">${esc(L("noMic"))}</p>`); }
  finally { starting = false; }
}

function render() {
  chrome(); if (!data) return;
  const v = views(data, istToday(), lang, { unpaidOnly });
  $("#who").textContent = data.tech ? data.tech.business_name || data.tech.name : "";
  $("#tabs").hidden = false; $("#signout").hidden = !!config.demo; $("#signout").textContent = L("signOut");
  $("#main").innerHTML = tab === "customers" ? customersView(v) : tab === "bills" ? billsView(v) : tab === "record" ? recordView(v) : dueView(v);
  const q = $("#q"); if (q) q.addEventListener("input", () => { clearTimeout(qTimer); qTimer = setTimeout(() => { query = q.value; const pos = q.selectionStart; render(); const n = $("#q"); n.focus(); n.setSelectionRange(pos, pos); }, 250); });  // wait for a pause in typing
  for (const box of document.querySelectorAll("[data-opt]")) box.addEventListener("change", async () => {
    const c = data.customers.find((x) => x.id === box.dataset.opt); c.opted_in_whatsapp = box.checked;
    if (api) try { await api.setOptIn(c.id, box.checked); } catch { c.opted_in_whatsapp = !box.checked; box.checked = !box.checked; toast(L("saveFail")); }
  });
  const only = $("#unpaidOnly"); if (only) only.addEventListener("change", () => { unpaidOnly = only.checked; store.setItem("jc.unpaid", unpaidOnly ? "1" : "0"); render(); });
  for (const btn of document.querySelectorAll("[data-paid]")) btn.addEventListener("click", async () => {  // optimistic, rolled back on failure
    const b = data.invoices.find((x) => x.id === btn.dataset.paid); if (!b) return; b.paid = !b.paid; render();
    if (api) try { await api.setPaid(b.id, b.paid); } catch { b.paid = !b.paid; render(); toast(L("saveFail")); }
  });
  const mic = $("#mic"); if (mic) mic.addEventListener("click", config.demo ? () => showCard("Split AC gas refill 2500, capacitor 450, customer Sita 9000033333") : toggleRecord);
}

async function start() {
  chrome();
  if (config.demo) { data = demoData(istToday()); return render(); }
  if (!api.signedIn()) return signInView();
  try { data = await api.load(istToday()); if (!data.tech) { data = null; return profileView(); } if (data.tech && !okLang(params.get("lang")) && !okLang(store.getItem("jc.lang"))) lang = okLang(data.tech.language) || lang; render(); }
  catch (e) {
    if (e.signedOut) return signInView();
    $("#main").innerHTML = `<section class="card gap-top"><p class="err" role="alert">${esc(navigator.onLine ? L("error") : L("offline"))}</p><button class="btn wide" id="retry">${esc(L("retry"))}</button></section>`;
    $("#retry").addEventListener("click", start);
  }
}

$("#tabs").addEventListener("click", (e) => { const b = e.target.closest("button[data-tab]"); if (!b) return; tab = b.dataset.tab; history.replaceState(null, "", `?tab=${tab}`); render(); scrollTo(0, 0); });
$("#signout").addEventListener("click", (e) => {  // two taps: signing in again costs an SMS code
  const b = e.currentTarget;
  if (!armed) { armed = setTimeout(() => { armed = null; b.textContent = L("signOut"); }, 4000); b.textContent = L("confirmOut"); return; }
  clearTimeout(armed); armed = null; api && api.signOut(); data = null; signInView();
});
addEventListener("online", chrome); addEventListener("offline", chrome);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
start();
