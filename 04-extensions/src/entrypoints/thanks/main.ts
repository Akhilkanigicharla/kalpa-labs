import "../popup/style.css";
import "../options/options.css";
import "../welcome/welcome.css";
import { startI18n } from "../../lib/i18n-dom";
import { planWord, type ProState, unlocksFor } from "../../lib/pay"; import { confetti } from "../../lib/motion";
void startI18n();

// v2.4 "Payment complete" page: opened by the extension itself the moment a signed licence key is accepted (pasted in
// settings, or handed over by our own thank-you page after checkout). It says what was bought, what is unlocked now,
// where the receipt is, and the one first step that makes Pro useful. No upsell, no countdown.
const send = <T = Record<string, unknown>>(msg: object) =>
  (browser.runtime.sendMessage(msg) as Promise<T & { ok: boolean }>).catch(() => ({ ok: false }) as T & { ok: boolean });
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const LANG = (document.documentElement.lang || "en").slice(0, 2);
const day = (t: number) => new Date(t).toLocaleDateString(LANG === "en" ? "en-GB" : LANG, { day: "numeric", month: "short", year: "numeric" });

$("go-pro").addEventListener("click", () => void browser.tabs.update({ url: browser.runtime.getURL("/options.html#pro" as "/options.html") }));
void (async () => {
  const drive = await send<{ ready?: boolean }>({ type: "drive-status" });
  const driveLine = document.querySelector<HTMLElement>("#first p"); if (driveLine) driveLine.hidden = drive.ok && drive.ready === false;   // v2.9: no Drive promise while Drive isn't available
  for (const u of unlocksFor(!(drive.ok && drive.ready === false))) { const li = document.createElement("li"); li.textContent = u; $("unlocked").append(li); }
  const st = await send<ProState & { app?: boolean }>({ type: "licence-status" });
  const line = $("plan-line");
  if (!st.ok || st.phase === "none" || st.phase === "ended") {
    $("title").textContent = "Pro isn't on yet";
    line.textContent = "We couldn't find a working key on this computer. Paste the key from your receipt email in Backups and settings, under Pro.";
  } else if (st.phase === "lifetime") line.textContent = "Tab Lifeboat Pro for life. Nothing more to pay.";
  else line.textContent = st.app ? `You have Pro until ${day(st.endsAt ?? 0)}.` : `Tab Lifeboat Pro, ${planWord(st.kind)}. It renews or ends on ${day(st.endsAt ?? 0)}.`;   // v2.9: a one-time payment never renews
  $("title").focus(); if (st.ok && st.phase !== "none" && st.phase !== "ended") confetti($("title"));   // once, for the real win
})();
