/* A633 · one box that brings a paid product back on the page the buyer returns to (download and order pages).
   Before: a buyer who paid and then lost the page had to guess which of several checkout pages they paid on, open it and
   find "Paid already? Restore" there. Now they paste the payment ID from their receipt right here.
   It asks this site's own /apps/api/restore, the same check the checkout uses (the payment company confirms the payment
   again), saves the signed purchase record in this browser like the checkout does, and reloads the page.
   When the browser will not save it (private window, storage full or switched off) nothing is reloaded: the page's own script
   gets the same signed record as the event "kalpa:restored" and opens the purchase for as long as the page stays open
   (found by Google Antigravity's read, 31 Dec 2026).
   Talks only to this site. Keeps nothing else. No library, no tracking. */
(function () {
  "use strict";
  var PID = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/;
  var WORDS = {
    shape: "A payment ID starts with pay_ (Razorpay), pp_ (PayPal) or dd_ (Dodo). Copy it from your receipt email.",
    offline: "You seem to be offline. Connect to the internet and try again.",
    net: "We could not check just now. Your payment is safe. Try again in a minute, or write to {support} with your payment ID.",
    wait: "Checking your payment…",
    back: "Found it. Opening your purchase…",
    kept: "Found it. Your payment is safe and your purchase is open on this page. This browser did not save it (private window, or its storage is full or switched off), so finish here before you close or reload this page. To open it again, paste the same payment ID.",
    nosave: "We found your payment, but this browser would not save it (private window, or its storage is full or switched off). Open this page in a normal browser window and paste the ID again, or write to {support} with your payment ID."
  };
  // Emails wrap and add spaces; a payment ID has none.
  function tidy(text) { return String(text == null ? "" : text).replace(/\s+/g, ""); }

  // Ask for each thing this page can open, in order. "Not for this app" (409) means try the next one; any other answer is final.
  async function bringBack(pid, unlocks, post) {
    var last = null;
    for (var i = 0; i < unlocks.length; i++) {
      var r = await post("/apps/api/restore", { payment_id: pid, unlocks: unlocks[i] });
      var b = r.body || {};
      if (r.status === 200 && b.paid && b.unlock && b.unlock.item && b.unlock.sig) return { ok: true, unlock: b.unlock };
      last = { ok: false, status: r.status, message: b.error || b.message || "" };
      if (r.status !== 409) break;
    }
    return last || { ok: false, status: 0, message: "" };
  }

  // Save the signed purchase record and read it back. In: the browser's store and the record. Out: true only when it is really there,
  // because a blocked or full store either throws or quietly keeps nothing, and a reload would then show the same empty box.
  function keep(store, unlock) {
    var key = "kalpa-unlock:" + unlock.item, text = JSON.stringify(unlock);
    try { store.setItem(key, text); return store.getItem(key) === text; } catch (e) { return false; }
  }

  if (typeof module !== "undefined" && module.exports) { module.exports = { tidy: tidy, bringBack: bringBack, keep: keep, PID: PID, WORDS: WORDS }; return; }
  if (typeof document === "undefined") return;

  var box = document.getElementById("restoreBox"); if (!box) return;
  var input = document.getElementById("rbPid"), go = document.getElementById("rbGo"), msg = document.getElementById("rbMsg");
  var unlocks = String(box.getAttribute("data-unlocks") || "").split(",").filter(Boolean);
  var support = box.getAttribute("data-support") || "";
  var label = go.textContent, busy = false;
  function say(text, bad) { msg.textContent = text; msg.className = "rb-msg" + (bad ? " err" : ""); }
  function post(url, body) {
    return fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
      signal: AbortSignal.timeout ? AbortSignal.timeout(20000) : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, body: j }; }); });
  }
  function done() { busy = false; go.disabled = false; go.textContent = label; }
  // The browser will not save: hand the signed record to this page's own script, which opens the purchase and answers with
  // preventDefault(). In: the record. Out: true when the page took it.
  function handOver(unlock) {
    try { return !document.dispatchEvent(new CustomEvent("kalpa:restored", { detail: unlock, cancelable: true })); } catch (e) { return false; }
  }
  function run() {
    if (busy) return;
    var pid = tidy(input.value);
    input.removeAttribute("aria-invalid");
    if (!PID.test(pid)) { input.setAttribute("aria-invalid", "true"); say(WORDS.shape, true); input.focus(); return; }
    if (navigator.onLine === false) { say(WORDS.offline, true); return; }
    busy = true; go.disabled = true; go.textContent = WORDS.wait; say("");
    bringBack(pid, unlocks, post).then(function (r) {
      if (r.ok) {
        var store = null; try { store = localStorage; } catch (e) { /* storage switched off: even reading it throws */ }
        if (store && keep(store, r.unlock)) { say(WORDS.back); location.reload(); return; }
        done();   // not saved, so no reload: it would only show this box again
        if (!handOver(r.unlock)) { say(WORDS.nosave.replace("{support}", support), true); return; }
        var card = box.closest("section"); if (card) card.parentNode.insertBefore(msg, card);   // the box's own card may be hidden now; its message must not be
        say(WORDS.kept); msg.className = "rb-msg rb-kept"; msg.setAttribute("tabindex", "-1"); msg.focus(); return;
      }
      done(); say(r.message || WORDS.net.replace("{support}", support), true);
    }).catch(function () { done(); say(WORDS.net.replace("{support}", support), true); });
  }
  go.addEventListener("click", run);
  input.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); run(); } });
})();
