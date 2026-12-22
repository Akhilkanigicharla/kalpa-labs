// Tab Lifeboat invite page (2.7, SHARE-SPEC-2.7.md): https://kalpalabs.dpdns.org/tab-lifeboat/invite/#<CODE>.
// Shows the friend's code; if Tab Lifeboat is in this browser, "Use my invite" hands the code to it ({type:"invite"}),
// and the extension decides (once per install, never your own code). Installs, ratings and reviews are never rewarded.
(() => {
  "use strict";
  const { STORE, REF_RE, ask, isUs, copyText } = globalThis.TLBExt;
  const { t, n } = globalThis.TLBT;   // 2.7 worldwide: the visitor's language (i18n.js)
  const $ = (id) => document.getElementById(id);
  const raw = location.hash.slice(1);
  const code = (() => { try { return decodeURIComponent(raw); } catch { return raw; } })().trim().toUpperCase().slice(0, 32);
  const valid = REF_RE.test(code);
  $("store").href = STORE;

  if (valid) {
    $("code").textContent = code; $("code-box").hidden = false;
    $("copy").addEventListener("click", () => copyText($("copy"), code, $("code"), t("copyCode")));
  } else {
    $("bad").hidden = false; $("after").hidden = true;
  }

  const say = (text, tone) => { const r = $("result"); r.className = `status ${tone || ""}`.trim(); r.textContent = text; r.hidden = false; };
  const ANSWERS = {
    used: [t("used"), "bad"], own: [t("own"), "bad"], bad: [t("badCode"), "bad"],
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
    if (has && !valid) say(t("hasNoCode"), "");
  }

  $("use").addEventListener("click", async () => {
    const b = $("use");
    b.disabled = true; b.textContent = t("sending");
    const r = await ask({ type: "invite", code }, 4000);
    if (r && r.ok === true) {
      const days = Number.isInteger(r.days) && r.days > 0 && r.days <= 60 ? r.days : 7;
      say(n("done", days), "ok");
      b.textContent = t("inviteUsed");
      $("title").textContent = t("inviteOn"); $("title").focus({ preventScroll: true });
      return;
    }
    const [text, tone] = (r && ANSWERS[r.error]) || [t("noAnswerInvite"), "bad"];
    say(text, tone);
    b.disabled = false; b.textContent = t("useInvite");
  });

  // Someone who adds Tab Lifeboat from here comes back to this tab: look again, so the button appears without a reload.
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") void check(); });
  addEventListener("focus", () => void check());
  addEventListener("hashchange", () => location.reload());
  void check();
})();
