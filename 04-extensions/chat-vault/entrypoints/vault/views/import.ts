// The import screen: a guide to each AI's official export (views/import-wizard.ts), one drop zone for every file
// (views/import-drop.ts), the browser-history link list, and backups.
import "../../../assets/import.css";
import { BRAND } from "../../../lib/brand";
import * as db from "../../../lib/db";
import { kvGet } from "../../../lib/db";
import { maskChat } from "../../../lib/pii";
import type { Chat } from "../../../lib/model";
import { chats, folders, isPro, reload } from "../state";
import { download, h, plural, put, safely, toast, today } from "../ui";
import { lock, passOk, unlock as unlockFile } from "../../../lib/crypto";
import { vaultZip } from "../../../lib/export";
import { allowAndScan, hasHistory, scanHistory, stopHistory } from "../features/history";
import { dropZone } from "./import-drop";
import { wizard } from "./import-wizard";

// ---------- import and backup
export async function exportZip(all: Chat[]) {
  const list = all.filter((c) => !c.sealed);   // chats in a locked folder never leave the vault as plain files
  if (!isPro()) { toast("Exporting many chats at once is part of Pro. One chat at a time is free, from the chat itself."); location.hash = "#pro"; return; }
  const mask = (await kvGet<{ mask?: boolean }>("trust.settings"))?.mask === true;
  download(`${BRAND.name} ${today()}.zip`, vaultZip(mask ? list.map((c) => maskChat(c).chat) : list, folders) as BlobPart, "application/zip");
}
function historyCard(): HTMLElement {
  const out = h("div", { class: "stack", "aria-live": "polite", id: "historyOut" });
  const card = h("section", { class: "card stack", id: "historyCard" },
    h("h2", {}, "Find chats you've opened in this browser"),
    h("p", {}, h("strong", {}, "Titles and links only, not the words. "), "While your exports are on their way, this lists the AI chats you've opened in this browser, each with a link straight back to it. It reads only your browser's history (addresses and tab titles), never the chats, and nothing leaves this computer."),
    h("p", { class: "small muted" }, "Chrome keeps about 90 days of history; links found here stay in your vault after that. Gemini and Copilot don't show a chat's name in the tab, so theirs are named by date until their export arrives. To keep a chat's words now, open it and press Save. Chrome will ask you to allow reading your history."),
    out,
  );
  const draw = async () => {
    const on = await hasHistory();
    const n = chats.filter((c) => c.source === "history" && !c.messages.length).length;
    out.replaceChildren(
      on ? h("p", { class: "notice" }, `${plural(n, "chat")} from your history are in the vault as links.`) : "",
      h("div", { class: "row" },
        h("button", { class: on ? "btn" : "btn primary", type: "button", id: "historyFind", onclick: async () => {
          const r = on ? await scanHistory().then(async (x) => { await reload(); return x; }) : await allowAndScan();
          if (!r) { toast("Chrome didn't allow it, so nothing was read."); return; }
          toast(`Found ${plural(r.found, "chat")} in your history (${r.added} new).`);
          await draw();
        } }, on ? "Look again" : "Find chats I've opened"),
        on ? h("button", { class: "btn", type: "button", id: "historyStop", onclick: async () => {
          if (!window.confirm("Remove the chats that came only from your history, and stop reading it? Chats you saved or imported stay.")) return;
          toast(`Removed ${plural(await stopHistory(), "link")}. Your history isn't read any more.`);
          await draw();
        } }, "Stop and remove these links") : "",
      ),
    );
  };
  void draw();
  return card;
}

export async function viewImport() {
  const steps = await wizard();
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
  put(
    h("h1", {}, "Bring in your chat history"),
    h("p", { class: "muted imp-lead" }, "Every AI lets you download your own chats. Ask each one for its file, then drop the files here: every chat comes in with its words and a link back to where it lives. Everything stays on this computer."),
    h("div", { class: "imp-flow stack" }, steps, dropZone()),
    historyCard(),
    h("section", { class: "card stack imp-backup" },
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
      h("label", { class: "btn", for: "restoreFile" }, "Restore from a backup file"), restoreIn,
    ),
  );
  restoreIn.hidden = true;
}

