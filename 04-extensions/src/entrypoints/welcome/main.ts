import "../popup/style.css";
import "../options/options.css";
import "./welcome.css";
import { startI18n } from "../../lib/i18n-dom";
void startI18n();

// v2.3 welcome page: opened once, on a fresh install only (never on an update). It shows that the first snapshot is
// already taken and offers the two next steps (import, backup). Nothing here is required; closing the tab is fine.
const send = <T = Record<string, unknown>>(msg: object) =>
  (browser.runtime.sendMessage(msg) as Promise<T & { ok: boolean; error?: string }>).catch(() => ({ ok: false, error: "Tab Lifeboat is busy. Try again." }) as T & { ok: boolean; error?: string });
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const go = (hash: string) => () => void browser.tabs.update({ url: browser.runtime.getURL(`/options.html${hash}` as "/options.html") });
$("go-import").addEventListener("click", go("#import"));
$("go-backup").addEventListener("click", go("#h-file-a"));
void (async () => {
  await send({ type: "snapshot" });   // the first copy right now, so the promise on this page is already true
  const st = await send<{ lastSnapshot: number | null }>({ type: "status" });
  $("saved-now").textContent = st.ok && st.lastSnapshot ? "First copy saved just now." : "The first copy is saved within 5 minutes.";
})();
