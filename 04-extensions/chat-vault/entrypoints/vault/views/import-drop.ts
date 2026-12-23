// The drop zone, always on top of the import screen: any mix of zip, tgz, json, html and csv from any AI. Each file is read
// piece by piece (lib/import-files.ts) with a progress bar, then every chat is saved without doubles (lib/import-save.ts).
// The answer is one compact card ("3 files · 1,240 chats · 12 new · 0 duplicates", the AIs found); each file's own line
// (chats found, what was passed over, a fixable sentence for a wrong file) is folded under it, and opened by itself when
// a file needs the person's attention.
import type { Imported } from "../../../lib/import-base";
import { type FileReport, type Hint, importSource } from "../../../lib/import-files";
import { saveBatch, summaryLine } from "../../../lib/import-save";
import { markImported } from "../../../lib/import-wizard";
import { fromBlob } from "../../../lib/zip-stream";
import { reload } from "../state";
import { h, plural, siteBadge } from "../ui";
import { wizardChanged, wizardState } from "./import-wizard";

export const ACCEPT = ".zip,.tgz,.gz,.json,.csv,.html,.htm,application/zip,application/gzip,application/json,text/csv,text/html";

/** One plain sentence per hint: what the file is, and what to do instead. */
export const HINTS: Record<Hint, string> = {
  "claude-manifest": "This is Claude's list of download links, not your chats. Open the email from Claude, download each file it lists while signed in to Claude, then drop those files here.",
  "archive-browser": "This is just Google's index page (archive_browser.html). Drop the other zip from the same Takeout email: the bigger one holds your chats.",
  "account-file": "This is an account file (like user.json), not your chats. Drop the whole export zip instead.",
  "chatgpt-viewer": "This is ChatGPT's viewer page (chat.html), not the chats themselves. Drop the whole zip instead; we read the conversations files inside.",
  "no-gemini": "This Google Takeout has no Gemini Apps activity. In Takeout, tick My Activity › Gemini Apps (Gemini steps above) and export again.",
  "media-only": "Only pictures and files in this one. Your chats are in another part of the same export: drop the other zip too.",
  encrypted: "Part of this zip is password-protected. Unzip it on your computer, then drop the conversations file.",
  damaged: "This zip looks damaged or cut short (maybe the download didn't finish). Download it again, then drop it here.",
  "too-big": "This file is too big for a browser tab to read as text. If it came as a zip, drop the zip itself: we read only the parts we need.",
  "not-export": "No chats found. Drop the export file from ChatGPT, Claude, Gemini (Takeout), DeepSeek, Grok, Perplexity or Copilot.",
  "other-google": "This is Google activity from another product (like Search), not Gemini.",
  "split-chatgpt": "ChatGPT split your chats over several files; all of them were read.",
};
const GOOD: Hint[] = ["split-chatgpt"];

function fileLine(r: FileReport): HTMLElement {
  const sites = [...new Set(r.chats.map((c) => c.site))];
  const bad = r.hints.filter((x) => !GOOD.includes(x));
  return h("li", { class: `dz-file ${r.chats.length ? "ok" : bad.length ? "bad" : ""}` },
    h("div", { class: "row" }, h("strong", { class: "dz-name" }, r.file), ...sites.map(siteBadge),
      h("span", { class: "small" }, r.chats.length ? `${plural(r.chats.length, "chat")} found` : "no chats")),
    r.media ? h("p", { class: "small muted" }, `${r.media.toLocaleString()} ${r.media === 1 ? "picture or file" : "pictures and files"} passed over (not copied; their names are kept on each message).`) : null,
    ...r.hints.map((x) => h("p", { class: GOOD.includes(x) ? "small muted" : "field-error" }, HINTS[x])),
    r.skippedFiles.length ? h("details", { class: "small" }, h("summary", {}, `${plural(r.skippedFiles.length, "file")} inside skipped`),
      h("ul", {}, ...r.skippedFiles.slice(0, 50).map((s) => h("li", {}, h("code", {}, s.name), `: ${s.why}`)))) : null,
  );
}

/** The drop zone with its hidden file input (#files) and results area (#importOut). */
export function dropZone(): HTMLElement {
  const input = h("input", { type: "file", accept: ACCEPT, multiple: true, id: "files", hidden: true }) as HTMLInputElement;
  const out = h("div", { class: "stack", "aria-live": "polite", id: "importOut" });
  const bar = h("progress", { class: "dz-bar", max: 100, value: 0, "aria-label": "Import progress" }) as HTMLProgressElement;
  const label = h("p", { class: "small muted", id: "importStep" });
  const busy = h("div", { class: "stack dz-busy", hidden: true }, label, bar);
  let running = false;

  const take = async (files: File[]) => {
    if (!files.length || running) return;
    running = true; zone.setAttribute("aria-disabled", "true"); busy.hidden = false;
    const list = h("ul", { class: "dz-files", "aria-label": "Files read" });
    const details = h("details", { class: "dz-details" }, h("summary", {}, "Each file"), list);
    out.replaceChildren(details);
    const reports: FileReport[] = [];
    const all: Imported[] = [];
    try {
      for (const [i, f] of files.entries()) {
        const step = (d: number, t: number) => { bar.value = Math.round(((i + Math.min(1, d / (t || 1))) / files.length) * 90); };
        label.textContent = `Reading ${f.name} (${i + 1} of ${files.length})…`;
        let r: FileReport;
        try { r = await importSource(f.name, fromBlob(f), step); }
        catch { r = { file: f.name, formats: [], format: "unknown", chats: [], skippedFiles: [], skipped: 0, media: 0, hints: ["damaged"] }; }
        reports.push(r); all.push(...r.chats);
        list.append(fileLine(r));
      }
      label.textContent = `Saving ${plural(all.length, "chat")}…`;
      const t = await saveBatch(all, (d, n) => { bar.value = 90 + Math.round((d / (n || 1)) * 10); });
      await reload();
      if (all.length) await wizardChanged(markImported(await wizardState(), all));
      const formats = [...new Set(reports.flatMap((r) => r.formats))];
      const sites = [...new Set(all.map((c) => c.site))];
      const n = t.added + t.updated + t.same;
      // a file that needs attention (wrong file, damaged, nothing found) opens the details by itself
      const attention = reports.some((r) => !r.chats.length || r.hints.some((x) => !GOOD.includes(x)));
      details.open = attention || !n;
      details.querySelector("summary")!.textContent = `${attention ? "Notes on " : ""}each file (${files.length})`;
      out.prepend(n
        ? h("div", { class: "notice dz-done", role: "status" },
          h("p", { class: "dz-head" }, h("strong", {}, `Imported ${plural(n, "chat")}`), formats.length ? ` from ${formats.join(", ")}` : ""),
          h("p", { class: "dz-sum" }, summaryLine(files.length, t)),
          sites.length ? h("div", { class: "row dz-sites" }, ...sites.map(siteBadge)) : null,
          h("p", { class: "small muted" }, "Each chat links back to where it lives. A newer export later updates these chats; it never doubles them."),
          h("div", { class: "row" }, h("a", { class: "btn primary tap", href: "#search" }, "Search them now"), h("a", { class: "btn tap", href: "#recent" }, "Continue where I left off")))
        : h("p", { class: "field-error", role: "alert" }, files.length === 1 ? "Nothing was imported from that file. See the note under it." : "Nothing was imported. See the notes under each file."));
    } catch (e) {
      console.error(e);
      out.prepend(h("p", { class: "field-error", role: "alert" }, "Something went wrong while saving. Your vault is safe and nothing was lost: try again, one file at a time."));
    } finally {
      running = false; zone.removeAttribute("aria-disabled"); busy.hidden = true; bar.value = 0;
    }
  };

  // The file chooser opens in Downloads, where exports usually land; browsers without that get the plain chooser.
  const choose = async () => {
    const picker = (window as unknown as { showOpenFilePicker?: (o: unknown) => Promise<{ getFile(): Promise<File> }[]> }).showOpenFilePicker;
    if (!picker) { input.click(); return; }
    try { await take(await Promise.all((await picker({ multiple: true, startIn: "downloads" })).map((x) => x.getFile()))); }
    catch (e) { if ((e as Error)?.name !== "AbortError") input.click(); }
  };
  input.addEventListener("change", async () => { await take([...(input.files ?? [])]); input.value = ""; });

  const zone = h("div", { class: "dz tap", role: "button", tabindex: 0, id: "dropZone", "aria-describedby": "dzHelp",
    onclick: () => void choose(),
    onkeydown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); void choose(); } },
    ondragover: (e: DragEvent) => { e.preventDefault(); zone.classList.add("over"); },
    ondragleave: () => zone.classList.remove("over"),
    ondrop: (e: DragEvent) => { e.preventDefault(); zone.classList.remove("over"); void take([...(e.dataTransfer?.files ?? [])]); },
  },
  h("span", { class: "dz-icon", "aria-hidden": "true" }, "⬆"),
  h("strong", {}, "Drop your export files here"),
  h("span", { class: "small muted", id: "dzHelp" }, "or press to choose. Zip, tgz, json, html or csv, from any AI, several at once. Read on this computer only; nothing is uploaded."));

  return h("section", { class: "stack dz-top", "aria-labelledby": "wzDrop" },
    h("h2", { id: "wzDrop", class: "sr" }, "Drop your export files"),
    zone, input, busy, out);
}
