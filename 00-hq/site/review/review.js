// Verified buyer review form (22 Dec 2026). The buyer's link (?p=<payment id>&t=<token>) is checked by the server on every
// call (/review/api/*); this page only shows the form. All text goes in with textContent, never as HTML.
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const q = new URLSearchParams(location.search), p = q.get("p") || "", t = q.get("t") || "";
  const form = $("form"), save = $("save"), text = $("text"), done = $("done");
  const SAY = ["Any rating is welcome, high or low.", "1 out of 5: poor", "2 out of 5: below what I hoped", "3 out of 5: okay",
    "4 out of 5: good", "5 out of 5: very good"];
  const ok = /^pay_[A-Za-z0-9]{6,30}$/.test(p) && /^[a-f0-9]{32}$/.test(t);
  let busy = false;

  function fail(msg) {
    $("loading").hidden = true;
    const f = $("fail"); f.textContent = msg; f.hidden = false;
  }

  function paint() {
    const v = Number((form.querySelector("input[name=rating]:checked") || {}).value || 0);
    for (let n = 1; n <= 5; n++) {
      const l = form.querySelector(`label[for=r${n}]`);
      l.classList.toggle("on", n <= v);
      l.firstElementChild.textContent = n <= v ? "\u2605" : "\u2606";
    }
    $("starsay").textContent = SAY[v];
  }

  function count() { $("textcount").textContent = `${text.value.length} / 600`; }

  function fill(r) {
    if (!r) { $("delbox").hidden = true; return; }
    const radio = $(`r${r.rating}`);
    if (radio) radio.checked = true;
    text.value = r.text || "";
    $("name").value = r.name || "";
    $("consent").checked = r.consent === true;
    $("delbox").hidden = false;
    save.textContent = "Save my changes";
    paint(); count();
  }

  async function call(path, opts) {
    const r = await fetch(path, { credentials: "same-origin", cache: "no-store", referrerPolicy: "no-referrer", ...opts });
    const j = await r.json().catch(() => ({}));
    return { ok: r.ok, j };
  }
  const post = (path, body) => call(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ p, t, ...body }) });

  function say(msg, good) {
    done.textContent = msg;
    done.className = `msg ${good ? "ok" : "bad"}`;
    done.setAttribute("role", good ? "status" : "alert");
    done.hidden = false;
  }

  async function load() {
    if (!ok) return fail("This review link is not complete. Please open the link from your kit email again.");
    try {
      const { ok: good, j } = await call(`/review/api/order?p=${encodeURIComponent(p)}&t=${encodeURIComponent(t)}`);
      if (!good) return fail(j.error || "We could not open your review just now. Please try again in a minute.");
      $("for").textContent = `For your ${j.name}.`;
      $("loading").hidden = true;
      form.hidden = false;
      fill(j.review);
    } catch {
      fail("You seem to be offline. Please check your connection and reload this page.");
    }
  }

  form.addEventListener("change", (e) => { if (e.target.name === "rating") paint(); });
  text.addEventListener("input", count);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (busy) return;   // a double tap saves once
    const checked = form.querySelector("input[name=rating]:checked");
    if (!checked) { say("Please choose a star rating from 1 to 5.", false); $("r1").focus(); return; }
    busy = true; save.disabled = true; done.hidden = true;
    const label = save.textContent, trap = $("leave-empty"), trapped = trap.value; save.textContent = "Saving…";
    trap.value = "";   // if an autofill tool filled the hidden bot trap, the next try goes through
    try {
      const { ok: good, j } = await post("/review/api/save", { rating: Number(checked.value), text: text.value, name: $("name").value,
        consent: $("consent").checked, website: trapped });
      if (good) { fill(j.review); say(j.message, true); } else { save.textContent = label; say(j.error || "We could not save that. Please try again.", false); }
    } catch {
      save.textContent = label;
      say("You seem to be offline. Your words are still here: try again when you are back online.", false);
    } finally { busy = false; save.disabled = false; }
  });

  $("del").addEventListener("click", () => { $("sure").hidden = false; $("no").focus(); });
  $("no").addEventListener("click", () => { $("sure").hidden = true; $("del").focus(); });
  $("yes").addEventListener("click", async () => {
    if (busy) return;
    busy = true;
    try {
      const { ok: good, j } = await post("/review/api/delete", {});
      if (!good) { say(j.error || "We could not delete it just now. Please try again.", false); return; }
      form.reset(); paint(); count();
      $("sure").hidden = true; $("delbox").hidden = true; save.textContent = "Save my review";
      say(j.message, true);
    } catch {
      say("You seem to be offline. Nothing was deleted: try again when you are back online.", false);
    } finally { busy = false; }
  });

  load();
})();
