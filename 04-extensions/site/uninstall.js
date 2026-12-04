// "Why did you leave?" (Tab Lifeboat 0.5). Sends one event only when the person presses Send. The extension adds
// ?v=version&d=days used, and &i=its random insights id only for people who had said yes to usage insights.
(() => {
  const KEY = "phc_maGH3EQuPJgNo9Zb3Zw94QL9BaSERKEURVs7qVcbs35j";   // PostHog public write-only project key
  const q = new URLSearchParams(location.search);
  const v = (q.get("v") || "").replace(/[^0-9.]/g, "").slice(0, 12);
  const d = Number.parseInt(q.get("d") || "", 10);
  const i = /^[0-9a-f-]{36}$/i.test(q.get("i") || "") ? q.get("i") : null;
  const $ = (id) => document.getElementById(id);
  // 0.7: the page speaks the language chosen in the extension (&l=), else the browser's; English stays as written in the HTML.
  const all = window.TL_I18N || {}; const want = [q.get("l") || "", ...(navigator.languages || [navigator.language || ""])].map((x) => String(x).toLowerCase().slice(0, 2));
  const lang = want.find((x) => x === "en" || Object.hasOwn(all, x)) || "en"; const L = lang === "en" ? {} : all[lang];
  const EN = { send: "Send", sending: "Sending…", pick: "Pick a reason or write a few words.", badEmail: "That email doesn't look right. Leave it empty if you don't need a reply.", fail: "Couldn't send (no connection?). Your answer is still here; try again." };
  const t = (k) => L[k] || EN[k] || "";
  if (lang !== "en") {
    document.documentElement.lang = lang;
    for (const el of document.querySelectorAll("[data-t]")) { const s = L[el.dataset.t]; if (s) el.textContent = s; }
    for (const el of document.querySelectorAll("[data-tp]")) { const s = L[el.dataset.tp]; if (s) el.placeholder = s; }
    if (lang === "ro") $("policy").href = "privacy-ro.html#feedback";
  }
  const form = $("bye"); let busy = false;
  form.addEventListener("submit", async (e) => {
    e.preventDefault(); if (busy) return;
    const reason = (form.querySelector("input[name=reason]:checked") || {}).value || "";
    const more = $("more").value.trim().slice(0, 1000), email = $("email").value.trim().slice(0, 254);
    if (!reason && more.length < 3) { $("msg").textContent = t("pick"); return; }
    if (email && !$("email").checkValidity()) { $("msg").textContent = t("badEmail"); return; }
    busy = true; $("send").disabled = true; $("send").textContent = t("sending");
    const props = { distinct_id: i || `bye-${crypto.randomUUID()}`, $process_person_profile: !!i, reason, text: more || null, email: email || null,
      app_version: v || null, page_lang: lang, days_used: Number.isFinite(d) && d >= 0 ? Math.min(d, 5000) : null };
    const ctl = new AbortController(); const timer = setTimeout(() => ctl.abort(), 10000);
    try {
      const r = await fetch("https://eu.i.posthog.com/batch/", { method: "POST", headers: { "content-type": "application/json" }, credentials: "omit", referrerPolicy: "no-referrer", signal: ctl.signal,
        body: JSON.stringify({ api_key: KEY, batch: [{ event: "tl_uninstalled", timestamp: new Date().toISOString(), properties: props }] }) });
      if (!r.ok) throw new Error(String(r.status));
      form.hidden = true; $("thanks").hidden = false; $("thanks").querySelector("h2").focus();
    } catch { $("msg").textContent = t("fail"); }
    finally { clearTimeout(timer); busy = false; $("send").disabled = false; $("send").textContent = t("send"); }
  });
})();
