// Features 8 (Obsidian live sync), 9 (summaries and better titles), 11 (encrypted Google Drive backup).
import "../../../assets/f-sync.css";
import { nav, onBoot, routes } from "../hooks";
import { onReload } from "../state";
import { h, put } from "../ui";
import { obsidianSection, scheduleAutoSync } from "../views/sync-obsidian";

nav.push({ id: "sync", label: "Sync & backup", icon: '<path d="M4 12a8 8 0 0 1 14-5.3L20 9"/><path d="M20 4v5h-5"/><path d="M20 12a8 8 0 0 1-14 5.3L4 15"/><path d="M4 20v-5h5"/>', pro: true });
export const syncSections: Array<() => Promise<HTMLElement | null>> = [obsidianSection];
routes.sync = async () => {
  put(h("h1", {}, "Sync & backup"), h("p", { class: "muted" }, "Keep your chats as notes in Obsidian, and keep a backup only you can open."));
  for (const s of syncSections) { const el = await s().catch(() => null); if (el) put(el); }
};
onBoot.push(() => { onReload(scheduleAutoSync); scheduleAutoSync(); });

// ---------- feature 9: a better title (free) and a short summary (Pro) at the top of each chat
import * as db from "../../../lib/db";
import { autoTitle, builtInStatus, needsTitle, storeSummary, summarise } from "../../../lib/summary";
import { chatTop, settingsSections } from "../hooks";
import { chats, isPro, reload, render } from "../state";
import { plural, toast } from "../ui";

chatTop.push((c) => {
  if (c.sealed) return null;
  const box = h("section", { class: "card sum-card" });
  if (needsTitle(c)) {
    const t = autoTitle(c);
    box.append(h("p", { class: "small" }, "Suggested title: ", h("strong", {}, t), " ",
      h("button", { class: "btn small", type: "button", onclick: async () => { await db.updateChat(c.id, { title: t }); await reload(); void render(); toast("Renamed."); } }, "Use it")));
  }
  const out = h("p", { class: "sum-text", "aria-live": "polite" }, c.summary ?? "");
  const btn = h("button", { class: "btn small", type: "button" }, c.summary ? "Redo summary" : "Summarise");
  btn.addEventListener("click", async () => {
    if (!isPro()) { toast("Summaries are part of Pro."); location.hash = "#pro"; return; }
    btn.disabled = true; out.textContent = "Summarising on this computer…";
    const r = await summarise(c, (p) => { out.textContent = `Chrome is downloading its built-in AI once (${Math.round(p * 100)}%)…`; });
    if (!r.text) { out.textContent = "This chat is too short to summarise."; btn.disabled = false; return; }
    await storeSummary(c.id, r.text); await reload(); out.textContent = r.text; btn.disabled = false; btn.textContent = "Redo summary";
  });
  if (c.messages.length >= 4 || c.summary) box.append(h("div", { class: "row", style: "justify-content:space-between" }, h("h2", { class: "sum-h" }, "Summary"), btn), out);
  return box.childNodes.length ? box : null;
});

settingsSections.push(async () => {
  const st = await builtInStatus();
  const todo = () => chats.filter((c) => !c.summary && !c.sealed && c.messages.length >= 4);
  const info = h("p", { class: "small", "aria-live": "polite" }, `${plural(todo().length, "chat")} without a summary.`);
  let stop = false;
  const go = h("button", { class: "btn small", type: "button" }, "Summarise all");
  const halt = h("button", { class: "btn small", type: "button", hidden: true, onclick: () => { stop = true; } }, "Stop");
  go.addEventListener("click", async () => {
    if (!isPro()) { toast("Summaries are part of Pro."); location.hash = "#pro"; return; }
    const list = todo(); stop = false; go.disabled = true; halt.hidden = false;
    let n = 0;
    for (const c of list) {
      if (stop) break;
      const r = await summarise(c).catch(() => null);
      if (r?.text) await storeSummary(c.id, r.text);
      info.textContent = `Summarised ${++n} of ${list.length}…`;
    }
    await reload(); go.disabled = false; halt.hidden = true; info.textContent = stop ? `Stopped after ${plural(n, "chat")}. Start again any time; done ones are skipped.` : `Done: ${plural(n, "chat")} summarised.`;
  });
  return h("section", { class: "card stack" }, h("h2", {}, "Summaries"),
    h("p", { class: "small muted" }, st === "unavailable"
      ? "Chrome's built-in AI isn't available on this computer, so summaries pick the chat's key sentences instead. Both run on this computer."
      : st === "available" ? "Uses Chrome's built-in AI, on this computer. Nothing is sent anywhere."
      : "Uses Chrome's built-in AI. The first time, Chrome downloads it once (about 2 GB, done by Chrome, not by us)."),
    info, h("div", { class: "row" }, go, halt));
});
