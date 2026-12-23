// Backup and restore (Settings): a backup file of the whole vault, an Obsidian zip, a passphrase-locked backup, and
// restore from any of them. Restoring never removes what is already in the vault.
import { BRAND } from "../../../lib/brand";
import * as db from "../../../lib/db";
import { kvGet } from "../../../lib/db";
import { maskChat } from "../../../lib/pii";
import type { Chat } from "../../../lib/model";
import { chats, folders, isPro, reload } from "../state";
import { download, h, plural, safely, toast, today } from "../ui";
import { lock, passOk, unlock as unlockFile } from "../../../lib/crypto";
import { vaultZip } from "../../../lib/export";

export async function exportZip(all: Chat[]) {
  const list = all.filter((c) => !c.sealed);   // chats in a locked folder never leave the vault as plain files
  if (!isPro()) { toast("Exporting many chats at once is part of Pro. One chat at a time is free, from the chat itself."); location.hash = "#pro"; return; }
  const mask = (await kvGet<{ mask?: boolean }>("trust.settings"))?.mask === true;
  download(`${BRAND.name} ${today()}.zip`, vaultZip(mask ? list.map((c) => maskChat(c).chat) : list, folders) as BlobPart, "application/zip");
}
/** The Backup card (Settings). */
export function backupSection(): HTMLElement {
  const pass = h("input", { type: "password", autocomplete: "new-password", placeholder: "Passphrase, 10+ characters", "aria-label": "Backup passphrase" }) as HTMLInputElement;
  const passErr = h("p", { class: "field-error", hidden: true });
  pass.addEventListener("blur", () => { passErr.hidden = !pass.value || passOk(pass.value); passErr.textContent = "Use at least 10 characters: a short sentence is easy to remember and hard to guess."; });   // validate on blur (UX pattern 9)
  const restoreIn = h("input", { type: "file", accept: ".json", id: "restoreFile" }) as HTMLInputElement;
  restoreIn.addEventListener("change", async () => {
    const f = restoreIn.files?.[0];
    if (!f) return;
    await safely("restore that backup", async () => {
      let data = JSON.parse(await f.text());
      if (data?.kind === "ai-chat-vault-locked") {
        const p = window.prompt("This backup is locked. Type its passphrase:") ?? "";
        try { data = JSON.parse(await unlockFile(data, p)); } catch { toast("Wrong passphrase, or the file was changed. Nothing was restored.", { bad: true }); return; }
      }
      const r = await db.restoreDump(data);
      await reload();
      toast(`Restored ${plural(r.chats, "chat")}. Nothing you already had was removed.`);
    });
    restoreIn.value = "";
  });
  const card =
    h("section", { class: "card stack imp-backup", id: "backup" },
      h("h2", {}, "Backup"),
      h("p", {}, "A backup file of your whole vault: chats, folders, stars and prompts. Keep it somewhere safe; restoring never removes what you already have."),
      h("div", { class: "row" },
        h("button", { class: "btn", type: "button", onclick: async () => download(`${BRAND.name} backup ${today()}.json`, JSON.stringify(await db.dump()), "application/json") }, "Download backup"),
        h("button", { class: "btn", type: "button", onclick: () => exportZip(chats) }, "Export all for Obsidian (zip)", isPro() ? null : h("span", { class: "lock" }, "Pro")),
      ),
      h("h3", {}, "Locked backup ", isPro() ? null : h("span", { class: "lock" }, "Pro")),
      h("p", { class: "small muted" }, "Locked with your own passphrase (AES-256). Nobody can open it without the passphrase, not even Kalpa Labs, so keep the passphrase somewhere safe."),
      h("div", { class: "row" }, pass, h("button", { class: "btn", type: "button", onclick: async () => {
        if (!isPro()) { location.hash = "#pro"; return; }
        if (!passOk(pass.value)) { passErr.hidden = false; pass.focus(); return; }
        await safely("make the locked backup", async () => download(`${BRAND.name} locked ${today()}.json`, JSON.stringify(await lock(JSON.stringify(await db.dump()), pass.value)), "application/json"));
        pass.value = "";
      } }, "Download locked backup")), passErr,
      h("button", { class: "btn", type: "button", onclick: () => restoreIn.click() }, "Restore from a backup file"), restoreIn,
    );
  restoreIn.hidden = true;
  return card;
}
