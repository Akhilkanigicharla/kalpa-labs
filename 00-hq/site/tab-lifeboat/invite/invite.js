// Tab Lifeboat invite page (2.7, SHARE-SPEC-2.7.md): https://kalpalabs.dpdns.org/tab-lifeboat/invite/#<CODE>.
// Shows the friend's code; if Tab Lifeboat is in this browser, "Use my invite" hands the code to it ({type:"invite"}),
// and the extension decides (once per install, never your own code). Installs, ratings and reviews are never rewarded.
(() => {
  "use strict";
  const { STORE, REF_RE, ask, isUs, copyText } = globalThis.TLBExt;
  const $ = (id) => document.getElementById(id);
  const raw = location.hash.slice(1);
  const code = (() => { try { return decodeURIComponent(raw); } catch { return raw; } })().trim().toUpperCase().slice(0, 32);
  const valid = REF_RE.test(code);
  $("store").href = STORE;

  if (valid) {
    $("code").textContent = code; $("code-box").hidden = false;
    $("copy").addEventListener("click", () => copyText($("copy"), code, $("code"), "Copy code"));
  } else {
    $("bad").hidden = false; $("after").hidden = true;
  }

  const say = (text, tone) => { const r = $("result"); r.className = `status ${tone || ""}`.trim(); r.textContent = text; r.hidden = false; };
  const ANSWERS = {
    used: ["This Tab Lifeboat has already used an invite code. Each install can use one.", "bad"],
    own: ["That's your own code. Send this link to a friend instead: when they buy Pro, you get 30 days of Pro.", "bad"],
    bad: ["Tab Lifeboat didn't accept this code. Ask your friend to send the invite link again.", "bad"],
  };

  let found = false, busy = false;
  async function check() {
    if (found || busy) return;
    busy = true;
    const has = isUs(await ask({ type: "ping" }));
    busy = false;
    $("checking").hidden = true;
    found = has;
    $("has-ext").hidden = !(has && valid);
    $("no-ext").hidden = has;
    if (has && !valid) say("Tab Lifeboat is already in this browser. This link has no code to use.", "");
  }

  $("use").addEventListener("click", async () => {
    const b = $("use");
    b.disabled = true; b.textContent = "Sending to Tab Lifeboat…";
    const r = await ask({ type: "invite", code }, 4000);
    if (r && r.ok === true) {
      const days = Number.isInteger(r.days) && r.days > 0 && r.days <= 60 ? r.days : 7;
      say(`Done: ${days} extra days of Pro are on. Open Tab Lifeboat to see them.`, "ok");
      b.textContent = "Invite used";
      $("title").textContent = "Your invite is on"; $("title").focus({ preventScroll: true });
      return;
    }
    const [text, tone] = (r && ANSWERS[r.error]) || ["Tab Lifeboat didn't answer. Update it from the Chrome Web Store, then try again.", "bad"];
    say(text, tone);
    b.disabled = false; b.textContent = "Use my invite";
  });

  // Someone who adds Tab Lifeboat from here comes back to this tab: look again, so the button appears without a reload.
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") void check(); });
  addEventListener("focus", () => void check());
  addEventListener("hashchange", () => location.reload());
  void check();
})();
