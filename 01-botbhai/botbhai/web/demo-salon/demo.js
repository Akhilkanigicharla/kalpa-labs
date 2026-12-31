// BotBhai sample salon page: a customer chat beside the owner's side of the same booking — Kalpa Labs
// Everything runs in this page (web/demo-salon/turn.js + the rule engine). Nothing a visitor types is sent anywhere;
// the chat and its sample bookings are kept in this browser's own storage until "Start again" or the next day.
(function () {
  "use strict";
  const B = window.BotBhai, Turn = window.BotBhaiTurn, Sample = window.BotBhaiSample, REM = window.BB_REMINDERS || {};
  const $ = (id) => document.getElementById(id);
  const KEY = "bb_sample_salon_v1", MAX = 500;
  const ENT = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ENT[c]);
  const fmt = (t) => esc(t).replace(/\*([^*\n]+)\*/g, "<b>$1</b>");
  const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const label = (iso) => {
    const d = new Date(iso + "T00:00:00Z");
    return `${DAYS[d.getUTCDay()]}, ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;
  };
  const clock = (t) => new Date(t).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  const still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const LIVE = { booked: 1, confirmed: 1 };
  const STATUS = { booked: "Booked", confirmed: "Confirmed", moved: "Moved", cancelled: "Cancelled" };
  const STARTERS = [
    "repu 5 ki haircut kavali", "Book a facial tomorrow 4pm", "kal shaam 4 baje haircut", "రేపు కటింగ్ బుక్ చేయండి", "Prices entha?",
  ];
  const HINT = '<div class="m note">Say hello as a customer would. Try one of the lines below, in any language.</div>';
  const NO_ALERTS = '<li class="empty">Nothing yet. Book a slot in the chat and the owner&#39;s alert shows here.</li>';
  const NO_NEEDS = '<li class="empty">No chat needs a person. Type &quot;owner tho matladali&quot; or sound upset in the chat to see one arrive.</li>';
  const QUIET = {
    minor: "The bot has stopped, because it was told the visitor is under 18. Use Start again below for a new chat.",
    stop: "You are unsubscribed, so the bot stays quiet. Send START to come back.",
    person: "A person at the salon would reply here now, so the bot stays quiet. This is a sample and nobody will. Send menu to bring the bot back.",
  };

  const cfg = Sample.config(B.NICHES.salon);
  B.register(cfg);
  const bot = B.createBot("samplesalon");
  const todayIso = () => B.isoOf(B.istToday(new Date()));
  function fresh() {
    const t = B.isoOf(new Date(B.istToday(new Date()).getTime() + 864e5));
    return { v: 1, day: todayIso(), chat: [], engine: B.newState(), bookings: Sample.seed(t, label(t)), alerts: [], needs: [], seen: 0 };
  }
  function load() {
    try {
      const s = JSON.parse(localStorage.getItem(KEY) || "null");
      if (s && s.v === 1 && s.day === todayIso() && Array.isArray(s.chat)) return s;
    } catch (e) { /* private mode or broken text: start clean */ }
    return fresh();
  }
  function save() {
    let note = "Saved on this device";
    try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { note = "Not saved (this browser blocks storage)"; }
    $("saved").textContent = note;
  }
  let S = load(), waiting = false, tab = "chat";
  const mine = () => S.bookings.find((k) => k.mine && LIVE[k.status]);

  // ---------------------------------------------------------------- customer chat
  const NUMBER_HINT = /\n?[^\n]*(Reply with a number|Number tho reply|number se reply|నంబర్‌తో|नंबर से)[^\n]*/gi;
  // The map link of a made-up address is dropped. With buttons under a reply, the numbered list that repeats them is dropped.
  function tidy(text, options) {
    const t = String(text).split("\n").filter((l) => !/^🗺️/.test(l)).join("\n");
    if (!options || !options.length) return t.trim();
    return t.replace(/^\s*\*?\d+\.\*?\s.*$/gm, "").replace(NUMBER_HINT, "").replace(/\n{3,}/g, "\n\n").trim();
  }
  function push(m) {
    m.t = Date.now();
    S.chat.push(m);
    if (S.chat.length > 200) S.chat = S.chat.slice(-200);
  }
  function bubble(m) {
    const head = m.who === "rem" ? "<b>Reminder the customer gets</b>\n" : "";
    const time = m.who === "note" ? "" : `<small>${esc(clock(m.t))}</small>`;
    return `<div class="m ${m.who}">${head}${fmt(m.text)}${time}</div>`;
  }
  function chipsFor(last) {
    if (!S.chat.length) return STARTERS;
    if (waiting || !last || last.who === "me" || !last.options) return [];
    return last.options;
  }
  function renderChat() {
    const box = $("msgs"), q = $("quick"), last = S.chat[S.chat.length - 1];
    box.innerHTML = S.chat.length ? S.chat.map(bubble).join("") : HINT;
    box.classList.toggle("empty", !S.chat.length); // no tall empty box on first open: the starter lines and the box stay in view
    if (waiting) box.insertAdjacentHTML("beforeend", '<div class="typing" id="typing">Sample Salon is typing…</div>');
    box.scrollTop = box.scrollHeight;
    q.innerHTML = chipsFor(last).map((o, i) => `<button type="button" data-i="${i}">${esc(o)}</button>`).join("");
    // A tap sends the button's own words, as a WhatsApp tap does; a number could be read as an hour ("8" = 8 o'clock?).
    q._words = last && last.words;
  }

  // ---------------------------------------------------------------- what the engine reports, onto the owner's side
  function mark(b, status) {
    const x = S.bookings.find((k) => k.mine && LIVE[k.status] && k.date_iso === b.date_iso && k.slot === b.slot);
    if (x) x.status = status;
  }
  const alert = (text) => S.alerts.unshift({ t: Date.now(), text });
  // One line of a message for the owner's list: its first line, cut at a word, with "…" when there was more.
  function gist(text) {
    const first = String(text).split("\n").find((l) => l.trim()) || "";
    if (first.length <= 110) return first === String(text).trim() ? first : first + " …";
    return first.slice(0, 110).replace(/\s+\S*$/, "") + " …";
  }
  const ON = {
    booking(e) {
      if (e.replaces) mark(e.replaces, "moved");
      const b = e.booking;
      const row = { id: "b" + Date.now(), mine: true, name: b.name || "You", service: b.service, status: "booked" };
      S.bookings.unshift(Object.assign(row, { date_iso: b.date_iso, date: label(b.date_iso), slot: b.slot }));
    },
    cancel_booking: (e) => mark(e.booking, "cancelled"),
    confirmed: (e) => mark(e.booking, "confirmed"),
    notify_owner: (e) => alert(e.text),
    handoff(e) {
      alert(e.text.split(". ")[0] + ".");
      const lines = S.chat.filter((m) => m.who === "me" || m.who === "bot").slice(-6).map((m) => ({ who: m.who, text: gist(m.text) }));
      S.needs.unshift({ t: Date.now(), lines });
    },
  };
  // The bot says nothing while a person has the chat, after STOP, or once a visitor says they are under 18. A real
  // customer would then hear from the salon; here nobody will, so the page says why it is quiet and how to go on.
  function quiet(st, text) {
    if (st.minor) return push({ who: "note", text: QUIET.minor });
    if (st.optedOut) return push({ who: "note", text: QUIET.stop, options: ["START"] });
    alert("The customer wrote again while waiting for a person: " + text.slice(0, 120));
    return push({ who: "note", text: QUIET.person, options: ["menu"] });
  }
  function answer(text) {
    const busy = S.bookings.filter((b) => LIVE[b.status]).map((b) => ({ date_iso: b.date_iso, slot: b.slot }));
    const out = Turn.turn(bot, S.engine, text, { now: new Date(), busy, channel: "web" });
    S.engine = out.state;
    for (const e of out.events || []) if (ON[e.type]) ON[e.type](e);
    for (const r of out.replies) push({ who: "bot", text: tidy(r.text, r.options), options: r.options || null });
    if (!out.replies.length) quiet(out.state, text);
  }
  function send(text, shown) {
    text = String(text == null ? "" : text).trim().slice(0, MAX);
    if (!text || waiting) return;
    push({ who: "me", text: shown || text });
    waiting = true;
    render();
    setTimeout(() => {
      try { answer(text); } catch (e) { push({ who: "note", text: "Something went wrong on this page. Your chat is kept. Please send that again." }); }
      waiting = false;
      save();
      render();
      $("text").focus();
      $("send").scrollIntoView({ block: "nearest" }); // the reply may have added buttons: keep the message box on screen
    }, still ? 0 : 450);
  }

  // ---------------------------------------------------------------- owner's side
  function reminder(kind) {
    const b = mine();
    if (!b || waiting) return;
    const day = kind === "day_before";
    const fill = { 1: b.name, 2: day ? b.service : cfg.business, 3: day ? cfg.business : b.slot, 4: day ? b.date : cfg.address, 5: b.slot };
    const text = String(REM[kind] || "").replace(/\{\{(\d)\}\}/g, (m, n) => fill[n] || "");
    push({ who: "rem", text, options: ["Confirm", "Reschedule", "Cancel"], words: ["confirm", "reschedule", "cancel"] });
    save();
    show("chat");
    render();
  }
  const alertRow = (a) => `<li>${fmt(a.text)}<span class="sm">${esc(clock(a.t))}</span></li>`;
  function bookingRow(b) {
    const who = `<b>${esc(b.name)} · ${esc(b.service)}</b><span class="st ${b.status}">${STATUS[b.status]}</span>`;
    const note = b.sample ? " · made-up customer, so you can see a full hour" : "";
    return `<li class="bk"><div class="row">${who}</div><span class="sm">${esc(b.date)} at ${esc(b.slot)}${note}</span></li>`;
  }
  function needRow(n) {
    const lines = n.lines.map((l) => `<div class="muted">${l.who === "me" ? "Customer" : "Bot"}: ${fmt(l.text)}</div>`).join("");
    return `<li><b>Handed to a person at ${esc(clock(n.t))}</b>${lines}</li>`;
  }
  function renderOwner() {
    $("alerts").innerHTML = S.alerts.length ? S.alerts.map(alertRow).join("") : NO_ALERTS;
    $("bookings").innerHTML = S.bookings.map(bookingRow).join("");
    $("needs").innerHTML = S.needs.length ? S.needs.map(needRow).join("") : NO_NEEDS;
    const live = mine(), unseen = S.alerts.length - S.seen, badge = $("badge");
    $("rem-none").hidden = !!live;
    $("rem-btns").hidden = !live;
    badge.hidden = unseen <= 0 || tab === "owner";
    badge.textContent = unseen > 0 ? String(unseen) : "";
  }
  function show(which) {
    tab = which;
    if (which === "owner") S.seen = S.alerts.length;
    $("tab-chat").setAttribute("aria-selected", String(which === "chat"));
    $("tab-owner").setAttribute("aria-selected", String(which === "owner"));
    $("pane-chat").hidden = which !== "chat";
    $("pane-owner").hidden = which !== "owner";
    renderOwner();
  }
  function render() { renderChat(); renderOwner(); }

  // ---------------------------------------------------------------- wiring
  function count() {
    const n = $("text").value.length;
    $("count").textContent = n > MAX - 100 ? `${n} / ${MAX}` : "";
  }
  $("quick").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    const words = $("quick")._words, lab = b.textContent;
    send(words ? words[+b.dataset.i] : lab, lab);
  });
  $("send").addEventListener("submit", (e) => {
    e.preventDefault();
    send($("text").value);
    $("text").value = "";
    count();
  });
  $("text").addEventListener("input", count);
  $("tab-chat").addEventListener("click", () => show("chat"));
  $("tab-owner").addEventListener("click", () => show("owner"));
  $("rem-day").addEventListener("click", () => reminder("day_before"));
  $("rem-2h").addEventListener("click", () => reminder("two_hours"));
  $("reset").addEventListener("click", () => { $("reset-ask").hidden = false; $("reset-yes").focus(); });
  $("reset-no").addEventListener("click", () => { $("reset-ask").hidden = true; $("reset").focus(); });
  $("reset-yes").addEventListener("click", () => {
    S = fresh();
    $("reset-ask").hidden = true;
    save();
    show("chat");
    render();
    $("text").focus();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("reset-ask").hidden) $("reset-no").click(); });
  show("chat");
  render();
})();
