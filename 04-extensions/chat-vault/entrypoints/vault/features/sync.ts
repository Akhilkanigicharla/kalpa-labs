// Features 8 (Obsidian live sync), 9 (summaries and better titles), 11 (encrypted Google Drive backup).
import "../../../assets/f-sync.css";
import { nav, onBoot, routes } from "../hooks";
import { onReload } from "../state";
import { h, put } from "../ui";
import { obsidianSection, scheduleAutoSync } from "../views/sync-obsidian";

nav.push({ id: "sync", label: "Obsidian sync", icon: '<path d="M4 12a8 8 0 0 1 14-5.3L20 9"/><path d="M20 4v5h-5"/><path d="M20 12a8 8 0 0 1-14 5.3L4 15"/><path d="M4 20v-5h5"/>' });
export const syncSections: Array<() => Promise<HTMLElement | null>> = [obsidianSection];
routes.sync = async () => {
  put(h("h1", {}, "Obsidian sync"), h("p", { class: "muted" }, "Keep your chats as notes in your own Obsidian folder, updated as you save. For a backup file, use Import \u2192 Locked backup."));
  for (const s of syncSections) { const el = await s().catch(() => null); if (el) put(el); }
};
onBoot.push(() => { onReload(scheduleAutoSync); scheduleAutoSync(); });

// ---------- feature 9: a better title (free). Summaries need Chrome's built-in model (about 2 GB, on few computers), so
// they are not offered in the interface; lib/summary.ts keeps the code for later.
import * as db from "../../../lib/db";
import { autoTitle, needsTitle } from "../../../lib/summary";
import { chatTop } from "../hooks";
import { reload, render } from "../state";
import { plural, toast } from "../ui";

chatTop.push((c) => {
  if (c.sealed || !needsTitle(c)) return null;
  const t = autoTitle(c);
  return h("p", { class: "small title-tip" }, "Suggested title: ", h("strong", {}, t), " ",
    h("button", { class: "btn small", type: "button", onclick: async () => { await db.updateChat(c.id, { title: t }); await reload(); void render(); toast("Renamed."); } }, "Use it"));
});

// ---------- feature 11: encrypted backup to your own Google Drive. Hidden until Kalpa Labs adds its Google client ID
// (lib/drive.ts driveReady); until then the locked backup file on the Import screen is the backup.
import { driveReady, listBackups, restore, signIn, upload } from "../../../lib/drive";
import { passOk } from "../../../lib/crypto";
syncSections.push(async () => {
  if (!driveReady()) return null;
  const sec = h("section", { class: "card stack" }, h("h2", {}, "Encrypted backup to your Google Drive"),
    h("p", { class: "small" }, "Your whole vault, locked with a passphrase on this computer before it leaves, stored in a hidden folder in your own Google Drive. We can't open it, and neither can Google. The newest 3 backups are kept."));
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
