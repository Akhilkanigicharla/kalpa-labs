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
import { importFile } from "../../../lib/import-files";
const MAX_FILE = 300 * 1024 * 1024;
import { allowAndScan, hasHistory, scanHistory, stopHistory } from "../features/history";

// ---------- import and backup
export async function exportZip(all: Chat[]) {
  const list = all.filter((c) => !c.sealed);   // chats in a locked folder never leave the vault as plain files
  if (!isPro()) { toast("Exporting many chats at once is part of Pro. One chat at a time is free, from the chat itself."); location.hash = "#pro"; return; }
  const mask = (await kvGet<{ mask?: boolean }>("trust.settings"))?.mask === true;
  download(`${BRAND.name} ${today()}.zip`, vaultZip(mask ? list.map((c) => maskChat(c).chat) : list, folders) as BlobPart, "application/zip");
}
/** Where each site lets its users download their own chats (checked 23 Dec 2026, CLAIMS-AUDIT.md). */
const EXPORTS: { site: string; href: string; how: string }[] = [
  { site: "ChatGPT", href: "https://chatgpt.com/#settings/DataControls", how: "Data controls › Export data. The link comes by email; open it while signed in, within 24 hours." },
  { site: "Claude", href: "https://claude.ai/settings/data-privacy-controls", how: "Privacy › Export data, on a computer. The emailed link lasts 24 hours and may work only once." },
  { site: "Gemini", href: "https://takeout.google.com/", how: "Google Takeout: Deselect all, tick My Activity, keep only Gemini Apps. HTML or JSON both work." },
  { site: "DeepSeek", href: "https://chat.deepseek.com/", how: "Settings › Data › Export data." },
  { site: "Grok", href: "https://accounts.x.ai/data", how: "Download account data." },
  { site: "Perplexity", href: "https://www.perplexity.ai/account/details", how: "Export my data. The link comes by email." },
  { site: "Copilot", href: "https://account.microsoft.com/privacy/copilot", how: "Export all activity history. A CSV file downloads straight away." },
];
const ACCEPT = ".json,.zip,.csv,.html,application/json,application/zip,text/csv,text/html";

function historyCard(): HTMLElement {
  const out = h("div", { class: "stack", "aria-live": "polite", id: "historyOut" });
  const card = h("section", { class: "card stack", id: "historyCard" },
    h("h2", {}, "Find every chat you've opened"),
    h("p", {}, "Lists the AI chats you've opened in this browser, each with its title and a link back to it. It reads only your browser's own history (addresses and tab titles), never the chats themselves, and nothing leaves this computer."),
    h("p", { class: "small muted" }, "Chrome keeps about 90 days of history; chats found here stay in your vault after that. Gemini and Copilot don't show a chat's name in the tab, so theirs are named by date until you bring in their export. Chrome will ask you to allow reading your history."),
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

export function viewImport() {
  const input = h("input", { type: "file", accept: ACCEPT, multiple: true, id: "files" }) as HTMLInputElement;
  const out = h("div", { class: "stack", "aria-live": "polite", id: "importOut" });
  const take = async (files: File[]) => {
    if (!files.length) return;
    out.replaceChildren(h("div", { class: "skel" }));
    let saved = 0, newOnes = 0, skipped = 0;
    const formats = new Set<string>();
    const errors: string[] = [];
    const hints = new Set<string>();
    for (const f of files) {
      if (f.size > MAX_FILE) { errors.push(`${f.name}: bigger than 300 MB. Unzip it and choose the conversations file inside.`); continue; }
      try {
        const r = importFile(f.name, new Uint8Array(await f.arrayBuffer()));
        if (r.format !== "unknown") formats.add(r.format);
        skipped += r.skipped;
        for (const x of r.hints) hints.add(x);
        for (const c of r.chats) { const s = await db.saveChat(c, "import"); saved++; if (s.created) newOnes++; }
        if (!r.chats.length && !r.hints.length) errors.push(`${f.name}: no chats found. Choose the export file from ChatGPT, Claude, Gemini (Takeout), DeepSeek, Grok, Perplexity or Copilot.`);
      } catch { errors.push(`${f.name}: couldn't be read. Is it the export file, not damaged?`); }
    }
    await reload();
    out.replaceChildren(
      saved ? h("p", { class: "notice" }, `Imported ${plural(saved, "chat")} (${newOnes} new, ${saved - newOnes} updated) from ${[...formats].join(", ")}. Each one links back to the chat on its site.`, skipped ? ` ${plural(skipped, "file")} inside were skipped.` : "") : "",
      hints.has("claude-manifest") ? h("p", { class: "notice" }, "That file is Claude's list of download links, not your chats. Open the email from Claude, download each file it lists while signed in to Claude, then choose those files here.") : "",
      ...errors.map((e) => h("p", { class: "field-error" }, e)),
      saved ? h("a", { class: "btn primary", href: "#search" }, "Search them now") : "",
    );
  };
  input.addEventListener("change", async () => { await take([...(input.files ?? [])]); input.value = ""; });
  // Opens the file chooser in the Downloads folder, where the export usually lands; older browsers get the plain chooser.
  const choose = async () => {
    const pick = (window as unknown as { showOpenFilePicker?: (o: unknown) => Promise<{ getFile(): Promise<File> }[]> }).showOpenFilePicker;
    if (!pick) { input.click(); return; }
    try { await take(await Promise.all((await pick({ multiple: true, startIn: "downloads", excludeAcceptAllOption: false })).map((x) => x.getFile()))); }
    catch (e) { if ((e as Error)?.name !== "AbortError") input.click(); }
  };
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
    historyCard(),
    h("section", { class: "card stack", style: "margin-top:16px" },
      h("h2", {}, "Bring in every chat, with its words"),
      h("p", {}, "Each AI site lets you download your own chats. Download yours, then choose the file here (zip, json, csv or html; several at once is fine). Every chat links back to where it lives. Nothing is uploaded anywhere."),
      h("ul", { class: "small exports" }, ...EXPORTS.map((x) => h("li", {}, h("a", { href: x.href, target: "_blank", rel: "noopener noreferrer" }, x.site), `: ${x.how}`))),
      h("button", { class: "btn primary", type: "button", onclick: choose }, "Choose export files"), input,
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

