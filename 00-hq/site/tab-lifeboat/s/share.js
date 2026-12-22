// Tab Lifeboat share link page (2.7, spec SHARE-SPEC-2.7.md). The tabs are inside the address after "#": browsers never
// send that part to a server, so nothing here is stored or logged by us. Format: #v1.<payload>, payload = base64url (no
// padding) of deflate-raw of UTF-8 JSON {"n": name, "g": [[group title, colour, [[url, title], ...]], ...], "r": invite code}.
// Everything read from the link is shown with textContent only; links must be http or https; size limits stop zip bombs.
(() => {
  "use strict";
  const LIM = { payload: 60000, json: 200000, tabs: 100, groups: 20, url: 2048, name: 100, group: 100, title: 120 };
  const COLORS = ["grey", "blue", "red", "yellow", "green", "pink", "purple", "cyan", "orange"];
  const REF_RE = /^[A-HJ-NP-Z2-9]{8}$/;

  class ShareError extends Error { constructor(kind) { super(kind); this.kind = kind; } }

  // Text for display: control and direction-changing characters out (they can make a title pretend to be a host), clipped.
  const clean = (v, max) => (typeof v === "string"
    ? [...v.replace(/[\u0000-\u001f\u007f-\u009f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, " ").replace(/\s+/g, " ").trim()].slice(0, max).join("")
    : "");
  /** A web address that is safe to link to, or null: http/https only, at most 2048 chars, no user:password@ part. */
  function safeUrl(v) {
    if (typeof v !== "string" || !v || v.length > LIM.url) return null;
    let u; try { u = new URL(v); } catch { return null; }
    if ((u.protocol !== "http:" && u.protocol !== "https:") || !u.hostname) return null;
    u.username = ""; u.password = "";
    return u;
  }
  function b64uBytes(s) {
    const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4));
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  /** deflate-raw -> bytes, stopping as soon as the output passes the JSON limit (a tiny link can't blow up the tab). */
  async function inflate(bytes) {
    let ds;
    try { ds = new DecompressionStream("deflate-raw"); } catch { throw new ShareError("old-browser"); }
    const reader = new Blob([bytes]).stream().pipeThrough(ds).getReader();
    const parts = []; let n = 0;
    try {
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        n += value.length;
        if (n > LIM.json) { reader.cancel().catch(() => {}); throw new ShareError("too-big"); }
        parts.push(value);
      }
    } catch (e) { throw e instanceof ShareError ? e : new ShareError("bad"); }
    const all = new Uint8Array(n); let o = 0;
    for (const p of parts) { all.set(p, o); o += p.length; }
    return all;
  }
  /** The checked share, or a ShareError whose kind says what went wrong. */
  function normalise(obj, payload) {
    if (!obj || typeof obj !== "object" || Array.isArray(obj) || !Array.isArray(obj.g)) throw new ShareError("bad");
    const groups = []; let tabs = 0, dropped = 0, cut = false;
    for (const g of obj.g) {
      if (groups.length >= LIM.groups) { cut = true; break; }
      if (!Array.isArray(g) || !Array.isArray(g[2])) continue;
      const list = [];
      for (const t of g[2]) {
        const u = Array.isArray(t) ? safeUrl(t[0]) : null;
        if (!u) { dropped++; continue; }
        if (tabs >= LIM.tabs) { cut = true; break; }
        list.push({ url: u.href, host: u.hostname.replace(/^www\./, ""), title: clean(t[1], LIM.title) });
        tabs++;
      }
      if (list.length) groups.push({ title: clean(g[0], LIM.group), color: COLORS.includes(g[1]) ? g[1] : "", tabs: list });
      if (cut) break;
    }
    return { name: clean(obj.n, LIM.name), groups, tabs, dropped, cut, ref: typeof obj.r === "string" && REF_RE.test(obj.r) ? obj.r : "", link: `v1.${payload}` };
  }
  async function decode(hash) {
    const raw = String(hash || "").replace(/^#/, "").trim();
    if (!raw) throw new ShareError("empty");
    if (!raw.startsWith("v1.")) throw new ShareError(/^v\d+\./.test(raw) ? "newer" : "bad");
    const p = raw.slice(3);
    if (p.length > LIM.payload) throw new ShareError("too-big");
    if (!/^[A-Za-z0-9_-]+$/.test(p)) throw new ShareError("bad");
    let bytes; try { bytes = b64uBytes(p); } catch { throw new ShareError("bad"); }
    const text = await inflate(bytes);
    let obj; try { obj = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(text)); } catch { throw new ShareError("bad"); }
    return normalise(obj, p);
  }

  if (!globalThis.document) { globalThis.__tlbShare = { decode, normalise, ShareError, LIM }; return; }   // node tests

  // ---------------------------------------------------------------- page
  const { STORE, ask, isUs, copyText } = globalThis.TLBExt;
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  // 2.7 worldwide: every word on this page comes from i18n.js in the visitor's language
  const { t, n } = globalThis.TLBT;
  const ERR = { empty: "empty", bad: "bad", "too-big": "big", "no-tabs": "noTabs", newer: "newer", "old-browser": "old" };
  function ready(focusId) {
    $("loading").hidden = true; $("title").hidden = false; $("card").removeAttribute("aria-busy");
    if (focusId) $(focusId).focus({ preventScroll: true });
  }
  function showError(kind) {
    const k = ERR[kind] || "bad"; const head = t(`${k}T`);
    $("title").textContent = head; document.title = `${head} · Tab Lifeboat`; $("err-line").textContent = t(`${k}L`); $("err-what").textContent = t(`${k}W`);
    $("loading-sr").textContent = head;
    $("error").hidden = false; ready();
  }
  function renderGroups(s) {
    const box = $("groups"); box.replaceChildren();
    for (const g of s.groups) {
      const sec = el("section", "group"), h = el("h2");
      const dot = el("span", g.color ? `dot g-${g.color}` : "dot none"); dot.setAttribute("aria-hidden", "true");
      h.append(dot, el("span", "", g.title || (g.color ? t("unnamedGroup", t(g.color)) : t("notInGroup"))), el("span", "n", n("tabs", g.tabs.length)));
      const ul = el("ul", "tabs");
      for (const tab of g.tabs) {
        const a = el("a");
        a.href = tab.url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.referrerPolicy = "no-referrer";
        a.append(el("span", "t", tab.title || tab.host), el("span", "h", tab.host), el("span", "sr", t("opensNew")));
        const li = el("li"); li.append(a); ul.append(li);
      }
      sec.append(h, ul); box.append(sec);
    }
  }
  async function run() {
    let s;
    try { s = await decode(location.hash); } catch (e) { return showError(e instanceof ShareError ? e.kind : "bad"); }
    if (!s.tabs) return showError("no-tabs");
    const name = s.name || t("sharedTabs");
    document.title = `${name} · Tab Lifeboat`;
    $("title").textContent = name;
    const named = s.groups.filter((g) => g.color).length;
    $("meta").textContent = named ? `${t("tabsInGroups", n("tabs", s.tabs), n("groups", named))}${s.groups.length > named ? t("plusLoose") : ""}` : n("tabs", s.tabs);
    const notes = [];
    if (s.dropped) notes.push(n("dropped", s.dropped));
    if (s.cut) notes.push(t("cut", s.tabs.toLocaleString(globalThis.TLBT.lang)));
    if (notes.length) { $("cut").textContent = notes.join(" "); $("cut").hidden = false; }
    renderGroups(s);

    const has = isUs(await ask({ type: "ping" }));
    $("has-ext").hidden = !has; $("no-ext").hidden = has;
    if (has) {
      const b = $("open-all"), st = $("open-status");
      b.addEventListener("click", async () => {
        b.disabled = true; b.textContent = t("sending");
        const r = await ask({ type: "share-open", link: s.link }, 4000);
        b.disabled = false; b.textContent = t("openAll");
        st.hidden = false;
        if (r && r.ok === true) { st.className = "status ok"; st.textContent = t("checkApp"); }
        else { st.className = "status bad"; st.textContent = t("noAnswerShare"); }
      });
    } else {
      $("store").href = STORE;
      if (s.ref) {
        $("store").textContent = t("getWithCode", s.ref);
        $("code").textContent = s.ref; $("invite").hidden = false;
        $("use-invite").href = `/tab-lifeboat/invite/#${s.ref}`;
        $("copy").addEventListener("click", () => copyText($("copy"), s.ref, $("code"), t("copyCode")));
      }
    }
    $("loading-sr").textContent = n("ready", s.tabs);
    $("share").hidden = false; ready();
  }
  addEventListener("hashchange", () => location.reload());   // another share link pasted into the same tab
  void run();
})();
