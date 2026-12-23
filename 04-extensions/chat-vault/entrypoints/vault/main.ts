// The vault screen: router, keyboard and boot. Each screen lives in views/; shared helpers in ui.ts, state in state.ts.
// Everything runs on this computer.
import { BRAND } from "../../lib/brand";
import "@fontsource/inter/400.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "../../assets/ui.css";
import "../../assets/look.css";
import { needsCheck, PAYMENTS_ON, recheck } from "../../lib/pro";
import { readChange } from "../../lib/changes";
import { DEFAULTS, getSettings } from "../../lib/settings";
import { loadSettings, onReload, ready, refreshChats, reload, setRender, settings, updateSettings, useSettings } from "./state";
import { applyTheme } from "./theme";
import { updatePlaces } from "./places";
import { clearToasts, h, icon, main, qInput, toast } from "./ui";
import { viewChat } from "./views/chat";
import { renderFolders, viewChats } from "./views/chats";
import { viewImport } from "./views/import";
import { viewPrompts, viewSnippets, viewStarred } from "./views/library";
import { viewPro } from "./views/pro";
import { viewSearch } from "./views/search";
import { viewSettings } from "./views/settings";
import { viewWelcome } from "./views/welcome";
import { each, nav, onBoot, routes, sidebar } from "./hooks";
import "./features/trust";
import "./features/reading";
import "./features/organise";
import "./features/prompts";
import "./features/sync";
import "./features/history";

// the name lives in lib/brand.ts (still Akhil's pick); the static page shows it from there
document.title = BRAND.name;
for (const el of document.querySelectorAll("[data-brand]")) el.textContent = BRAND.name;
for (const el of document.querySelectorAll("[data-brand-label]")) el.setAttribute("aria-label", `${BRAND.name} home`);

let searchTimer = 0;
// ---------- navigation (hash routes) + persistent nav (UX pattern 4)
function route(): { name: string; arg: string } {
  const [name = "search", ...rest] = location.hash.slice(1).split("/");
  return { name: decodeURIComponent(name) || "search", arg: rest.join("/") };   // arg keeps its own encoding (#chat/<id>/<message>)
}
function setNav(name: string) {
  for (const a of document.querySelectorAll<HTMLAnchorElement>("[data-nav]")) a.toggleAttribute("aria-current", a.dataset.nav === name || (name === "chat" && a.dataset.nav === "chats"));
  for (const a of document.querySelectorAll<HTMLAnchorElement>("[data-nav][aria-current]")) a.setAttribute("aria-current", "page");
}
async function render() {
  const { name, arg } = route();
  if (!settings.consent && !["welcome", "settings", "trust"].includes(name)) { location.hash = "#welcome"; return; }   // privacy is readable before the yes
  setNav(name);
  main.replaceChildren();
  if (!ready && name !== "welcome") { main.append(h("div", { class: "stack", "aria-busy": "true" }, h("div", { class: "skel" }), h("div", { class: "skel" }), h("div", { class: "skel" }))); }
  if (!ready) await reload();
  main.replaceChildren();
  const views: Record<string, () => void | Promise<void>> = {
    welcome: viewWelcome, search: viewSearch, chats: () => viewChats(arg), chat: () => viewChat(arg), starred: viewStarred,
    snippets: viewSnippets, prompts: viewPrompts, import: viewImport, settings: viewSettings,
  };
  if (PAYMENTS_ON) views.pro = viewPro;   // while everything is free there is no price page (an old #pro link lands on Search)
  for (const [k, fn] of Object.entries(routes)) views[k] ??= () => fn(arg);
  await (views[name] ?? viewSearch)();
  if (name !== "search") main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}


// ---------- theme, keyboard, boot
document.getElementById("searchForm")!.addEventListener("submit", (e) => { e.preventDefault(); if (location.hash === "#search") render(); else location.hash = "#search"; });
qInput.addEventListener("input", () => {   // debounced; only jumps to results while the person is still in the search box
  clearTimeout(searchTimer);
  searchTimer = window.setTimeout(() => { if (route().name === "search") render(); else if (document.activeElement === qInput) location.hash = "#search"; }, 250);
});
document.addEventListener("keydown", (e) => {
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName) || (e.target as HTMLElement).isContentEditable;
  if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !typing)) { e.preventDefault(); qInput.focus(); qInput.select(); }
  else if (e.key === "?" && !typing) (document.getElementById("help") as HTMLDialogElement).showModal();
  else if (e.key === "Escape" && document.activeElement === qInput && qInput.value) { qInput.value = ""; render(); }
});
window.addEventListener("hashchange", () => { clearToasts(); if (route().name !== "search") clearTimeout(searchTimer); void render(); });   // a result clicked mid-typing stays open
window.addEventListener("unhandledrejection", () => toast("Something went wrong. Your vault is safe. Try again.", { bad: true }));
// a save elsewhere (another tab, the side panel, auto-save) sends a note; only those chats are refreshed (lib/changes.ts)
browser.storage.onChanged.addListener((c, area) => {
  if (area !== "local") return;
  const note = readChange(c, area);
  if (note) void onSaved(note.all ? null : note.ids);
  if (Object.keys(c).some((k) => k in DEFAULTS)) void getSettings().then(useSettings);
});
async function onSaved(ids: string[] | null) {
  if (ids) await refreshChats(ids); else await reload();
  const { name, arg } = route();
  if (name === "search" || name === "chats") void render();
  else if (name === "chat") {
    const open = decodeURIComponent(arg.split("/")[0] ?? "");
    if (!ids || ids.includes(open)) toast("This chat was just saved again.", { action: { label: "Show", run: () => void render() } });
  }
}

(async () => {
  await loadSettings();
  applyTheme();
  const params = new URLSearchParams(location.search);
  if (params.get("q")) { qInput.value = params.get("q")!; }
  await render();
  // daily Pro check (refunds end Pro); only when payments are on and a payment was restored
  if (settings.pro && needsCheck(settings.pro)) await updateSettings({ pro: await recheck(settings.pro) });
})();


// feature links in the side bar (before Settings) and feature blocks under the folders
const settingsLink = document.querySelector('[data-nav="settings"]');
for (const n of nav) settingsLink?.before(h("a", { href: `#${n.id}`, "data-nav": n.id }, icon(n.icon), h("span", {}, n.label)));
if (PAYMENTS_ON) settingsLink?.after(h("a", { href: "#pro", "data-nav": "pro", class: "pro-link" }, icon('<path d="m3 8 5 4 4-7 4 7 5-4-2 11H5z"/>'), h("span", {}, "Passes")));
// phone: the bottom bar keeps four places and a More button that opens the rest as a sheet
const side = document.querySelector<HTMLElement>(".side");
const more = h("button", { type: "button", class: "more-btn", "aria-expanded": "false", "aria-label": "More places" }, icon('<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>'), h("span", {}, "More"));
const closeMore = () => { side?.classList.remove("open"); more.setAttribute("aria-expanded", "false"); };
more.addEventListener("click", () => { const open = !side?.classList.contains("open"); side?.classList.toggle("open", open); more.setAttribute("aria-expanded", String(open)); });
window.addEventListener("hashchange", closeMore);
side?.addEventListener("click", (e) => { if ((e.target as Element | null)?.closest("a")) closeMore(); });   // also when the place tapped is the one already open
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeMore(); });
(document.querySelector('[data-nav="pro"]') ?? settingsLink)?.after(more);
const sideExtra = h("div", { class: "side-extra", id: "sideExtra" });
document.getElementById("folders")?.after(sideExtra);
onReload(renderFolders);
onReload(() => void updatePlaces());
window.addEventListener("hashchange", () => void updatePlaces());
document.addEventListener("cv:sidebar", () => void updatePlaces());
const drawSide = () => { void each(sidebar).then((n) => sideExtra.replaceChildren(...n)); };
onReload(drawSide);
document.addEventListener("cv:sidebar", drawSide);   // a feature asks for the side bar to be redrawn
onReload(() => { for (const fn of onBoot.splice(0)) void Promise.resolve(fn()).catch((e) => console.warn(e)); });
setRender(render);
