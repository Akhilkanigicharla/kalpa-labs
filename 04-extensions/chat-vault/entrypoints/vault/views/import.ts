// import screen of the vault.
import { BRAND } from "../../../lib/brand";
import * as db from "../../../lib/db";
import { kvGet } from "../../../lib/db";
import { maskChat } from "../../../lib/pii";
import type { Chat, } from "../../../lib/model";
import { chats, folders, isPro, reload, } from "../state";
import { download, h, plural, put, safely, toast, today } from "../ui";
import { lock, passOk, unlock as unlockFile } from "../../../lib/crypto";
import { vaultZip } from "../../../lib/export";
import { importFile, MAX_FILE } from "../../../lib/importers";

// ---------- import and backup
export async function exportZip(all: Chat[]) {
  const list = all.filter((c) => !c.sealed);   // chats in a locked folder never leave the vault as plain files
  if (!isPro()) { toast("Exporting many chats at once is part of Pro. One chat at a time is free, from the chat itself."); location.hash = "#pro"; return; }
  const mask = (await kvGet<{ mask?: boolean }>("trust.settings"))?.mask === true;
  download(`${BRAND.name} ${today()}.zip`, vaultZip(mask ? list.map((c) => maskChat(c).chat) : list, folders) as BlobPart, "application/zip");
}
export function viewImport() {
  const input = h("input", { type: "file", accept: ".json,.zip,application/json,application/zip", multiple: true, id: "files" }) as HTMLInputElement;
  const out = h("div", { class: "stack", "aria-live": "polite" });
  input.addEventListener("change", async () => {
    const files = [...(input.files ?? [])];
    if (!files.length) return;
    out.replaceChildren(h("div", { class: "skel" }));
    let saved = 0, newOnes = 0, skipped = 0;
    const formats = new Set<string>();
    const errors: string[] = [];
    for (const f of files) {
      if (f.size > MAX_FILE) { errors.push(`${f.name}: bigger than 300 MB. Unzip it and choose the conversations file inside.`); continue; }
      try {
        const r = importFile(f.name, new Uint8Array(await f.arrayBuffer()));
        if (r.format !== "unknown") formats.add(r.format);
        skipped += r.skipped;
        for (const c of r.chats) { const s = await db.saveChat(c, "import"); saved++; if (s.created) newOnes++; }
        if (!r.chats.length) errors.push(`${f.name}: no chats found. Choose the export file from ChatGPT, Claude, Gemini (Takeout), DeepSeek, Grok or Perplexity.`);
      } catch { errors.push(`${f.name}: couldn't be read. Is it the export file, not damaged?`); }
    }
    await reload();
    out.replaceChildren(
      saved ? h("p", { class: "notice" }, `Imported ${plural(saved, "chat")} (${newOnes} new, ${saved - newOnes} updated) from ${[...formats].join(", ")}.`, skipped ? ` ${plural(skipped, "file")} inside were skipped.` : "") : "",
      ...errors.map((e) => h("p", { class: "field-error" }, e)),
      saved ? h("a", { class: "btn primary", href: "#search" }, "Search them now") : "",
    );
    input.value = "";
  });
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
    h("h1", {}, "Import and backup"),
    h("section", { class: "card stack" },
      h("h2", {}, "Bring in your whole history"),
      h("p", {}, "Each AI site lets you download your own chats. Download yours, then choose the file here (zip or json; several at once is fine). Nothing is uploaded anywhere."),
      h("ul", { class: "small" },
        h("li", {}, "ChatGPT: Settings › Data controls › Export data (link by email)."),
        h("li", {}, "Claude: Settings › Privacy › Export data."),
        h("li", {}, "Gemini: Google Takeout › My Activity › Gemini Apps, JSON format."),
        h("li", {}, "DeepSeek: Settings › Data › Export. Grok: accounts.x.ai › Data. Perplexity: Settings › Account › Export (beta)."),
      ),
      h("label", { class: "btn primary", for: "files" }, "Choose export files"), input,
      out,
    ),
    h("section", { class: "card stack", style: "margin-top:16px" },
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
  input.hidden = true; restoreIn.hidden = true;
}

