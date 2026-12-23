// Keyboard everywhere in the vault: Ctrl/Cmd+K or / puts you in the search box from any screen, ? opens the shortcuts
// sheet (a dialog that keeps focus inside until Esc), Alt+1..7 filters by site, and the results list answers the arrows,
// Enter, Ctrl/Cmd+Enter and Esc (views/search.ts). Inside a chat, n/N and Enter/Shift+Enter step through the matches
// (views/chat.ts).
import { escapeAction, siteForKey } from "../../lib/listnav";
import { SITE_IDS, SITE_NAMES } from "../../lib/model";
import { h, qInput } from "./ui";
import { scheduleSearch, searchKey, toggleSiteFilter } from "./views/search";

const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
export const MOD = isMac ? "⌘" : "Ctrl";
const k = (...keys: string[]) => h("span", { class: "keyset" }, ...keys.flatMap((x, i) => [i ? " " : "", h("kbd", {}, x)]));

/** True when the key goes to a text field (then single letters type, they are not shortcuts). */
export const typingIn = (t: EventTarget | null) => {
  const el = t as HTMLElement | null;
  return !!el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable);
};

export function focusSearch() {
  qInput.focus();
  qInput.select();
}

function helpSheet(): HTMLDialogElement {
  const dlg = document.getElementById("help") as HTMLDialogElement;
  if (dlg.dataset.built) return dlg;
  dlg.dataset.built = "1";
  const rows: [Node, string][] = [
    [h("span", {}, k(MOD, "K"), " or ", k("/")), "Go to the search box, from any screen"],
    [k("↑", "↓"), "Pick a result"],
    [k("Enter"), "Open the picked chat at the matching message"],
    [k(MOD, "Enter"), "Open the picked chat on its own AI site, in a new tab"],
    [k("Esc"), "Clear the search; press again to leave the box"],
    [h("span", {}, k("Alt", "1"), " … ", k("Alt", "7")), `Only one AI (${SITE_IDS.map((s, n) => `${n + 1} ${SITE_NAMES[s]}`).join(" · ")}); press again to undo`],
    [h("span", {}, k("n"), " ", k("N")), "In a chat: next and previous match (or Enter and Shift+Enter)"],
    [k("Alt", "Shift", "S"), "On an AI site: save the chat you have open"],
    [h("span", {}, k("a"), k("i"), " ", k("Space")), "In Chrome's address bar: search your vault from any tab"],
    [k("?"), "This list"],
  ];
  dlg.replaceChildren(
    h("h2", { id: "helpTitle" }, "Keyboard shortcuts"),
    h("dl", { class: "keys" }, ...rows.flatMap(([a, b]) => [h("dt", {}, a), h("dd", {}, b)])),
    h("form", { method: "dialog" }, h("button", { class: "btn primary", type: "submit", autofocus: true }, "Close")));
  // keep Tab inside the sheet (the page behind is inert while it is open; this also skips the browser's own bar)
  dlg.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    const f = [...dlg.querySelectorAll<HTMLElement>("button,[href],input,select,textarea,[tabindex]:not([tabindex='-1'])")].filter((x) => !x.hidden);
    if (!f.length) return;
    const first = f[0]!, last = f[f.length - 1]!;
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
  return dlg;
}
export function openHelp() {
  const dlg = helpSheet();
  if (!dlg.open) dlg.showModal();
}

/** Installs the vault's keyboard shortcuts. `onSearch` says whether the search screen is the one open. */
export function installKeys(onSearch: () => boolean) {
  for (const hint of document.querySelectorAll(".search .hint")) hint.textContent = `${MOD} K`;
  document.addEventListener("keydown", (e) => {
    if (e.defaultPrevented || e.isComposing) return;
    const typing = typingIn(e.target);
    if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === "k") { e.preventDefault(); focusSearch(); return; }
    if (document.querySelector("dialog[open]")) return;   // the open sheet has the keyboard
    if (!typing && !e.ctrlKey && !e.metaKey && !e.altKey && e.key === "/") { e.preventDefault(); focusSearch(); return; }
    if (!typing && e.key === "?") { e.preventDefault(); openHelp(); return; }
    const site = siteForKey(e);
    if (site && (onSearch() || e.target === qInput)) { e.preventDefault(); toggleSiteFilter(site); return; }
    if (e.target !== qInput) return;
    if (onSearch() && searchKey(e)) { e.preventDefault(); return; }
    if (e.key === "Escape") {   // other screens: Esc still clears, then leaves the box
      e.preventDefault();
      if (escapeAction(qInput.value) === "clear") { qInput.value = ""; scheduleSearch(); } else qInput.blur();
    }
  });
}
