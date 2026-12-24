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
  // v2.4: promise Google Drive only in a build where it works (the Google sign-in client is set at build time)
  const drive = await send<{ ready?: boolean }>({ type: "drive-status" });
  if (drive.ok && drive.ready === false) {   // v2.9 review: no Drive promise anywhere on this page until Drive can be turned on
    $("pro-text").textContent = "Every feature is open for 14 days: up to 12 spaces, auto-archive and the full snapshot history. No card needed. After that, saving and restoring stay free forever.";
    $("drive-copy").textContent = "Download a backup file now and then.";
    $("privacy").textContent = "Private by design: your tabs never leave this computer unless you share a link yourself.";
  }
})();

// v2.7: the grouping and sharing demo (also opened from settings as welcome.html#demo). "Try it" adds a starter pack and
// opens it as a real coloured tab group, so the person can press Share on it straight away.
if (location.hash === "#demo") { $("demo").scrollIntoView({ block: "start" }); $("demo").focus(); }
$("demo-try").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("demo-try"); b.disabled = true; $("demo-msg").textContent = "Opening…";
  const r = await send<{ tabs: number }>({ type: "pack-add", id: "learn-code", scope: "open" }); b.disabled = false;
  $("demo-msg").textContent = r.ok ? `Opened the "Learn to code" pack as a tab group in a new window (${r.tabs} tabs). It's saved too: press Share on it in Tab Lifeboat to send it to a friend.` : (r.error || "Couldn't open it. Try again.");
});
$("demo-share").addEventListener("click", go("#sessions"));
