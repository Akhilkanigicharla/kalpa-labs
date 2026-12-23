// "Obsidian folder" section of the Sync & backup screen (feature 8, Pro).
// The folder handle is kept in the vault's own storage; Chrome asks the person again when its permission lapses.
import { kvGet, kvSet } from "../../../lib/db";
import { DEFAULT_SUBFOLDER, dirFS, type SyncMemory, type SyncReport, syncNotes } from "../../../lib/obsidian";
import { chats, folders, isPro } from "../state";
import { day, h, plural, toast } from "../ui";

// Chrome's folder access calls that TypeScript's DOM types don't list yet (WICG File System Access).
type Perm = "granted" | "denied" | "prompt";
type DirHandle = FileSystemDirectoryHandle & {
  queryPermission(o: { mode: "readwrite" }): Promise<Perm>;
  requestPermission(o: { mode: "readwrite" }): Promise<Perm>;
};
type Picker = (o: { mode: "readwrite"; id?: string; startIn?: string }) => Promise<DirHandle>;

const K = { handle: "sync.obsidian.handle", state: "sync.obsidian.state", map: "sync.obsidian.map", settings: "sync.obsidian.settings", last: "sync.obsidian.last" };
interface ObsSettings { subfolder: string; auto: boolean }
const getOpts = async (): Promise<ObsSettings> => ({ subfolder: DEFAULT_SUBFOLDER, auto: true, ...((await kvGet<Partial<ObsSettings>>(K.settings)) ?? {}) });

export const pickerSupported = () => typeof (globalThis as { showDirectoryPicker?: unknown }).showDirectoryPicker === "function";

let running: Promise<SyncReport | null> | null = null;
/** Runs one sync. `interactive` is true when the person clicked (Chrome may then ask for folder access again). */
export function runObsidianSync(interactive: boolean): Promise<SyncReport | null> {
  running ??= (async () => {
    try {
      const handle = await kvGet<DirHandle>(K.handle);
      if (!handle || !isPro()) return null;
      let perm = await handle.queryPermission({ mode: "readwrite" });
      if (perm !== "granted" && interactive) perm = await handle.requestPermission({ mode: "readwrite" });
      if (perm !== "granted") return null;
      const mem: SyncMemory = { map: (await kvGet<SyncMemory["map"]>(K.map)) ?? {}, state: (await kvGet<SyncMemory["state"]>(K.state)) ?? {} };
      const opts = await getOpts();
      const rep = await syncNotes(chats, folders, dirFS(handle), mem, opts.subfolder);
      await kvSet(K.map, mem.map);
      await kvSet(K.state, mem.state);
      if (rep.created + rep.written + rep.moved + rep.errors.length + rep.kept.length > 0 || !(await kvGet(K.last))) await kvSet(K.last, rep);
      return rep;
    } finally { running = null; }
  })();
  return running;
}

let timer = 0;
/** After each vault reload while this page is open: a quiet sync of changed chats only, a few seconds later. */
export function scheduleAutoSync() {
  clearTimeout(timer);
  timer = window.setTimeout(async () => {
    if (!isPro() || !(await getOpts()).auto) return;
    const rep = await runObsidianSync(false).catch(() => null);
    if (rep?.kept.length) toast(`Obsidian: ${plural(rep.kept.length, "note")} had the sync markers removed, so we left ${rep.kept.length === 1 ? "it" : "them"} alone and wrote a new note. See Sync & backup.`, { ms: 9000 });
    if (rep && (rep.created || rep.written || rep.moved || rep.errors.length)) document.dispatchEvent(new CustomEvent("cv-obsidian-synced"));
  }, 3000);
}

const when = (t: number) => `${day(t)}, ${new Date(t).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })}`;
function describe(rep: SyncReport | undefined): HTMLElement {
  if (!rep) return h("p", { class: "small muted" }, "Not synced yet.");
  const bits = [
    rep.created ? `${plural(rep.created, "new note")}` : "",
    rep.written ? `${rep.written} updated` : "",
    rep.moved ? `${rep.moved} moved to match your folders` : "",
  ].filter(Boolean);
  return h("div", { class: "stack" },
    h("p", { class: "small" }, `Last sync ${when(rep.at)}: ${bits.length ? bits.join(", ") : "everything was already up to date"}.`),
    rep.kept.length ? h("div", { class: "notice small" }, h("p", {}, "You removed the sync markers from these notes, so we didn't touch them and wrote the chat to a new note instead:"), h("ul", {}, ...rep.kept.map((k) => h("li", {}, k)))) : null,
    rep.errors.length ? h("div", { class: "notice small f-sync-bad" }, h("p", {}, `${plural(rep.errors.length, "chat")} couldn't be written. Your vault is safe; we'll try again next sync.`), h("ul", {}, ...rep.errors.slice(0, 8).map((e) => h("li", {}, e)))) : null,
  );
}

export async function obsidianSection(): Promise<HTMLElement> {
  const sec = h("section", { class: "card stack f-sync", "aria-labelledby": "obsH" }, h("h2", { id: "obsH" }, "Obsidian folder"),
    h("p", { class: "small" }, "Keep every chat as a note in your Obsidian vault. New messages update the same note. Anything you write above or below the chat in that note is kept."));
  if (!isPro()) {
    sec.append(h("p", { class: "notice small" }, "Obsidian live sync is part of Pro. ", h("a", { href: "#pro" }, "See Pro"), ". Free can already download all chats as a Markdown zip from ", h("a", { href: "#import" }, "Import & export"), "."));
    return sec;
  }
  if (!pickerSupported()) {
    sec.append(h("p", { class: "notice small" }, "Folder sync needs Chrome, Edge or Brave on a Windows, Mac, Linux or ChromeOS computer. You can still download all chats as a Markdown zip from ", h("a", { href: "#import" }, "Import & export"), "."));
    return sec;
  }
  const status = h("div", { "aria-live": "polite" });
  const body = h("div", { class: "stack" });
  sec.append(body, status);
  const opts = await getOpts();
  const draw = async () => {
    const handle = await kvGet<DirHandle>(K.handle);
    status.replaceChildren(describe(await kvGet<SyncReport>(K.last)));
    if (!handle) {
      body.replaceChildren(
        h("button", { class: "btn primary", type: "button", onclick: choose }, "Choose your Obsidian vault folder"),
        h("p", { class: "small muted" }, "Chrome will ask you to allow this extension to save files in that folder. Only that folder; nothing is uploaded."));
      return;
    }
    const perm = await handle.queryPermission({ mode: "readwrite" }).catch(() => "prompt" as Perm);
    const sub = h("input", { type: "text", id: "obsSub", value: opts.subfolder, maxlength: "120", autocomplete: "off" }) as HTMLInputElement;
    sub.addEventListener("change", async () => { opts.subfolder = sub.value.trim() || DEFAULT_SUBFOLDER; sub.value = opts.subfolder; await kvSet(K.settings, opts); await kvSet(K.state, {}); await kvSet(K.map, {}); toast(`Saved. New notes go to "${opts.subfolder}". Sync now to write them there.`); });
    const auto = h("input", { type: "checkbox", checked: opts.auto }) as HTMLInputElement;
    auto.addEventListener("change", async () => { opts.auto = auto.checked; await kvSet(K.settings, opts); toast(auto.checked ? "Sync runs by itself while this page is open." : "Sync runs only when you press Sync now."); });
    const now = h("button", { class: "btn primary", type: "button" }, "Sync now");
    now.addEventListener("click", async () => {
      now.setAttribute("disabled", ""); now.textContent = "Syncing…";
      try {
        const rep = await runObsidianSync(true);
        if (!rep) toast("Chrome needs your OK to use the folder. Press Reconnect folder.", { bad: true });
        else toast(rep.errors.length ? "Sync finished with some problems. See below." : "Synced to Obsidian.");
      } catch { toast("Couldn't reach the folder. Was it moved or renamed? Choose it again.", { bad: true, ms: 7000 }); }
      finally { await draw(); }
    });
    body.replaceChildren(
      h("p", { class: "f-sync-folder" }, h("span", { class: "muted small" }, "Folder: "), h("strong", {}, handle.name), perm === "granted" ? h("span", { class: "f-sync-ok small" }, " · connected") : h("span", { class: "f-sync-warn small" }, " · needs your OK again")),
      perm === "granted" ? h("div", { class: "row" }, now, h("button", { class: "btn small", type: "button", onclick: choose }, "Change folder"))
        : h("div", { class: "row" }, h("button", { class: "btn primary", type: "button", onclick: async () => { await handle.requestPermission({ mode: "readwrite" }).catch(() => "denied"); await draw(); } }, "Reconnect folder"), h("button", { class: "btn small", type: "button", onclick: choose }, "Change folder")),
      perm !== "granted" ? h("p", { class: "small muted" }, "Chrome forgets folder access when the browser restarts. One click gives it back.") : "",
      h("div", {}, h("label", { for: "obsSub", class: "small" }, "Put the notes in this folder inside your vault"), h("div", {}, sub)),
      h("label", { class: "check" }, auto, h("span", {}, "Sync by itself while this vault page is open (only chats that changed)")),
      h("button", { class: "btn small", type: "button", onclick: async () => {
        const old = await kvGet(K.handle);
        await kvSet(K.handle, null); await draw();
        toast("Stopped syncing. Notes already written stay in your vault.", { undo: async () => { await kvSet(K.handle, old); await draw(); } });
      } }, "Stop syncing"),
    );
  };
  async function choose() {
    try {
      const picked = await (globalThis as unknown as { showDirectoryPicker: Picker }).showDirectoryPicker({ mode: "readwrite", id: "chat-vault-obsidian", startIn: "documents" });
      const old = await kvGet<DirHandle>(K.handle);
      if (!old || !(await old.isSameEntry(picked).catch(() => false))) { await kvSet(K.map, {}); await kvSet(K.state, {}); await kvSet(K.last, null); }
      await kvSet(K.handle, picked);
      toast(`Connected to "${picked.name}". Writing your chats now…`);
      await runObsidianSync(true);
    } catch (e) {
      if ((e as DOMException)?.name !== "AbortError") toast("Chrome didn't allow that folder. Pick a normal folder such as your Obsidian vault (not a system folder).", { bad: true, ms: 7000 });
    }
    await draw();
  }
  document.addEventListener("cv-obsidian-synced", () => { if (sec.isConnected) void draw(); });
  await draw();
  return sec;
}
