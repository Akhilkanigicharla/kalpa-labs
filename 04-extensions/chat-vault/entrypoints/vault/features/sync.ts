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

// ---------- feature 11: encrypted backup to your own Google Drive (Pro; on once Kalpa Labs adds its Google client ID)
import { driveReady, listBackups, restore, signIn, upload } from "../../../lib/drive";
import { passOk } from "../../../lib/crypto";
syncSections.push(async () => {
  const sec = h("section", { class: "card stack" }, h("h2", {}, "Encrypted backup to your Google Drive"),
    h("p", { class: "small" }, "Your whole vault, locked with a passphrase on this computer before it leaves, stored in a hidden folder in your own Google Drive. We can't open it, and neither can Google. The newest 3 backups are kept."));
  if (!driveReady()) { sec.append(h("p", { class: "small muted" }, "Coming soon. Until then, Import & backup has a locked backup file you can keep anywhere."), h("a", { class: "btn small", href: "#import" }, "Make a backup file")); return sec; }
  if (!isPro()) { sec.append(h("div", { class: "pro-note" }, h("p", { class: "small" }, "Drive backup is part of Pro."), h("a", { class: "btn small", href: "#pro" }, "See Pro"))); return sec; }
  const pass = h("input", { type: "password", autocomplete: "new-password", placeholder: "Backup passphrase (10+ characters)", "aria-label": "Backup passphrase" }) as HTMLInputElement;
  const msg = h("p", { class: "small", "aria-live": "polite" });
  const list = h("ul", { class: "small" });
  let token = "";
  const need = async () => { if (!token) token = await signIn(); return token; };
  const fail = (e: unknown) => { const m = (e as Error).message; msg.textContent = m === "not-allowed" ? "Chrome needs your OK to reach Google Drive." : m === "wrong-pass" ? "That passphrase doesn't open this backup." : "Couldn't reach Google Drive. Nothing was changed. Try again."; };
  const back = h("button", { class: "btn primary small", type: "button" }, "Back up now");
  back.addEventListener("click", async () => {
    if (!passOk(pass.value)) { msg.textContent = "Use a passphrase of at least 10 characters, and keep it somewhere safe: we can't recover it."; return; }
    back.disabled = true; msg.textContent = "Locking and uploading…";
    try { const r = await upload(await need(), pass.value); await db.kvSet("sync.drive.last", Date.now()); msg.textContent = `Backed up. ${r.pruned ? `Removed ${plural(r.pruned, "older backup")}.` : ""}`; }
    catch (e) { fail(e); } finally { back.disabled = false; }
  });
  const show = h("button", { class: "btn small", type: "button" }, "Show my backups");
  show.addEventListener("click", async () => {
    try {
      const files = await listBackups(await need());
      list.replaceChildren(...(files.length ? files.map((f) => h("li", {}, `${new Date(f.createdTime).toLocaleString()} `, h("button", { class: "btn small", type: "button", onclick: async () => {
        if (!passOk(pass.value)) { msg.textContent = "Type the passphrase this backup was made with."; return; }
        try { const r = await restore(await need(), f.id, pass.value); await reload(); msg.textContent = `Restored ${plural(r.chats, "chat")}. Nothing already here was removed.`; } catch (e) { fail(e); }
      } }, "Restore"))) : [h("li", {}, "No backups yet.")]));
    } catch (e) { fail(e); }
  });
  const last = await db.kvGet<number>("sync.drive.last");
  sec.append(pass, h("div", { class: "row" }, back, show), msg, list, h("p", { class: "small muted" }, last ? `Last backup ${new Date(last).toLocaleString()}.` : "No backup yet."));
  return sec;
});
