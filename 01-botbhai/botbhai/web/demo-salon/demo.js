// BotBhai sample salon page: a customer chat beside the owner's side of the same booking — Kalpa Labs
// Everything runs in this page (web/demo-salon/turn.js + the rule engine). Nothing a visitor types is sent anywhere;
// the chat and its sample bookings are kept in this browser's own storage until "Start again" or the next day.
(function () {
  "use strict";
  const B = window.BotBhai, Turn = window.BotBhaiTurn, Sample = window.BotBhaiSample, REM = window.BB_REMINDERS || {};
  const $ = (id) => document.getElementById(id);
  const KEY = "bb_sample_salon_v1", MAX = 500;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (t) => esc(t).replace(/\*([^*\n]+)\*/g, "<b>$1</b>");
  const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const label = (iso) => { const d = new Date(iso + "T00:00:00Z"); return `${DAYS[d.getUTCDay()]}, ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`; };
  const clock = (t) => new Date(t).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  const still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const LIVE = { booked: 1, confirmed: 1 };
  const STATUS = { booked: "Booked", confirmed: "Confirmed", moved: "Moved", cancelled: "Cancelled" };
  const STARTERS = ["repu 5 ki haircut kavali", "Book a facial tomorrow 4pm", "kal shaam 4 baje haircut", "రేపు కటింగ్ బుక్ చేయండి", "Prices entha?"];

  const cfg = Sample.config(B.NICHES.salon); B.register(cfg);
  const bot = B.createBot("samplesalon");
  const todayIso = () => B.isoOf(B.istToday(new Date()));
  function fresh() {
    const t = B.isoOf(new Date(B.istToday(new Date()).getTime() + 864e5));
    return { v: 1, day: todayIso(), chat: [], engine: B.newState(), bookings: Sample.seed(t, label(t)), alerts: [], needs: [], seen: 0 };
  }
  function load() { try { const s = JSON.parse(localStorage.getItem(KEY) || "null"); if (s && s.v === 1 && s.day === todayIso() && Array.isArray(s.chat)) return s; } catch (e) { /* private mode or broken text: start clean */ } return fresh(); }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); $("saved").textContent = "Saved on this device"; } catch (e) { $("saved").textContent = "Not saved (this browser blocks storage)"; } }
  let S = load(), waiting = false, tab = "chat";

  // ---------------------------------------------------------------- customer chat
  const tidy = (text, options) => { // the map link of a made-up address is dropped; numbered lists that repeat the buttons are dropped
    let t = String(text).split("\n").filter((l) => !/^🗺️/.test(l)).join("\n");
    if (options && options.length) t = t.replace(/^\s*\*?\d+\.\*?\s.*$/gm, "").replace(/\n?[^\n]*(Reply with a number|Number tho reply|number se reply|నంబర్‌తో|नंबर से)[^\n]*/gi, "").replace(/\n{3,}/g, "\n\n");
    return t.trim();
  };
  function push(m) { m.t = Date.now(); S.chat.push(m); if (S.chat.length > 200) S.chat = S.chat.slice(-200); }
  function renderChat() {
    const box = $("msgs");
    box.innerHTML = S.chat.length ? S.chat.map((m) => `<div class="m ${m.who}">${m.who === "rem" ? "<b>Reminder the customer gets</b>\n" : ""}${fmt(m.text)}${m.who === "note" ? "" : `<small>${esc(clock(m.t))}</small>`}</div>`).join("")
      : '<div class="m note">Say hello as a customer would. Try one of the lines below, in any language.</div>';
    if (waiting) box.insertAdjacentHTML("beforeend", '<div class="typing" id="typing">Sample Salon is typing…</div>');
    box.scrollTop = box.scrollHeight;
    const last = S.chat[S.chat.length - 1], q = $("quick");
    const opts = !waiting && last && last.who !== "me" && last.options && last.options.length ? last.options : !S.chat.length ? STARTERS : [];
    q.innerHTML = opts.map((o, i) => `<button type="button" data-i="${i}">${esc(o)}</button>`).join("");
    q._words = last && last.words; // a tap sends the button's own words, as a WhatsApp tap does; a number could be read as an hour ("8" = 8 o'clock?)
  }
  function events(evs) {
    const mark = (b, st) => { const x = S.bookings.find((k) => k.mine && LIVE[k.status] && k.date_iso === b.date_iso && k.slot === b.slot); if (x) x.status = st; };
    for (const e of evs) {
      if (e.type === "booking") { if (e.replaces) mark(e.replaces, "moved"); S.bookings.unshift({ id: "b" + Date.now(), mine: true, name: e.booking.name || "You", service: e.booking.service, date_iso: e.booking.date_iso, date: label(e.booking.date_iso), slot: e.booking.slot, status: "booked" }); }
      else if (e.type === "cancel_booking") mark(e.booking, "cancelled");
      else if (e.type === "confirmed") mark(e.booking, "confirmed");
      else if (e.type === "notify_owner") S.alerts.unshift({ t: Date.now(), text: e.text });
      else if (e.type === "handoff") { S.alerts.unshift({ t: Date.now(), text: e.text.split(". ")[0] + "." }); S.needs.unshift({ t: Date.now(), lines: S.chat.filter((m) => m.who === "me" || m.who === "bot").slice(-6).map((m) => ({ who: m.who, text: m.text.slice(0, 160) })) }); }
    }
  }
  // The bot says nothing while a person has the chat, after STOP, or once a visitor says they are under 18. A real
  // customer would then hear from the salon; here nobody will, so the page says why it is quiet and how to go on.
  function quiet(st, text) {
    if (st.minor) return push({ who: "note", text: "The bot has stopped, because it was told the visitor is under 18. Use Start again below for a new chat." });
    if (st.optedOut) return push({ who: "note", text: "You are unsubscribed, so the bot stays quiet. Send START to come back.", options: ["START"] });
    S.alerts.unshift({ t: Date.now(), text: "The customer wrote again while waiting for a person: " + text.slice(0, 120) });
    push({ who: "note", text: "A person at the salon would reply here now, so the bot stays quiet. This is a sample and nobody will. Send menu to bring the bot back.", options: ["menu"] });
  }
  function send(text, shown) {
    text = String(text == null ? "" : text).trim().slice(0, MAX);
    if (!text || waiting) return;
    push({ who: "me", text: shown || text }); waiting = true; render();
    setTimeout(() => {
      try {
        const busy = S.bookings.filter((b) => LIVE[b.status]).map((b) => ({ date_iso: b.date_iso, slot: b.slot }));
        const out = Turn.turn(bot, S.engine, text, { now: new Date(), busy, channel: "web" });
        S.engine = out.state; events(out.events || []);
        for (const r of out.replies) push({ who: "bot", text: tidy(r.text, r.options), options: r.options || null });
        if (!out.replies.length) quiet(out.state, text);
      } catch (e) { push({ who: "note", text: "Something went wrong on this page. Your chat is kept. Please send that again." }); }
      waiting = false; save(); render(); $("text").focus();
    }, still ? 0 : 450);
  }

  // ---------------------------------------------------------------- owner's side
  function reminder(kind) {
    const b = S.bookings.find((k) => k.mine && LIVE[k.status]); if (!b || waiting) return;
    const text = String(REM[kind] || "").replace("{{1}}", b.name).replace("{{2}}", kind === "day_before" ? b.service : cfg.business).replace("{{3}}", kind === "day_before" ? cfg.business : b.slot).replace("{{4}}", kind === "day_before" ? b.date : cfg.address).replace("{{5}}", b.slot);
    push({ who: "rem", text, options: ["Confirm", "Reschedule", "Cancel"], words: ["confirm", "reschedule", "cancel"] });
    save(); show("chat"); render();
  }
  function renderOwner() {
    $("alerts").innerHTML = S.alerts.length ? S.alerts.map((a) => `<li>${fmt(a.text)} <span class="muted">· ${esc(clock(a.t))}</span></li>`).join("")
      : '<li class="empty">Nothing yet. Book a slot in the chat and the owner&#39;s alert shows here.</li>';
    $("bookings").innerHTML = S.bookings.map((b) => `<li class="bk"><div class="row"><b>${esc(b.name)} · ${esc(b.service)}</b><span class="st ${b.status}">${STATUS[b.status]}</span></div><span class="sm">${esc(b.date)} at ${esc(b.slot)}${b.sample ? " · made-up customer, so you can see a full hour" : ""}</span></li>`).join("");
    const live = S.bookings.find((k) => k.mine && LIVE[k.status]);
    $("rem-none").hidden = !!live; $("rem-btns").hidden = !live;
    $("needs").innerHTML = S.needs.length ? S.needs.map((n) => `<li><b>Handed to a person at ${esc(clock(n.t))}</b>${n.lines.map((l) => `<div class="muted">${l.who === "me" ? "Customer" : "Bot"}: ${esc(l.text)}</div>`).join("")}</li>`).join("")
      : '<li class="empty">No chat needs a person. Type &quot;owner tho matladali&quot; or sound upset in the chat to see one arrive.</li>';
    const unseen = S.alerts.length - S.seen; const badge = $("badge"); badge.hidden = unseen <= 0 || tab === "owner"; badge.textContent = unseen > 0 ? String(unseen) : "";
  }
  function show(which) {
    tab = which; if (which === "owner") S.seen = S.alerts.length;
    $("tab-chat").setAttribute("aria-selected", String(which === "chat")); $("tab-owner").setAttribute("aria-selected", String(which === "owner"));
    $("pane-chat").hidden = which !== "chat"; $("pane-owner").hidden = which !== "owner";
    renderOwner();
  }
  function render() { renderChat(); renderOwner(); }

  // ---------------------------------------------------------------- wiring
  $("quick").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; const i = +b.dataset.i, q = $("quick"), lab = b.textContent; send(q._words ? q._words[i] : lab, lab); });
  $("send").addEventListener("submit", (e) => { e.preventDefault(); const t = $("text"); send(t.value); t.value = ""; count(); });
  function count() { const n = $("text").value.length; $("count").textContent = n > MAX - 100 ? `${n} / ${MAX}` : ""; }
  $("text").addEventListener("input", count);
  $("tab-chat").addEventListener("click", () => show("chat")); $("tab-owner").addEventListener("click", () => show("owner"));
  $("rem-day").addEventListener("click", () => reminder("day_before")); $("rem-2h").addEventListener("click", () => reminder("two_hours"));
  $("reset").addEventListener("click", () => { $("reset-ask").hidden = false; $("reset-yes").focus(); });
  $("reset-no").addEventListener("click", () => { $("reset-ask").hidden = true; $("reset").focus(); });
  $("reset-yes").addEventListener("click", () => { S = fresh(); $("reset-ask").hidden = true; save(); show("chat"); render(); $("text").focus(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("reset-ask").hidden) $("reset-no").click(); });
  show("chat"); render();
})();
