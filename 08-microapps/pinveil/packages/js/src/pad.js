// PinVeil.mount(): the server-verified PIN pad (spec/API.md "Browser routes").
// What the page can see: a picture of the keys (a cross-origin image the page can't read), twelve
// transparent buttons named by position, and a count of taps. Digits never enter the DOM, aria or events.
// The browser never learns the result: onDone only says "finished"; the business server calls /verify.
import { createApi, PinVeilError } from "./api.js";
import { mergeLabels, spell, word } from "./strings.js";
import { CSS } from "./styles.js";
import { qrSvg } from "./qr.js";

// 3 x 4 grid, read left to right, top to bottom: slots 0-8, then [fn] [slot 9] [fn]
const CELLS = [0, 1, 2, 3, 4, 5, 6, 7, 8, "L", 9, "R"];
const MODES = ["shuffle", "shift", "veil"];
const THEME_KEYS = ["accent", "accentFg", "fg", "muted", "bad", "focus", "padBg", "keyBg", "fnBg", "fnFg", "border", "radius", "font", "width"];

function h(tag, attrs, kids) {
  const e = document.createElement(tag);
  if (attrs) for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "text") e.textContent = v; else if (k === "class") e.className = v; else e.setAttribute(k, v === true ? "" : v);
  }
  if (kids) e.append(...kids);
  return e;
}

function sheet(root, nonce) {
  try {
    if ("adoptedStyleSheets" in root && typeof CSSStyleSheet === "function") {
      const s = new CSSStyleSheet(); s.replaceSync(CSS); root.adoptedStyleSheets = [s]; return;
    }
  } catch (e) { /* fall back to a <style> element */ }
  const st = document.createElement("style");
  if (nonce) st.setAttribute("nonce", nonce);
  st.textContent = CSS;
  root.appendChild(st);
}

export function mount(target, options) {
  if (typeof document === "undefined") throw new PinVeilError("no_dom", "PinVeil.mount needs a browser.", 0);
  const el = typeof target === "string" ? document.querySelector(target) : target;
  if (!el || !el.appendChild) throw new PinVeilError("no_element", "PinVeil.mount: element not found.", 0);
  const o = Object.assign({ idleReminderMs: 10000, idleClearMs: 30000, pollMs: 1500, haptics: false, sound: false, leftHand: false, largeKeys: false }, options || {});
  if (!o.session || !o.token) throw new PinVeilError("missing_session", "PinVeil.mount needs the session and token your server got from POST /sessions.", 0);
  if (/^pv_secret_/.test(o.token) || /^pv_secret_/.test(o.session)) throw new PinVeilError("secret_key_in_browser", "Never put a secret key in the browser. Pass the session token.", 0);
  if (o.mode && MODES.indexOf(o.mode) < 0) throw new PinVeilError("bad_mode", "mode must be shuffle, shift or veil.", 0);
  const L = mergeLabels(o.labels);
  const api = createApi(o);
  const emit = (name, detail) => { if (typeof o["on" + name] === "function") { try { o["on" + name](detail); } catch (e) { setTimeout(() => { throw e; }); } } };

  // ---- DOM (inside a shadow root) ----
  const host = h("div", { class: "pinveil-host" });
  const root = host.attachShadow ? host.attachShadow({ mode: "open" }) : host;
  sheet(root, o.styleNonce);
  if (o.theme) for (const k of THEME_KEYS) if (o.theme[k] != null) host.style.setProperty("--pv-" + k.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase()), String(o.theme[k]));
  const reduced = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) host.classList.add("pv-reduced");

  const title = h("p", { class: "pv-title", text: L.title });
  const dots = h("div", { class: "pv-dots", "aria-hidden": "true" });
  const live = h("p", { class: "pv-sr", "aria-live": "polite", role: "status" });
  const msg = h("p", { class: "pv-msg", "aria-live": "assertive" });
  const img = h("img", { class: "pv-img", alt: "", "aria-hidden": "true", draggable: "false", referrerpolicy: "no-referrer", decoding: "async", crossorigin: null });
  const skel = h("div", { class: "pv-skel", "aria-hidden": "true" });
  const grid = h("div", { class: "pv-grid", role: "group", "aria-label": L.pad });
  const stage = h("div", { class: "pv-stage" + (o.largeKeys ? " large" : "") }, [img, skel, grid]);
  const panel = h("div", { class: "pv-panel", hidden: true });
  const wrap = h("div", { class: "pv" + (o.leftHand ? " left" : ""), part: "pad" }, [title, dots, stage, panel, msg, live]);
  root.appendChild(wrap);

  const slotOf = new WeakMap(); // which slot a button is, kept out of the DOM
  CELLS.forEach((c, pos) => {
    const r = Math.floor(pos / 3), col = pos % 3;
    let b;
    if (typeof c === "number") {
      b = h("button", { type: "button", class: "pv-key pv-digit", "aria-label": L.rows[r] + ", " + L.cols[col] });
      slotOf.set(b, c);
    } else {
      const fn = (c === "L") !== !!o.leftHand ? "clear" : "back";
      b = h("button", { type: "button", class: "pv-key pv-fn", "data-fn": fn, "aria-label": fn === "clear" ? L.clearName : L.backName, text: fn === "clear" ? L.clear : L.back });
    }
    grid.appendChild(b);
  });
  const allButtons = () => [...grid.querySelectorAll("button")];
  el.appendChild(host);

  // ---- state ----
  let st = { i: 0, length: 4, mode: o.mode || "shuffle", k: null, pairing: null, sas: null };
  let phase = "loading", busy = false, dead = false, earphones = false, stepToken = 0;
  let pollT = null, remindT = null, clearT = null, pairUrl = o.pairUrl || o.pair_url || null;

  const say = (text, bad) => { msg.textContent = text || ""; msg.classList.toggle("bad", !!bad); };
  const announce = (text) => { live.textContent = ""; setTimeout(() => { if (!dead) live.textContent = text; }, 30); };
  function drawDots() {
    dots.textContent = "";
    for (let d = 0; d < st.length; d++) dots.appendChild(h("span", { class: "pv-dot" + (d < st.i ? " on" : "") }));
  }
  function progress() {
    drawDots();
    announce(L.progress(st.i, st.length));
    emit("Change", { count: st.i, length: st.length });
  }
  function showStage(on, blank) {
    stage.hidden = !on; dots.hidden = !on;
    stage.classList.toggle("blank", !!blank);
    grid.setAttribute("aria-label", blank ? L.padBlank : L.pad);
  }
  function setPanel(children) {
    panel.textContent = "";
    if (children && children.length) { panel.append(...children); panel.hidden = false; } else panel.hidden = true;
  }

  function stopTimers() {
    clearTimeout(pollT); clearTimeout(remindT); clearTimeout(clearT);
    pollT = remindT = clearT = null;
  }
  function armIdle() {
    clearTimeout(remindT); clearTimeout(clearT);
    if (phase !== "ready" || dead) return;
    remindT = setTimeout(() => { say(L.reminder); announce(L.reminder); }, o.idleReminderMs);
    // PCI-style clear: typed taps are dropped after a quiet spell. Nothing typed yet means nothing to clear.
    if (st.i > 0) clearT = setTimeout(() => restart("timeout"), o.idleClearMs);
  }

  // one identical tone/buzz for every key, off unless the business turns it on
  let audio = null;
  function feedback() {
    if (!reduced) { stage.classList.remove("pv-flash"); void stage.offsetWidth; stage.classList.add("pv-flash"); }
    if (o.haptics && typeof navigator !== "undefined" && navigator.vibrate) { try { navigator.vibrate(12); } catch (e) { /* ignore */ } }
    if (o.sound) {
      try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return;
        audio = audio || new AC();
        const osc = audio.createOscillator(), g = audio.createGain();
        osc.frequency.value = 660; g.gain.value = 0.06;
        osc.connect(g); g.connect(audio.destination);
        osc.start(); osc.stop(audio.currentTime + 0.04);
      } catch (e) { /* no audio */ }
    }
  }

  function speak() {
    if (st.mode !== "shift" || !earphones || dead) return;
    const k = st.k;
    if (!Number.isInteger(k) || k < 0 || k > 9) return;
    const synth = typeof window !== "undefined" && window.speechSynthesis;
    if (!synth || typeof SpeechSynthesisUtterance === "undefined") { say(L.noSpeech, true); return; }
    synth.cancel();
    const u = new SpeechSynthesisUtterance(L.shiftSay.replace("{k}", String(k)));
    if (o.lang) u.lang = o.lang;
    u.rate = 0.9;
    synth.speak(u);
  }

  function picture() {
    if (st.mode === "veil") { img.removeAttribute("src"); skel.hidden = true; return; }
    skel.hidden = false;
    img.onload = () => { skel.hidden = true; };
    img.onerror = () => { skel.hidden = true; if (!dead && phase === "ready") fail(new PinVeilError("pad_image", "The keypad picture didn't load.", 0)); };
    img.src = api.padUrl(st.i);
  }

  function fail(err) {
    if (dead) return;
    if (err && err.status === 410) return restart("expired");
    stopTimers();
    phase = "error";
    busy = false;
    say(err && err.code === "network" ? L.offline : L.failed, true);
    setPanel(o.refresh ? [restartBtn()] : []);
    emit("Error", err);
  }

  async function restart(reason) {
    if (dead) return;
    stopTimers();
    if (typeof window !== "undefined" && window.speechSynthesis) window.speechSynthesis.cancel();
    phase = "restarting"; busy = false; st.i = 0; drawDots();
    emit("Restart", { reason });
    if (typeof o.refresh !== "function") {
      // nothing can mint a new session in the browser: tell the page, which asks its server for one
      showStage(false); setPanel(null);
      phase = "expired";
      say(reason === "timeout" ? L.timedOut : L.expired, true);
      emit("Error", new PinVeilError(reason === "timeout" ? "timeout" : "expired", reason === "timeout" ? L.timedOut : L.expired, 410));
      return;
    }
    say(reason === "timeout" ? L.timedOut + " " + L.restarting : L.restarting);
    try {
      const n = await o.refresh({ reason });
      if (dead) return;
      if (!n || !n.session || !n.token) throw new PinVeilError("bad_refresh", "refresh() must return { session, token }.", 0);
      api.use(n.session, n.token);
      pairUrl = n.pairUrl || n.pair_url || null;
      await start();
    } catch (e) { fail(e instanceof PinVeilError ? e : new PinVeilError("refresh_failed", "Couldn't start a new keypad.", 0)); }
  }

  async function loadStep() {
    const s = await api.step();
    if (!s || typeof s.i !== "number") throw new PinVeilError("bad_response", "Unexpected answer from PinVeil.", 0);
    st = { i: s.i | 0, length: Math.max(4, Math.min(8, s.length | 0)), mode: MODES.indexOf(s.mode) >= 0 ? s.mode : st.mode, k: s.k, pairing: s.pairing || null, sas: s.sas || null };
    return s;
  }

  function ready() {
    phase = "ready"; busy = false;
    setPanel(null);
    if (st.mode === "shift") addSayAgain();
    showStage(true, st.mode === "veil");
    say(st.mode === "veil" ? L.veilHint : st.mode === "shift" ? L.shiftHint : "");
    picture();
    progress();
    speak();
    armIdle();
  }

  function earphoneGate() {
    phase = "earphones";
    showStage(false);
    say("");
    const ok = h("button", { type: "button", class: "pv-btn", text: L.earphonesConfirm });
    ok.addEventListener("click", () => { earphones = true; ready(); });
    setPanel([h("p", { text: L.earphonesPrompt }), ok]);
    ok.focus && ok.focus();
  }

  function addSayAgain() {
    if (st.mode !== "shift") return;
    const again = h("button", { type: "button", class: "pv-btn ghost", text: L.sayAgain });
    again.addEventListener("click", speak);
    setPanel([again]);
  }

  // ---- Phone Veil pairing ----
  function drawSas(code) {
    const c = h("canvas", { class: "pv-sas", role: "img", "aria-label": L.sasName(spell(code)), width: "220", height: "64" });
    try {
      const ctx = c.getContext && c.getContext("2d");
      if (ctx) {
        const dpr = (typeof devicePixelRatio === "number" && devicePixelRatio) || 1;
        c.width = 220 * dpr; c.height = 64 * dpr; ctx.scale(dpr, dpr);
        ctx.fillStyle = getComputedStyle(host).color || "#1E2A1F";
        ctx.font = "600 40px ui-monospace, Menlo, monospace";
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(String(code).split("").join(" "), 110, 34);
      }
    } catch (e) { /* no canvas: the aria-label still carries it */ }
    return c;
  }

  let shownSas = null;
  function pairingView() {
    phase = "pairing";
    showStage(false);
    if (st.pairing === "claimed" && st.sas && /^[0-9]{4}$/.test(st.sas)) {
      if (shownSas === st.sas) return;
      shownSas = st.sas;
      const yes = h("button", { type: "button", class: "pv-btn", text: L.match });
      const no = h("button", { type: "button", class: "pv-btn ghost", text: L.noMatch });
      const answer = async (m) => {
        yes.disabled = no.disabled = true;
        try {
          await api.confirm(m);
          if (!m) { stopTimers(); phase = "rejected"; setPanel([]); say(L.rejected, true); emit("Error", new PinVeilError("pairing_rejected", L.rejected, 0)); if (o.refresh) setPanel([restartBtn()]); return; }
          poll();
        } catch (e) { fail(e); }
      };
      yes.addEventListener("click", () => answer(true));
      no.addEventListener("click", () => answer(false));
      setPanel([h("p", { text: L.matchPrompt }), drawSas(st.sas), h("div", { class: "pv-row" }, [yes, no])]);
      say("");
      announce(L.matchPrompt);
      return;
    }
    if (shownSas) return;
    if (!panel.querySelector(".pv-qr")) {
      const box = h("div", { class: "pv-qr", role: "img", "aria-label": L.qrName });
      if (pairUrl) { try { box.appendChild(qrSvg(pairUrl).svg); } catch (e) { /* too long */ } }
      setPanel([h("p", { text: L.scan }), box]);
      say(L.waitingPhone);
    }
  }
  function restartBtn() {
    const b = h("button", { type: "button", class: "pv-btn", text: L.restart });
    b.addEventListener("click", () => restart("manual"));
    return b;
  }

  async function poll() {
    clearTimeout(pollT);
    if (dead || phase === "ready" || phase === "error" || phase === "rejected") return;
    const my = stepToken;
    try {
      await loadStep();
      if (dead || my !== stepToken) return;
      if (st.pairing === "confirmed") { shownSas = null; ready(); return; }
      if (st.pairing === "expired") { restart("expired"); return; }
      pairingView();
    } catch (e) { if (my === stepToken) return fail(e); return; }
    pollT = setTimeout(poll, o.pollMs);
  }

  async function start() {
    stepToken++;
    phase = "loading"; shownSas = null;
    showStage(true, false); skel.hidden = false;
    say(L.loading);
    try {
      await loadStep();
    } catch (e) { return fail(e); }
    if (dead) return;
    if (st.mode === "veil" && st.pairing !== "confirmed") { pairingView(); pollT = setTimeout(poll, o.pollMs); return; }
    if (st.mode === "shift" && !earphones) return earphoneGate();
    ready();
  }

  async function tap(slot) {
    if (busy || dead || phase !== "ready") return;
    busy = true;
    wrap.classList.add("pv-busy");
    feedback();
    clearTimeout(remindT); clearTimeout(clearT);
    say("");
    if (typeof window !== "undefined" && window.speechSynthesis) window.speechSynthesis.cancel();
    let r;
    try {
      r = await api.tap(slot, st.i);
      if (dead) return;
    } catch (e) {
      wrap.classList.remove("pv-busy");
      busy = false;
      // a tap that may or may not have counted can't be fixed by a retry: start a fresh entry
      if (e.status === 410 || e.code === "network") return restart(e.status === 410 ? "expired" : "network");
      return fail(e);
    }
    wrap.classList.remove("pv-busy");
    st.i = Math.max(0, Math.min(st.length, r.i | 0));
    if (r.done) {
      phase = "finished"; busy = false; stopTimers();
      drawDots(); announce(L.finished); say(L.finished);
      setPanel(null);
      emit("Change", { count: st.i, length: st.length });
      emit("Done", { session: api.session });
      return;
    }
    progress();
    try {
      if (st.mode === "shift") { await loadStep(); if (dead) return; speak(); }
    } catch (e) { busy = false; return fail(e); }
    picture();
    busy = false;
    armIdle();
  }

  grid.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("button");
    if (!b || !grid.contains(b)) return;
    if (b.dataset.fn) {
      if (phase !== "ready" || busy) return;
      feedback();
      // The API has no undo: taps are already on the server, so Clear and Back both start a fresh entry.
      return restart("clear");
    }
    if (slotOf.has(b)) tap(slotOf.get(b));
  });
  grid.addEventListener("keydown", (e) => {
    const moves = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -3, ArrowDown: 3 };
    if (!(e.key in moves)) return;
    const list = allButtons(), at = list.indexOf(root.activeElement || document.activeElement);
    if (at < 0) return;
    const next = at + moves[e.key];
    if (next >= 0 && next < list.length) { e.preventDefault(); list[next].focus(); }
  });
  const onHide = () => { if (document.hidden && window.speechSynthesis) window.speechSynthesis.cancel(); };
  document.addEventListener("visibilitychange", onHide);

  start();

  return {
    get count() { return st.i; },
    get length() { return st.length; },
    get mode() { return st.mode; },
    get phase() { return phase; },
    get busy() { return busy; },
    restart: () => restart("manual"),
    destroy() {
      dead = true; stopTimers();
      document.removeEventListener("visibilitychange", onHide);
      if (typeof window !== "undefined" && window.speechSynthesis) window.speechSynthesis.cancel();
      if (audio && audio.close) { try { audio.close(); } catch (e) { /* ignore */ } }
      host.remove();
    },
  };
}

export { word };
