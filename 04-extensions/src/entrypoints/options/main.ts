import "../popup/style.css";
import "./options.css";
import { stamp } from "../../lib/capture";
import { prepareImport } from "../../lib/html-import";
import { CAPS, restorable } from "../../lib/model";
import { daysLeft, PRICES, yearlySaving } from "../../lib/feedback"; import { PID_RE, payUrl } from "../../lib/apppay";
import { allTags, sessionMatches } from "../../lib/notes";
import { type Phase, planWord, type ProState } from "../../lib/pay";
import { type Row, renderSessions } from "../../lib/session-ui";
import { backupReminder, daysAgo } from "../../lib/tools";
import { translate } from "../../lib/i18n";
import { INVITE_ERRORS, inviteText, inviteUrl } from "../../lib/refer"; import { askConsent } from "../../lib/consent"; import "./nav";
import { PACKS } from "../../lib/packs";
import type { GroupRule } from "../../lib/autogroup";
import { describe as describeSchedule, type Schedule } from "../../lib/schedule";
import { decodeShare, type Target, targetUrl } from "../../lib/share";
import { LANG, startI18n } from "../../lib/i18n-dom";
import { wireBackupFile } from "./backup-file"; import "./points-ui"; import { countTo, shake } from "../../lib/motion";
/** v2.6: a confirmation box in the page itself, in the person's language. Cancel has the focus, Esc cancels. */
const ask = (text: string) => new Promise<boolean>((done) => {
  const box = document.getElementById("ask-box") as HTMLDialogElement;
  document.getElementById("ask-text")!.textContent = translate(text, LANG);
  box.returnValue = "";
  box.addEventListener("close", () => done(box.returnValue === "yes"), { once: true });
  box.showModal(); document.getElementById("ask-no")!.focus();
});
document.getElementById("ask-yes")!.addEventListener("click", () => (document.getElementById("ask-box") as HTMLDialogElement).close("yes"));
document.getElementById("ask-no")!.addEventListener("click", () => (document.getElementById("ask-box") as HTMLDialogElement).close("no"));
void startI18n().then((l) => { for (const o of document.querySelectorAll<HTMLOptionElement>("#rest-after option, #archive-after option, #restore-mode option, #diff-since option, #auto-color option")) o.textContent = translate(o.textContent ?? "", l); });   // v0.6: Romanian (and later more) without touching the English text below

type Status = { planKind: "free" | "trial" | "pro"; trialEnds: number | null; insights: "yes" | "no" | null; lastSnapshot: number | null; lastFileAt: number | null; sessions: number; persisted: boolean; plan: "free" | "pro"; every: number; limits: { freeAutoSnapshots: number; proAutoDays: number } };
// Never throw: if the background is asleep or busy, callers get { ok: false } and show a plain message (UX pattern 20).
const send = <T = Record<string, unknown>>(msg: object) =>
  (browser.runtime.sendMessage(msg) as Promise<T & { ok: boolean; error?: string }>).catch(() => ({ ok: false, error: "Tab Lifeboat is busy. Try again." }) as T & { ok: boolean; error?: string });
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const n = (x: number) => x.toLocaleString("en-US");
const plural = (x: number, w: string) => `${n(x)} ${w}${x === 1 ? "" : "s"}`;
const err = (e?: string) => (e || "Something went wrong.").replace(/^Error:\s*/, "");
const when = (t: number) => stamp(new Date(t));
let firstCopy = false; const ago = (t: number | null) => { if (!t) return "not yet"; const m = Math.round((Date.now() - t) / 60000); return m < 1 ? "just now" : m < 60 ? `${m} min ago` : when(t); };

/** v0.5 opt-in usage insights: the background drops anything not on the allow-list (lib/telemetry.ts). */
const track = (name: string, props: Record<string, unknown> = {}) => void send({ type: "track", name, text: JSON.stringify(props) });
let rows: Row[] = []; let allShown = false;
function draw() {
  const q = $<HTMLInputElement>("q").value.trim().toLowerCase();
  const all = rows.filter((r) => sessionMatches(r, q)), shown = q || allShown ? all : all.slice(0, 12);   // v2.9: 12 at a time
  const more = $<HTMLButtonElement>("list-more"); more.hidden = shown.length === all.length; more.textContent = `Show all ${all.length} sessions`;
  drawTags(q);
  renderSessions($("list"), shown, {
    send, refresh, pageSize: 200, where: "options", track,
    deleted: (r) => offerUndo(r.id, r.name),
    extra: (r) => { const b = document.createElement("button"); b.type = "button"; b.textContent = "Edit tabs"; b.setAttribute("aria-label", `Edit tabs: ${r.name}`); b.onclick = () => void openEditor(r.id); return [b]; },
  }, rows.length ? "No session matches." : "Nothing saved yet. Use the toolbar button: Save all tabs.");
}

$("list-more").addEventListener("click", () => { allShown = true; draw(); });
/** v2.3: one chip per tag in use (most used first); a tap filters the list to that tag, a second tap clears it. */
function drawTags(q: string) {
  const box = $("tag-chips"); const tags = allTags(rows).slice(0, 30);
  $("tag-box").hidden = !tags.length;
  box.replaceChildren(...tags.map(({ tag, count }) => {
    const b = document.createElement("button"); b.type = "button"; b.className = "tag-chip"; b.setAttribute("translate", "no");
    const on = q === `#${tag.toLowerCase()}`; b.setAttribute("aria-pressed", String(on));
    b.textContent = `#${tag} · ${count}`;
    b.onclick = () => { $<HTMLInputElement>("q").value = on ? "" : `#${tag}`; draw(); };
    return b;
  }));
}

type Gone = Row & { deletedAt: number };
async function drawTrash() {
  const r = await send<{ sessions: Gone[] }>({ type: "trash-list" }); const ul = $("trash"); ul.replaceChildren();
  const one = (t: string) => { const li = document.createElement("li"); li.className = "empty"; li.textContent = t; ul.append(li); };
  if (!r.ok) return one(err(r.error));
  $("trash-empty").hidden = !r.sessions?.length;
  if (!r.sessions?.length) return one("Nothing deleted in the last 7 days.");
  for (const s of r.sessions) {
    const li = document.createElement("li");
    const meta = document.createElement("div"); meta.className = "meta";
    const name = document.createElement("strong"); name.textContent = s.name;
    const left = Math.max(1, 7 - Math.floor((Date.now() - s.deletedAt) / 864e5));
    const sub = document.createElement("span"); sub.textContent = `${plural(s.tabs, "tab")} · deleted ${ago(s.deletedAt)} · gone in ${plural(left, "day")}`;
    meta.append(name, sub);
    const back = document.createElement("button"); back.type = "button"; back.textContent = "Put back"; back.setAttribute("aria-label", `Put back ${s.name}`);
    back.onclick = async () => { const x = await send({ type: "undelete", id: s.id }); if (!x.ok) back.textContent = err(x.error); await refresh(); };
    const gone = document.createElement("button"); gone.type = "button"; gone.className = "ghost"; gone.textContent = "Delete forever"; gone.setAttribute("aria-label", `Delete ${s.name} forever`);
    gone.onclick = async () => { if (await ask(`Delete "${s.name}" forever? This can't be undone.`)) { await send({ type: "delete-forever", id: s.id }); await drawTrash(); } };
    li.append(meta, back, gone); ul.append(li);
  }
}
// A231: Delete needs no confirm; it moves the session to Recently deleted and offers Undo for 10 s.
// v0.3: edits (rename, remove, move, merge) use the same bar for 8 s.
let undoT: ReturnType<typeof setTimeout> | undefined; let undoMsg: object = {};
const short = (t: string, max = 40) => (t.length > max ? `${t.slice(0, max)}…` : t);
function showUndo(text: string, msg: object, ms: number) {
  undoMsg = msg; $("undo-msg").textContent = text; $("undo").hidden = false;
  clearTimeout(undoT); undoT = setTimeout(() => { $("undo").hidden = true; }, ms);
}
const offerUndo = (id: string, name: string) => showUndo(`Deleted "${short(name)}".`, { type: "undelete", id }, 10_000);
$("undo-btn").addEventListener("click", async () => {
  clearTimeout(undoT); const r = await send(undoMsg);
  $("undo-msg").textContent = r.ok ? ((undoMsg as { type: string }).type === "undelete" ? "Put back." : "Undone.") : (r.error || "Could not undo."); clearTimeout(undoT); undoT = setTimeout(() => { $("undo").hidden = true; }, 2500); // kept in undoT, so a newer Undo bar is not hidden by this old timer
  await refresh(); if (editing) void openEditor(editing);
});

// ---- v0.3 Group B: edit one saved session. Every change goes through the background in one transaction, with Undo.
type Tab = { url: string; title: string };
type Full = { id: string; name: string; createdAt: number; updatedAt?: number; windows: { tabs: Tab[] }[] };
let editing = "", shown = 200, editingV = 0;   // editingV: the session version this page shows (A357 conflict check)
async function openEditor(id: string, keepScroll = false) {
  const r = await send<{ session: Full; others: Row[] }>({ type: "session-get", id });
  if (!r.ok) { closeEditor(); $("undo-msg").textContent = err(r.error); return; }
  if (editing !== id) shown = 200;
  editing = id; const s = r.session; editingV = s.updatedAt ?? s.createdAt; $("edit").hidden = false;
  $("h-edit").textContent = `Edit: ${short(s.name, 60)}`;
  $<HTMLInputElement>("edit-name").value = s.name;
  const sel = $<HTMLSelectElement>("edit-other"); const was = sel.value;
  sel.replaceChildren(...r.others.map((o) => { const op = document.createElement("option"); op.value = o.id; op.textContent = `${short(o.name, 50)} (${plural(o.tabs, "tab")})`; return op; }));
  if (r.others.some((o) => o.id === was)) sel.value = was;
  const none = !r.others.length; $<HTMLButtonElement>("edit-merge").disabled = none; sel.disabled = none;
  if (none) { const op = document.createElement("option"); op.textContent = "No other session yet"; sel.append(op); }
  const ul = $("edit-tabs"); ul.replaceChildren();
  const all = s.windows.flatMap((w, wi) => w.tabs.map((t, ti) => ({ t, wi, ti })));
  for (const { t, wi, ti } of all.slice(0, shown)) {
    const li = document.createElement("li"); const meta = document.createElement("div"); meta.className = "meta";
    const b = document.createElement("strong"); b.textContent = t.title || t.url;
    const u = document.createElement("span"); u.textContent = short(t.url, 120); meta.append(b, u);
    const mv = document.createElement("button"); mv.type = "button"; mv.textContent = "Move"; mv.disabled = none; mv.setAttribute("aria-label", `Move ${short(t.title || t.url)} to the other session`);
    mv.onclick = () => void change({ type: "edit-move-tab", id, wi, ti, url: t.url, to: sel.value }, `Moved "${short(t.title || t.url)}".`);
    const rm = document.createElement("button"); rm.type = "button"; rm.className = "ghost"; rm.textContent = "Remove"; rm.setAttribute("aria-label", `Remove ${short(t.title || t.url)}`);
    rm.onclick = () => void change({ type: "edit-remove-tab", id, wi, ti, url: t.url }, `Removed "${short(t.title || t.url)}".`);
    li.append(meta, mv, rm); ul.append(li);
  }
  $("edit-more").hidden = all.length <= shown;
  if (all.length > shown) $("edit-more").textContent = `Show more tabs (${n(all.length - shown)} more)`;
  if (!keepScroll) $("edit").scrollIntoView({ block: "start" });
}
function closeEditor() { editing = ""; $("edit").hidden = true; }
/** One edit: buttons can't double-fire (all disabled while it runs), then Undo for 8 s. */
async function change(msg: object, done: string) {
  const btns = [...$("edit").querySelectorAll("button")]; for (const b of btns) b.disabled = true;
  const r = await send<{ trashed: boolean }>({ ...msg, v: editingV });
  for (const b of btns) b.disabled = false;
  if (!r.ok) { $("edit-msg").textContent = err(r.error); await refresh(); if (editing) await openEditor(editing, true); return; }
  $("edit-msg").textContent = "";
  showUndo(r.trashed ? `${done} The emptied session went to Recently deleted.` : done, { type: "edit-undo" }, 8_000);
  await refresh();
  if (r.trashed) closeEditor(); else await openEditor(editing, true);
}
$("edit-done").addEventListener("click", closeEditor);
$("edit-more").addEventListener("click", () => { shown += 200; void openEditor(editing, true); });
$("edit-rename").addEventListener("click", () => {
  const v = $<HTMLInputElement>("edit-name").value.trim();
  if (!v) { $("edit-msg").textContent = "A name can't be empty."; return; }
  void change({ type: "rename", id: editing, name: v }, `Renamed to "${short(v)}".`);
});
$("edit-name").addEventListener("keydown", (e) => { if ((e as KeyboardEvent).key === "Enter") $("edit-rename").click(); });
$("edit-merge").addEventListener("click", () => {
  const to = $<HTMLSelectElement>("edit-other"); const name = to.selectedOptions[0]?.textContent ?? "the other session";
  void change({ type: "edit-merge", id: editing, to: to.value }, `Merged into ${short(name, 60)}.`);
});

// 25 Dec review: "Your tabs are safe" only once a snapshot or a save exists; before that, say so and offer one button.
function showSafe(safe: boolean) {
  $("h-proof").textContent = safe ? "Your tabs are safe" : "Nothing is saved yet";
  $("st-empty").hidden = safe;
}
$("st-save-now").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("st-save-now"); b.disabled = true; $("st-empty-msg").textContent = "Saving your tabs…";
  const r = await send({ type: "save", scope: "all" }); b.disabled = false;
  $("st-empty-msg").textContent = r.ok ? "Saved. Your tabs are safe now." : err(r.error);
  if (r.ok) await refresh();
});

async function refresh() {
  const [list, st] = await Promise.all([send<{ sessions: Row[] }>({ type: "list" }), send<Status>({ type: "status" })]);
  if (!list.ok) { const li = document.createElement("li"); li.className = "empty"; li.textContent = err(list.error); $("list").replaceChildren(li); return; }
  rows = list.sessions ?? [];
  countTo($("st-sessions"), rows.length); countTo($("st-tabs"), rows.reduce((a, r) => a + r.tabs, 0));
  showSafe(!!st.lastSnapshot || rows.length > 0);
  $("st-last").textContent = ago(st.lastSnapshot); if (!st.lastSnapshot && !firstCopy) { firstCopy = true; void send({ type: "snapshot" }).then(() => send<{ lastSnapshot: number | null }>({ type: "status" })).then((s2) => { if (s2.ok) $("st-last").textContent = ago(s2.lastSnapshot); }); }   // v2.9 review: "safe" with "not yet" under it; take the first copy now
  const remind = st.ok ? backupReminder({ lastFileAt: st.lastFileAt, sessions: rows.length }) : null;
  $("backup-age").textContent = remind ?? (st.lastFileAt ? `Last backup file: ${daysAgo(st.lastFileAt)}.` : "");
  $("backup-age").classList.toggle("warn", !!remind);
  $("st-persist").textContent = st.persisted ? "Chrome has marked this storage as persistent: it won't be cleared when the disk is low." : "Tip: keep a backup file too. Chrome may clear site storage when the disk is nearly full.";
  const left = daysLeft(st.trialEnds);
  $("plan").textContent = st.planKind === "pro" ? "Pro" : st.planKind === "trial" ? `Pro trial · ${left} day${left === 1 ? "" : "s"}` : "Free";
  planNow = st.planKind; trialLeft = left;
  $("trial-state").textContent = st.planKind === "pro" ? "You have Pro. Thank you for supporting Tab Lifeboat."
    : st.planKind === "trial" ? `Your free Pro trial is on: ${left} day${left === 1 ? "" : "s"} left (until ${new Date(st.trialEnds ?? 0).toLocaleDateString(LANG === "en" ? "en-GB" : LANG, { day: "numeric", month: "short" })}). Everything below is unlocked.`
    : st.trialEnds ? "Your Pro trial has ended. Your saved sessions and trial snapshots are all still here." : "Pro · opens soon";
  void drawKey();   // a bought plan (or one that ended) says so in place of the line above
  $<HTMLInputElement>("insights-on").checked = st.insights === "yes";
  $("pro-tools").hidden = st.plan !== "pro";
  void driveRefresh();   // v2.5 audit: on any plan, so "Restore from Google Drive" stays after Pro ends (backups are never held back)
  if (st.plan === "pro") {
    const c = await send<{ duplicates: number; stale: number; days: number }>({ type: "cleanup-preview" });
    if (c.ok) $("clean-preview").textContent = `Open now: ${plural(c.duplicates, "duplicate tab")}, ${plural(c.stale, "tab")} not opened for ${c.days} days. Everything is saved as "Before cleanup" first.`;
    const { dailyBackupOn, dailyBackupFailedAt } = await browser.storage.local.get(["dailyBackupOn", "dailyBackupFailedAt"]); $<HTMLInputElement>("daily").checked = !!dailyBackupOn;
    if (dailyBackupOn && typeof dailyBackupFailedAt === "number") { $("daily-msg").textContent = "The last daily backup file couldn't be saved. Use Download backup file above for now."; $("daily-msg").classList.add("warn"); }
  }
  $("every").textContent = String(st.every ?? 5);
  if (st.limits) { $("free-n").textContent = String(st.limits.freeAutoSnapshots); $("pro-d").textContent = String(st.limits.proAutoDays); }
  const ex = $<HTMLSelectElement>("exp-which"); const keep = ex.value; const all = document.createElement("option"); all.value = ""; all.textContent = "All sessions";
  ex.replaceChildren(all, ...rows.map((r) => { const o = document.createElement("option"); o.value = r.id; o.textContent = `${r.name.length > 50 ? `${r.name.slice(0, 50)}…` : r.name} (${plural(r.tabs, "tab")})`; return o; }));
  if (rows.some((r) => r.id === keep)) ex.value = keep;
  draw(); await drawTrash();
}

$("q").addEventListener("input", draw);
// v0.3: exports are built by the background and downloaded here as a Blob (never a data: URL)
for (const [id, kind] of [["exp-md", "md"], ["exp-txt", "txt"], ["exp-csv", "csv"], ["exp-html", "html"]] as const) $(id).addEventListener("click", async () => {
  const b = $<HTMLButtonElement>(id); b.disabled = true;
  const r = await send<{ text: string; mime: string; fileName: string }>({ type: "export-text", name: kind, id: $<HTMLSelectElement>("exp-which").value || undefined });
  b.disabled = false;
  if (!r.ok) { $("exp-msg").textContent = err(r.error); return; }
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([r.text], { type: `${r.mime};charset=utf-8` })); a.download = r.fileName; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10_000);
  $("exp-msg").textContent = `Saved ${r.fileName} to your Downloads folder.`;
});
void browser.commands?.getAll().then((c) => { const k = c.find((x) => x.name === "save-all")?.shortcut; $("shortcut").textContent = k || "not set"; }).catch(() => {});
$("shortcut-change").addEventListener("click", () => void browser.tabs.create({ url: "chrome://extensions/shortcuts" }));
const dupesText = (on: boolean) => (on ? "On: Restore opens every saved page, even ones already open." : "Off: Restore skips pages that are already open, so nothing opens twice.");
void browser.storage.local.get("openDupes").then(({ openDupes }) => { $<HTMLInputElement>("dupes").checked = openDupes === true; $("dupes-msg").textContent = dupesText(openDupes === true); }).catch(() => {});
$("dupes").addEventListener("change", async () => {
  const on = $<HTMLInputElement>("dupes").checked;
  try { await browser.storage.local.set({ openDupes: on }); $("dupes-msg").textContent = dupesText(on); }
  catch { $<HTMLInputElement>("dupes").checked = !on; $("dupes-msg").textContent = "Could not save the setting. Try again."; }
});
wireBackupFile(send, refresh);   // download, restore (plain or locked) and the v2.8 locked file: backup-file.ts

let previewT: ReturnType<typeof setTimeout> | undefined;
$("importText").addEventListener("input", () => {  // wait for a pause before parsing a big paste (UX pattern 7)
  clearTimeout(previewT); $<HTMLButtonElement>("doImport").disabled = true;
  previewT = setTimeout(async () => {
    let text = $<HTMLTextAreaElement>("importText").value;
    try { text = prepareImport(text); } catch { $("preview").textContent = "This file couldn't be read. Nothing was changed."; return; }
    const r = text.trim() ? await send<{ tabs: number; sessions: number; skipped: number }>({ type: "preview-import", text }) : null;
    $("preview").textContent = r?.ok ? `Found ${plural(r.tabs, "tab")} in ${plural(r.sessions, "session")}${r.skipped ? `. ${plural(r.skipped, "link")} that can't be reopened (not web pages) left out` : ""}.` : r ? err(r.error) : "";
    $<HTMLButtonElement>("doImport").disabled = !r?.ok || !r.tabs;
    $("doImport").textContent = r?.ok && r.tabs ? `Import ${plural(r.tabs, "tab")}` : "Import";
  }, 250);
});
$("importFile").addEventListener("change", async () => {
  const input = $<HTMLInputElement>("importFile"); const f = input.files?.[0];
  if (!f) return;
  if (/\.zip$/i.test(f.name)) { $("preview").textContent = "Unzip it first, then choose the .csv or .html inside."; input.value = ""; return; }
  if (f.size > CAPS.fileBytes) { $("preview").textContent = "That file is over 20 MB, too big to import. Split it into smaller files."; input.value = ""; return; }
  const box = $<HTMLTextAreaElement>("importText");
  box.value = await f.text(); input.value = "";
  box.dispatchEvent(new Event("input"));
});
$("doImport").addEventListener("click", async () => {
  let text = ""; try { text = prepareImport($<HTMLTextAreaElement>("importText").value); } catch { $("preview").textContent = "This file couldn't be read. Nothing was changed."; return; }
  $<HTMLButtonElement>("doImport").disabled = true;   // a second click while this runs must not import twice
  const r = await send<{ nudge: string | null; sessions: number }>({ type: "import", text });
  if (!r.ok) { $<HTMLButtonElement>("doImport").disabled = false; $("preview").textContent = err(r.error); return; }   // keep the pasted text so nothing is lost
  $<HTMLTextAreaElement>("importText").value = "";
  $("preview").textContent = r.sessions ? `Imported.${r.nudge ? ` ${r.nudge}` : ""}` : "Already imported. Nothing was added."; $("doImport").textContent = "Import"; await refresh();
});

let findT: ReturnType<typeof setTimeout> | undefined;
$("find").addEventListener("input", () => {
  clearTimeout(findT);
  findT = setTimeout(async () => {
    const q = $<HTMLInputElement>("find").value; const ul = $("hits"); ul.replaceChildren();
    if (!q.trim()) return;
    const r = await send<{ hits: { url: string; title: string; sessionName: string; createdAt: number; alsoIn: number }[] }>({ type: "search", text: q });
    const hits = r.hits ?? [];
    if (!hits.length) { const li = document.createElement("li"); li.className = "empty"; li.textContent = "No saved tab matches."; ul.append(li); return; }
    for (const h of hits.slice(0, 50)) {
      const li = document.createElement("li"); const meta = document.createElement("div"); meta.className = "meta";
      // only web addresses become links; anything else from an imported file (javascript:, file:, data:) is shown as plain text
      const a = document.createElement(restorable(h.url) ? "a" : "span"); if (a instanceof HTMLAnchorElement) { a.href = h.url; a.target = "_blank"; a.rel = "noopener"; } a.textContent = h.title || h.url;
      const sub = document.createElement("span"); sub.textContent = `${h.sessionName} · ${when(h.createdAt)}${h.alsoIn ? ` · in ${plural(h.alsoIn, "older session")} too` : ""}`;
      meta.append(a, sub); li.append(meta); ul.append(li);
    }
  }, 200);
});

const cleanup = async (mode: "dupes" | "stale") => {
  if (!(await ask("Close these tabs? All open tabs are saved first as \"Before cleanup\", so you can restore them."))) return;
  const r = await send<{ closed: number }>({ type: "cleanup", name: mode });
  $("clean-preview").textContent = r.ok ? `Closed ${plural(r.closed, "tab")}. Restore "Before cleanup" to undo.` : err(r.error); await refresh();
};
$("clean-dupes").addEventListener("click", () => cleanup("dupes"));
$("clean-stale").addEventListener("click", () => cleanup("stale"));
$("daily").addEventListener("change", async () => {
  const on = $<HTMLInputElement>("daily").checked;
  if (on && !(await browser.permissions.request({ permissions: ["downloads"] }))) { $<HTMLInputElement>("daily").checked = false; $("daily-msg").textContent = "Daily file needs permission to save to Downloads."; return; }
  const r = await send<{ made: number | null }>({ type: "daily-backup", name: on ? "on" : "off" });
  $("daily-msg").textContent = !r.ok ? err(r.error) : on ? (r.made ? "On. Today's file is in Downloads/Tab Lifeboat." : "On. The next file is saved within the hour.") : "Off.";
});
$("where").addEventListener("change", async () => {
  const r = await send<{ timeline: { firstSeen: number; lastSeen: number; snapshots: number; goneSince: number | null } | null }>({ type: "timeline", text: $<HTMLInputElement>("where").value });
  const tl = r.timeline;
  $("where-msg").textContent = !r.ok ? err(r.error) : !tl ? "Not in any saved session or snapshot." :
    `First seen ${when(tl.firstSeen)}, last seen ${when(tl.lastSeen)} (${plural(tl.snapshots, "snapshot")}). ${tl.goneSince ? `It was gone by ${when(tl.goneSince)}. Search for it above to restore it.` : "It is still in your newest snapshot."}`;
});

void refresh();

// ---- Google Drive backup (Pro). Every message is answered with { ok, error } in plain words; nothing here can throw.
type DriveStatus = { ready: boolean; pro: boolean; on: boolean; lastAt: number | null; error: { message: string; at: number } | null; locked: boolean; verifiedAt: number | null; verifyOk: boolean | null; syncOn: boolean; syncSkipped?: number; lastSyncAt: number | null; syncLocked: number };
type DriveRow = { id: string; createdTime: string; size: number; sessions: number; tabs: number; device: string; locked: boolean };
const openPass = () => $<HTMLInputElement>("open-pass").value;
/** A locked backup was asked for: show the passphrase box once, next to the list. */
function askPass(message: string) {
  $("open-pass").hidden = false; $("open-pass-label").hidden = false; $<HTMLInputElement>("open-pass").focus(); driveMsg(message);
}
const kb = (b: number) => (b < 1024 * 1024 ? `${Math.max(1, Math.round(b / 1024))} KB` : `${(b / 1048576).toFixed(1)} MB`);
function driveMsg(text: string, good = false) { for (const id of ["drive-msg", "drive-box-msg"]) { $(id).textContent = text; $(id).classList.toggle("ok", good); $(id).classList.toggle("warn", !good && !!text); } }
async function driveRefresh() {
  const r = await send<DriveStatus>({ type: "drive-status" });
  if (!r.ok) return;
  const on = r.on;
  $("drive-connect").hidden = on; $("drive-now").hidden = !on; $("drive-off").hidden = !on; $("drive-box").hidden = !on;
  $("drive-check").hidden = !on; $("lock-box").hidden = !on; $("verify-state").hidden = !on || !r.verifiedAt;
  if (r.verifiedAt) {
    $("verify-state").textContent = r.verifyOk ? `Backup checked ${when(r.verifiedAt)}: it opens and matches your tabs.` : `The last check ${when(r.verifiedAt)} found a backup that didn't open. Press Back up now to make a fresh one.`;
    $("verify-state").classList.toggle("ok", !!r.verifyOk); $("verify-state").classList.toggle("warn", r.verifyOk === false);
  }
  $("lock-form").hidden = r.locked; $("lock-off").hidden = !r.locked;
  $("sync-row").hidden = !on; $("sync-now").hidden = !on || !r.syncOn; $("sync-state").hidden = !on || !r.syncOn;
  $<HTMLInputElement>("sync-on").checked = !!r.syncOn;
  $("sync-state").textContent = !r.lastSyncAt ? "Sync is on. It checks your other computers' backups every hour." : `Last synced ${when(r.lastSyncAt)}.${r.syncLocked ? ` Locked backups from ${plural(r.syncLocked, "computer")}: open one of each below once with its passphrase, and sync takes them from then on.` : ""}`;
  $("lock-state").textContent = r.locked ? "On. New backups are locked with your passphrase." : "Off. Backups are private to your Google account but not locked.";
  $("drive-state").textContent = !r.ready ? "Google Drive backup isn't available yet. Your tabs are safe on this computer, and you can save a backup file any time."
    : !on ? "Off. Your tabs are only on this computer."
    : r.lastAt ? `On. Last backup ${when(r.lastAt)}. Checks every hour and uploads only when your tabs changed.` : "On. The first backup is on its way.";
  $<HTMLButtonElement>("drive-connect").disabled = !r.ready;
  for (const li of document.querySelectorAll<HTMLElement>(".ticks .needs-drive")) li.hidden = !r.ready;   // no Drive promise until it can be turned on
  if (on && r.error && (!r.lastAt || r.error.at > r.lastAt)) driveMsg(r.error.message);
  else if (on && r.syncOn && r.syncSkipped) driveMsg("A backup from one of your other computers couldn't be read, so it was skipped. Everything else synced.");
}
$("drive-connect").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("drive-connect");
  // permissions.request must run inside the click; "identity" is optional and asked only now
  const granted = await browser.permissions.request({ permissions: ["identity"] }).catch(() => false);
  if (!granted) { driveMsg("Tab Lifeboat needs your OK to use your Google account for this. Nothing was changed."); return; }
  b.disabled = true; b.textContent = "Connecting…"; driveMsg("");
  const r = await send<{ uploaded: boolean }>({ type: "drive-connect" });
  b.disabled = false; b.textContent = "Connect Google Drive";
  driveMsg(r.ok ? "Connected. Your first backup is in your Google Drive." : err(r.error), r.ok);
  await driveRefresh();
});
$("drive-now").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("drive-now"); b.disabled = true; b.textContent = "Backing up…";
  const r = await send<{ uploaded: boolean }>({ type: "drive-now" });
  b.disabled = false; b.textContent = "Back up now";
  driveMsg(r.ok ? (r.uploaded ? "Backed up to Google Drive just now." : "Nothing to back up yet: save some tabs first.") : err(r.error), r.ok);
  await driveRefresh(); if ((document.getElementById("drive-box") as HTMLDetailsElement).open) void driveFiles();
});
$("drive-off").addEventListener("click", async () => {
  if (!(await ask("Stop backing up to Google Drive? Backups already in your Drive stay there and can be restored if you connect again."))) return;
  await send({ type: "drive-disconnect" }); driveMsg("Disconnected. Your tabs are only on this computer now.", true); await driveRefresh();
});
$("drive-check").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("drive-check"); b.disabled = true; b.textContent = "Checking…";
  const r = await send<{ at: number | null; sessions: number; tabs: number; message?: string }>({ type: "drive-verify", text: openPass() || undefined });
  b.disabled = false; b.textContent = "Check my backup";
  if (!r.ok && r.error === "locked") { askPass(r.message ?? "Your newest backup is locked. Type its passphrase, then press Check my backup."); return; }
  driveMsg(r.ok ? `Your newest backup${r.at ? ` (${when(r.at)})` : ""} opens fine: ${plural(r.sessions, "session")}, ${plural(r.tabs, "tab")}.` : err(r.error), r.ok);
  await driveRefresh();
});
function lockMsg(text: string, good = false) { $("lock-msg").textContent = text; $("lock-msg").classList.toggle("ok", good); $("lock-msg").classList.toggle("warn", !good && !!text); }
$("lock-on").addEventListener("click", async () => {
  const a = $<HTMLInputElement>("lock-pass"), b2 = $<HTMLInputElement>("lock-pass2");
  if (a.value.trim().length < 10) { lockMsg("Use at least 10 characters. A short sentence you will remember works well."); a.focus(); return; }
  if (a.value !== b2.value) { lockMsg("The two passphrases are different. Type them again."); b2.focus(); return; }
  if (!$<HTMLInputElement>("lock-ack").checked) { lockMsg("Tick the box once you have written the passphrase down."); return; }
  const btn = $<HTMLButtonElement>("lock-on"); btn.disabled = true; btn.textContent = "Locking…";
  const r = await send<{ uploaded?: boolean; warn?: string }>({ type: "drive-lock", text: a.value });
  btn.disabled = false; btn.textContent = "Lock my backups";
  if (r.ok) { a.value = ""; b2.value = ""; $<HTMLInputElement>("lock-ack").checked = false; }
  lockMsg(r.ok ? (r.warn ? `Locked. ${r.warn}` : "Locked. A locked backup is in your Google Drive now. On a new computer, type this passphrase to restore.") : err(r.error), r.ok);
  await driveRefresh();
});
$("lock-off").addEventListener("click", async () => {
  if (!(await ask("Stop locking new backups? Backups that are already locked still need your passphrase to open."))) return;
  const r = await send<{ warn?: string }>({ type: "drive-unlock" });
  lockMsg(r.ok ? "New backups are no longer locked." : err(r.error), r.ok); await driveRefresh();
});
// ---- v2.1 Tidy tabs: rest idle tabs, archive (Pro), snoozed list
type RestStatus = { rest: number; archive: number; pro: boolean; resting: number; open: number };
function tidyMsg(text: string, good = true) { $("tidy-msg").textContent = text; $("tidy-msg").classList.toggle("ok", good && !!text); $("tidy-msg").classList.toggle("warn", !good); }
async function tidyRefresh() {
  const r = await send<RestStatus>({ type: "rest-status" }); if (!r.ok) return;
  $<HTMLSelectElement>("rest-after").value = String(r.rest); $<HTMLSelectElement>("archive-after").value = String(r.archive);
  if (r.resting) $("tidy-msg").textContent = `${plural(r.resting, "tab")} resting now, out of ${plural(r.open, "open tab")}.`;
  await snoozedRefresh();
}
async function snoozedRefresh() {
  const ul = $("snoozed"); const r = await send<{ snoozed: { id: string; url: string; title: string; wakeAt: number }[] }>({ type: "snooze-list" });
  const list = r.snoozed ?? [];
  if (!r.ok || !list.length) { const li = document.createElement("li"); li.className = "empty"; li.textContent = r.ok ? "Nothing snoozed." : err(r.error); ul.replaceChildren(li); return; }
  ul.replaceChildren(...list.map((x) => {
    const li = document.createElement("li"); const meta = document.createElement("div"); meta.className = "meta";
    const b = document.createElement("b"); b.textContent = x.title || x.url; b.setAttribute("translate", "no");
    const sub = document.createElement("span"); sub.textContent = `Comes back ${new Date(x.wakeAt).toLocaleString(undefined, { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" })}`;
    meta.append(b, sub);
    const open = document.createElement("button"); open.type = "button"; open.textContent = "Open now";
    open.onclick = async () => { open.disabled = true; const r2 = await send({ type: "snooze-open", id: x.id }); if (!r2.ok) tidyMsg(err(r2.error), false); await snoozedRefresh(); };
    const drop = document.createElement("button"); drop.type = "button"; drop.className = "ghost"; drop.textContent = "Cancel";
    drop.onclick = async () => { if (!(await ask("Cancel this snooze? The tab won't come back by itself."))) return; const r2 = await send({ type: "snooze-cancel", id: x.id }); if (!r2.ok) tidyMsg(err(r2.error), false); await snoozedRefresh(); };
    li.append(meta, open, drop); return li;
  }));
}
$("rest-after").addEventListener("change", async (e) => {
  const v = (e.target as HTMLSelectElement).value; const r = await send({ type: "rest-set", name: v });
  tidyMsg(r.ok ? (v === "0" ? "Tab rest is off." : "Saved. Idle tabs will rest by themselves; they reload when you click them.") : err(r.error), r.ok); if (!r.ok) await tidyRefresh();
});
$("archive-after").addEventListener("change", async (e) => {
  const v = (e.target as HTMLSelectElement).value; const r = await send({ type: "archive-set", name: v });
  tidyMsg(r.ok ? (v === "0" ? "Archiving is off." : "Saved. Old tabs will be saved as \"Archived tabs\", then closed.") : r.error === "pro" ? "Archiving old tabs is part of Pro." : err(r.error), r.ok); if (!r.ok) await tidyRefresh();
});
void tidyRefresh();
// ---- v2.2 sync between computers, restored-tab mode, "What changed?"
const syncText = (r: { added: number; computers: number; locked?: number; warn?: string }) =>
  r.warn ? r.warn : !r.computers ? "Sync is on. Install Tab Lifeboat on your other computer and connect the same Google account there." : `Synced with ${plural(r.computers, "other computer")}: ${plural(r.added, "session")} added.`;
$<HTMLInputElement>("sync-on").addEventListener("change", async (e) => {
  const on = (e.target as HTMLInputElement).checked; const r = await send<{ added: number; computers: number; warn?: string }>({ type: "sync-set", name: on ? "on" : "off" });
  driveMsg(!r.ok ? (r.error === "pro" ? "Sync is part of Pro." : err(r.error)) : on ? syncText(r) : "Sync is off. Saved sessions stay on this computer.", r.ok);
  if (r.ok && on) await refresh(); await driveRefresh();
});
$("sync-now").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("sync-now"); b.disabled = true; b.textContent = "Syncing…";
  const r = await send<{ added: number; computers: number }>({ type: "sync-now" }); b.disabled = false; b.textContent = "Sync now";
  driveMsg(r.ok ? syncText(r) : err(r.error), r.ok); if (r.ok) await refresh(); await driveRefresh();
});
void send<{ restoreMode: string }>({ type: "rest-status" }).then((r) => { if (r.ok && r.restoreMode) $<HTMLSelectElement>("restore-mode").value = r.restoreMode; });
$("restore-mode").addEventListener("change", async (e) => {
  const r = await send({ type: "restore-mode-set", name: (e.target as HTMLSelectElement).value });
  tidyMsg(r.ok ? "Saved. Restores use this from now on." : err(r.error), r.ok);
});
type DiffRes = { none?: boolean; at: number; gone: { url: string; title: string }[]; goneCount: number; added: number; kept: number };
async function diffRefresh() {
  const since = $<HTMLSelectElement>("diff-since").value; const ul = $("diff-list");
  const r = await send<DiffRes>({ type: "diff", name: since });
  $("diff-all").hidden = true; ul.replaceChildren();
  if (!r.ok) { $("diff-msg").textContent = err(r.error); return; }
  if (r.none) { $("diff-msg").textContent = "No snapshot from that time yet. Tab Lifeboat takes one every 5 minutes while the browser is open."; return; }
  $("diff-msg").textContent = r.goneCount
    ? `Compared with ${when(r.at)}: ${plural(r.goneCount, "page")} closed since then, ${plural(r.added, "new page")} opened.`
    : `Nothing closed since ${when(r.at)}. ${plural(r.added, "new page")} opened since.`;
  $("diff-all").hidden = r.goneCount < 2; $("diff-all").textContent = `Reopen all ${n(r.goneCount)}`;
  ul.replaceChildren(...r.gone.map((t) => {
    const li = document.createElement("li"); const meta = document.createElement("div"); meta.className = "meta";
    const b = document.createElement("b"); b.textContent = t.title; b.setAttribute("translate", "no");
    const sub = document.createElement("span"); sub.textContent = t.url.replace(/^https?:\/\//, "").slice(0, 80); sub.setAttribute("translate", "no");
    meta.append(b, sub);
    const go = document.createElement("button"); go.type = "button"; go.textContent = "Reopen";
    go.onclick = async () => { go.disabled = true; const r2 = await send({ type: "diff-reopen", name: since, url: t.url }); go.textContent = r2.ok ? "Opened ✓" : "Try again"; go.disabled = r2.ok; };
    li.append(meta, go); return li;
  }));
}
$("diff-since").addEventListener("change", () => void diffRefresh());
$("diff-all").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("diff-all"); b.disabled = true;
  const r = await send<{ tabs: number }>({ type: "diff-reopen", name: $<HTMLSelectElement>("diff-since").value });
  b.disabled = false; $("diff-msg").textContent = r.ok ? `Reopened ${plural(r.tabs, "page")} in a new window.` : err(r.error);
  await diffRefresh();
});
void diffRefresh();
$("drive-box").addEventListener("toggle", () => { if ((document.getElementById("drive-box") as HTMLDetailsElement).open) void driveFiles(); });
async function driveFiles() {
  const ul = $("drive-files"); ul.setAttribute("aria-busy", "true");
  const loading = document.createElement("li"); loading.className = "empty"; loading.textContent = "Loading your backups…"; ul.replaceChildren(loading);
  const r = await send<{ files: DriveRow[] }>({ type: "drive-list" }); ul.removeAttribute("aria-busy");
  const files = r.files ?? [];
  if (!r.ok || !files.length) { const li = document.createElement("li"); li.className = "empty"; li.textContent = r.ok ? "No backups in your Google Drive yet." : err(r.error); ul.replaceChildren(li); return; }
  ul.replaceChildren(...files.map((f) => {
    const li = document.createElement("li"); const meta = document.createElement("div"); meta.className = "meta";
    const b = document.createElement("b"); b.textContent = when(Date.parse(f.createdTime));
    const sub = document.createElement("span"); sub.textContent = `${f.device || "Unknown computer"} · ${plural(f.sessions, "session")} · ${plural(f.tabs, "tab")} · ${kb(f.size)}${f.locked ? " · locked 🔒" : ""}`;
    meta.append(b, sub);
    const go = document.createElement("button"); go.type = "button"; go.textContent = "Restore…"; let ready = false;
    go.onclick = async () => {   // two steps: see what's inside, then add it (UX pattern: destructive-action protection)
      go.disabled = true;
      const r2 = await send<{ sessions: number; tabs: number; message?: string }>({ type: ready ? "drive-restore" : "drive-preview", id: f.id, text: openPass() || undefined });
      go.disabled = false;
      if (!r2.ok && r2.error === "locked") { go.textContent = "Open"; askPass(r2.message ?? "This backup is locked. Type your backup passphrase, then press Open."); return; }
      if (!r2.ok) { go.textContent = "Try again"; driveMsg(err(r2.error)); return; }
      if (!ready) { ready = true; go.textContent = `Add ${plural(r2.sessions, "session")}`; go.classList.add("primary"); return; }
      go.textContent = "Added ✓"; go.disabled = true; driveMsg(`Added ${plural(r2.sessions, "session")} (${plural(r2.tabs, "tab")}). Sessions you already had were not doubled.`, true); await refresh();
    };
    li.append(meta, go); return li;
  }));
}

// ---- v0.5: launch prices (INR in India, USD elsewhere). Payments open with the next update; until then a tap records
// interest (anonymous, if insights are on) and tells the person their trial keeps Pro on.
let planNow: Status["planKind"] = "free"; let trialLeft = 0;
const zone = Intl.DateTimeFormat().resolvedOptions().timeZone ?? "";
const india = /(^|-)IN$/i.test(navigator.language) || /Calcutta|Kolkata/.test(zone);
// v0.6: euro prices across Europe (most installs are in Romania); the UK and everywhere else see dollars
const europe = !india && /^Europe\//.test(zone) && zone !== "Europe/London";
const cur = india ? "inr" : europe ? "eur" : "usd";
for (const el of document.querySelectorAll<HTMLElement>(".amt")) {
  const p = PRICES[el.dataset.bill as keyof typeof PRICES]; if (!p) continue;
  el.textContent = `${p[cur]}${p.per}`;
}
{ // "Save N%" on the yearly card, from the shown currency's own numbers (₹ and $ differ)
  const save = document.querySelector<HTMLElement>(".save"); const pc = yearlySaving(PRICES.month[cur], PRICES.year[cur]);
  if (save) { save.textContent = `Save ${pc}%`; save.hidden = pc < 5; }
}
for (const b of document.querySelectorAll<HTMLButtonElement>(".buy")) b.addEventListener("click", () => {
  track("upgrade_clicked", { bill: b.dataset.bill, plan: planNow });
  // v2.9: checkout opens only in a build made with WXT_CHECKOUT_OPEN=1 (after Akhil's "go"): Kalpa's own app checkout,
  // Razorpay for rupees, PayPal (or Dodo from the EU/UK) otherwise. The currency shown is the currency charged.
  const bill = b.dataset.bill;
  if (import.meta.env.WXT_CHECKOUT_OPEN === "1" && (bill === "month" || bill === "year" || bill === "lifetime")) {
    for (const x of document.querySelectorAll<HTMLButtonElement>(".buy")) { x.disabled = true; setTimeout(() => { x.disabled = false; }, 4000); }   // one tap, one checkout
    void browser.tabs.create({ url: payUrl(bill, cur) }); ($("key-box") as HTMLDetailsElement).open = true;
    $("buy-msg").textContent = "Checkout opened in a new tab. After paying, paste your payment ID below if Pro isn't on yet."; return;
  }
  $("buy-msg").textContent = planNow === "trial"
    ? `Thanks! Checkout opens in the next update. Your trial keeps Pro on for ${trialLeft} more day${trialLeft === 1 ? "" : "s"}, and you'll see the button here.`
    : "Thanks! Checkout opens in the next update; you'll see it right here.";
});
// v2.4 payments: paste a key, see where Pro stands, remove the key. The "Payment complete" page opens by itself on success.
const dayLong = (t: number) => new Date(t).toLocaleDateString(LANG === "en" ? "en-GB" : LANG, { day: "numeric", month: "short", year: "numeric" });
let pricesOpen = false;
$("prices-open").addEventListener("click", async () => { pricesOpen = true; await drawKey(); $("prices-box").scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); });
async function drawKey() {
  const st = await send<ProState & { refundedAt?: number | null; app?: boolean }>({ type: "licence-status" }); if (!st.ok) return;
  if (st.phase === "none" && st.refundedAt) $("key-msg").textContent = "This purchase was refunded, so Pro is off on this computer. Everything you saved stays.";
  const on = st.phase !== "none" && st.phase !== "ended";
  $("key-off").hidden = st.phase === "none"; $("key-form").hidden = on; $("key-box").hidden = on;   // a working key: only "Remove" is offered
  const lines: Record<Phase, string> = {
    none: "", lifetime: "You have Pro for life. Thank you for supporting Tab Lifeboat.",
    active: `You have Pro until ${dayLong(st.endsAt ?? 0)}.`,   // 25 Dec: every Pro payment is one-time, so nothing renews
    soon: `You have Pro until ${dayLong(st.endsAt ?? 0)}.`,
    grace: `Your Pro renewal is being processed. Pro stays on until ${dayLong(st.graceUntil ?? 0)}.`,
    ended: `Your Pro ended on ${dayLong(st.endsAt ?? 0)}. Everything you saved is still here.`,
  };
  // v2.6: no price cards for someone who has Pro for life; a subscriber is told what buying lifetime does to their plan
  // v2.9: someone with a timed plan sees their plan first; prices are one tap away under "Extend or change your plan"
  const timed = on && st.phase !== "lifetime";
  $("prices-box").hidden = st.phase === "lifetime" || (timed && !pricesOpen); $("prices-open").hidden = !timed || pricesOpen;
  $("upgrade-note").hidden = !(on && st.phase !== "lifetime") || !!st.app;
  if (st.phase !== "none") { $("trial-state").textContent = lines[st.phase]; ($("key-box") as HTMLDetailsElement).open = st.phase === "ended"; }
}
$("key-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const key = $<HTMLInputElement>("key-in").value.trim(); const go = $<HTMLButtonElement>("key-go");
  if (!key) { $("key-msg").textContent = "Paste the payment ID from your receipt (it starts with pay_, pp_ or dd_)."; $("key-in").focus(); shake($("key-in")); return; }
  const paid = PID_RE.test(key);   // v2.9: a payment ID from our app checkout; anything else is an older licence key
  if (paid && !(await askConsent("pay"))) { $("key-msg").textContent = "Firefox asked, and the answer was no, so nothing was sent. Pro needs one check of your payment with Kalpa Labs."; return; }   // Firefox asks first
  go.disabled = true; $("key-msg").textContent = paid ? "Checking your payment…" : "Checking your key…";
  const r = await send<{ message?: string }>({ type: paid ? "pay-restore" : "licence-set", text: key }); go.disabled = false;
  if (!r.ok) { $("key-msg").textContent = r.message || err(r.error); $("key-in").focus(); shake($("key-in")); return; }
  $<HTMLInputElement>("key-in").value = ""; $("key-msg").textContent = "Payment complete. Pro is on."; void refresh();
});
$("key-off").addEventListener("click", async () => {
  if (!(await ask("Remove the licence key from this computer? Pro turns off here; everything you saved stays."))) return;
  const r = await send({ type: "licence-clear" });
  ($("key-box") as HTMLDetailsElement).open = true;   // the message sits in the box
  $("key-msg").textContent = r.ok ? "Key removed. Pro is off on this computer; everything you saved is still here." : err(r.error);
  void refresh();
});
let proSeen = false;
new IntersectionObserver((es, ob) => { if (!proSeen && es.some((e) => e.isIntersecting)) { proSeen = true; ob.disconnect(); track("upgrade_viewed", { plan: planNow, trial_left: trialLeft }); } }, { threshold: 0.4 }).observe($("pro"));
$<HTMLInputElement>("insights-on").addEventListener("change", async (e) => {
  const box = e.target as HTMLInputElement, on = box.checked; if (on && !(await askConsent("insights"))) { box.checked = false; $("insights-msg").textContent = "Off. Firefox asked, and the answer was no, so nothing is shared."; return; }
  const r = await send({ type: "insights-set", name: on ? "yes" : "no" });
  $("insights-msg").textContent = !r.ok ? (r.error || "Could not change that. Try again.") : on ? "Thank you. Sharing anonymous usage counts." : "Off. Nothing is shared, and anything waiting to be sent was deleted.";
});
const SECTION: Record<string, string> = { "#h-diff-a": "diff", "#h-tidy-a": "tidy", "#sessions": "sessions", "#h-trash-a": "trash", "#h-find-a": "find", "#import": "import", "#h-file-a": "file", "#h-auto-a": "auto", "#pro": "pro", "#h-priv-a": "priv" };
track("options_opened", { section: SECTION[location.hash] });
// v2.7 review: after "Save & close" this page opens with what happened at the top, and one button to undo it
{
  const m = /^#saved=([\w-]{1,64})$/.exec(location.hash);
  if (m) {
    const id = m[1]!; const box = $("just-saved"), b = $<HTMLButtonElement>("just-reopen");
    box.hidden = false; history.replaceState(null, "", "#sessions");
    b.addEventListener("click", async () => {
      b.disabled = true; const r = await send<{ tabs: number }>({ type: "restore", id, scope: "here" });
      if (r.ok) box.hidden = true; else { b.disabled = false; b.textContent = err(r.error); }
    });
  }
}

// v0.6 language: Auto follows the browser; a choice is remembered and the pages reload in it
void browser.storage.local.get("lang").then(({ lang }) => { $<HTMLSelectElement>("lang").value = typeof lang === "string" && ["en", "ro", "es", "de", "fr", "pt", "hi", "ja", "ru", "id", "it", "tr", "pl"].includes(lang) ? lang : "auto"; });
$<HTMLSelectElement>("lang").addEventListener("change", async (e) => { await browser.storage.local.set({ lang: (e.target as HTMLSelectElement).value }); location.reload(); });

// v2.6 delete your data: everything to Recently deleted first (7 days to undo), and a way to empty it now.
$("delete-all").addEventListener("click", async () => {
  if (!(await ask("Delete all saved sessions? They move to Recently deleted, where you can put them back for 7 days."))) return;
  const r = await send<{ n: number }>({ type: "delete-all" });
  $("delete-all-msg").textContent = r.ok ? `Moved ${plural(r.n, "session")} to Recently deleted.` : err(r.error);
  await refresh(); await drawTrash();
});
$("trash-empty").addEventListener("click", async () => {
  if (!(await ask("Empty Recently deleted? These sessions are erased for good. This can't be undone."))) return;
  const r = await send<{ n: number }>({ type: "trash-empty" }); if (!r.ok) return;
  await drawTrash();
});

// ---- v2.7 share and invite, schedules, starter packs
{
  const msg = (id: string, text: string, good = true) => { const p = $(id); p.textContent = text; p.classList.toggle("warn", !good); };
  // open a link a friend sent: shown in our preview page, where nothing opens until the person taps
  const go = async () => {
    const v = $<HTMLInputElement>("share-in").value.trim();
    if (!v) { msg("share-in-msg", "Paste the link your friend sent first.", false); return; }
    try { const sh = await decodeShare(v); void browser.tabs.create({ url: `${browser.runtime.getURL("/share.html" as "/options.html")}#${sh.link}` }); msg("share-in-msg", `Opened a preview of ${plural(sh.tabs, "tab")}. Nothing opens until you choose.`); $<HTMLInputElement>("share-in").value = ""; }
    catch { msg("share-in-msg", "That isn't a working Tab Lifeboat link. Check that you copied all of it.", false); }
  };
  $("share-go").addEventListener("click", () => void go());
  $<HTMLInputElement>("share-in").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); void go(); } });

  void (async () => {
    const r = await send<{ code: string; invitedBy: string | null }>({ type: "refer-status" });
    if (!r.ok) { $("my-code").textContent = "not ready yet, reopen this page"; return; }
    $("my-code").textContent = r.code;
    const NAMES: Record<string, string> = { whatsapp: "WhatsApp", telegram: "Telegram", email: "Email", x: "X" };
    const box = $("invite-targets");
    for (const t of ["whatsapp", "telegram", "email", "x"] as Target[]) {
      const a = document.createElement("a"); a.className = `share-btn share-${t}`; a.textContent = NAMES[t]!; a.target = "_blank"; a.rel = "noopener noreferrer"; a.referrerPolicy = "no-referrer";
      a.href = targetUrl(t, inviteUrl(r.code), inviteText(r.code), "Try Tab Lifeboat"); a.onclick = () => track("invite_sent", { to: t }); box.append(a);
    }
    const copy = document.createElement("button"); copy.type = "button"; copy.className = "share-btn"; copy.textContent = "Copy invite";
    copy.onclick = async () => { try { await navigator.clipboard.writeText(`${inviteText(r.code)} ${inviteUrl(r.code)}`); msg("refer-msg", "Invite copied. Paste it in any chat."); track("invite_sent", { to: "copy" }); } catch { msg("refer-msg", `Couldn't copy. Your code is ${r.code}.`, false); } };
    box.append(copy);
    if (r.invitedBy) { msg("invite-msg", `You joined with the code ${r.invitedBy}. Thank you!`); $<HTMLButtonElement>("invite-go").disabled = true; }
  })();
  $("refer-claim").addEventListener("click", async () => {
    const b = $<HTMLButtonElement>("refer-claim"); b.disabled = true; msg("refer-msg", "Checking…");
    const r = await send<{ state: string; added: number; pending: number }>({ type: "refer-claim" }); b.disabled = false;
    if (!r.ok) { msg("refer-msg", err(r.error), false); return; }
    if (r.state === "soon") msg("refer-msg", "Rewards start when Pro goes on sale. Your invites still count.");
    else if (r.state === "ready") { msg("refer-msg", `${plural(r.added, "month")} of Pro added. Thank you for spreading the word!`); void refresh(); void drawKey(); }
    else msg("refer-msg", r.pending ? `${plural(r.pending, "friend")} bought Pro. Your reward arrives 14 days after their payment.` : "No rewards yet. When a friend you invited buys Pro, you get a month of Pro free.");
  });
  const useCode = async () => {
    const r = await send<{ days: number; error?: string }>({ type: "invite-use", name: $<HTMLInputElement>("invite-in").value });
    if (!r.ok) { msg("invite-msg", INVITE_ERRORS[r.error ?? "bad"] ?? err(r.error), false); return; }
    msg("invite-msg", `Done: ${plural(r.days, "extra day")} of Pro added. Enjoy!`); $<HTMLButtonElement>("invite-go").disabled = true; void refresh();
  };
  $("invite-go").addEventListener("click", () => void useCode());
  $<HTMLInputElement>("invite-in").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); void useCode(); } });

  // schedules
  const drawSchedules = async () => {
    const [r, list] = await Promise.all([send<{ schedules: Schedule[]; max: number }>({ type: "schedule-list" }), send<{ sessions: Row[] }>({ type: "list" })]);
    const sel = $<HTMLSelectElement>("sched-session"); const keep = sel.value;
    sel.replaceChildren(new Option(translate("Pick a saved session…", LANG), ""), ...(list.sessions ?? []).filter((x) => x.kind !== "auto").map((x) => new Option(`${x.name} (${plural(x.tabs, "tab")})`, x.id)));
    sel.value = keep;
    const ul = $("sched-list"); ul.replaceChildren();
    if (!r.ok || !r.schedules.length) { const li = document.createElement("li"); li.className = "empty"; li.textContent = "No schedules yet."; ul.append(li); return; }
    for (const s of r.schedules) {
      const li = document.createElement("li"); li.className = "sched";
      const t = document.createElement("span"); t.className = "sched-text"; const b = document.createElement("b"); b.textContent = s.name; b.setAttribute("translate", "no");
      t.append(b, document.createTextNode(` · ${describeSchedule(s)}`));
      const del = document.createElement("button"); del.type = "button"; del.className = "danger"; del.textContent = "Remove"; del.setAttribute("aria-label", `Remove the schedule for ${s.name}`);
      del.onclick = async () => { if (!(await ask(`Remove the schedule for "${s.name}"? The saved session stays.`))) return; await send({ type: "schedule-delete", id: s.id }); msg("sched-msg", "Schedule removed. The saved session is still there."); void drawSchedules(); };
      li.append(t, del); ul.append(li);
    }
  };
  $("sched-form").addEventListener("submit", async (e) => {
    e.preventDefault(); const b = $<HTMLButtonElement>("sched-save"); if (b.disabled) return; b.disabled = true;
    const days = [...document.querySelectorAll<HTMLInputElement>("#sched-form .days input:checked")].map((x) => Number(x.value));
    const r = await send<{ schedule: Schedule }>({ type: "schedule-set", text: JSON.stringify({ sessionId: $<HTMLSelectElement>("sched-session").value, days, at: $<HTMLInputElement>("sched-at").value, closeAt: $<HTMLInputElement>("sched-close").value || undefined }) });
    b.disabled = false;
    if (!r.ok) { msg("sched-msg", err(r.error), false); return; }
    msg("sched-msg", `Scheduled: ${r.schedule.name}, ${describeSchedule(r.schedule)}. Keep the browser running at that time.`); track("schedule_added", { days: days.length, close: !!r.schedule.closeAt });
    void drawSchedules();
  });
  void drawSchedules();

  // starter packs
  const ul = $("packs");
  for (const p of PACKS) {
    const li = document.createElement("li"); li.className = `pack pack-${p.color}`;
    const h = document.createElement("b"); h.textContent = p.title; const about = document.createElement("span"); about.className = "hint"; about.textContent = `${p.about} · ${plural(p.tabs.length, "tab")}`;
    const add = document.createElement("button"); add.type = "button"; add.textContent = "Add"; add.setAttribute("aria-label", `Add the starter pack ${p.title}`);
    const open = document.createElement("button"); open.type = "button"; open.className = "secondary"; open.textContent = `Open here: ${p.title}`; // the pack name makes each button say which pack (a11y: the name is the visible text)
    const run = async (scope: string, b: HTMLButtonElement) => {
      b.disabled = true; const r = await send({ type: "pack-add", id: p.id, scope }); b.disabled = false;
      msg("packs-msg", r.ok ? `Added “${p.title}” to your saved sessions${scope === "open" ? " and opened it as a tab group" : ""}. Share it from there.` : err(r.error), r.ok);
      if (r.ok) { track("pack_added", { pack: p.id, open: scope === "open" }); void drawSchedules(); void refresh(); }
    };
    add.onclick = () => void run("", add); open.onclick = () => void run("open", open);
    const row = document.createElement("span"); row.className = "pack-row"; row.append(add, open);
    li.append(h, about, row); ul.append(li);
  }
}

// ---- v2.7 auto-group rules (idea from loilo/auto-group-tabs, MIT; our own code)
{
  let rules: GroupRule[] = [], on = false;
  const say = (text: string, good = true) => { const p = $("auto-msg"); p.textContent = text; p.classList.toggle("warn", !good); };
  const save = async (next: GroupRule[], nextOn: boolean) => {
    const r = await send<{ rules: GroupRule[]; on: boolean }>({ type: "autogroup-set", text: JSON.stringify({ rules: next, on: nextOn }) });
    if (!r.ok) { say(err(r.error), false); return false; }
    rules = r.rules; on = r.on; draw(); return true;
  };
  const draw = () => {
    $<HTMLInputElement>("auto-on").checked = on;
    const ul = $("auto-list"); ul.replaceChildren();
    if (!rules.length) { const li = document.createElement("li"); li.className = "empty"; li.textContent = "No rules yet."; ul.append(li); return; }
    for (const r of rules) {
      const li = document.createElement("li"); li.className = "sched";
      const t = document.createElement("span"); t.className = "sched-text";
      const b = document.createElement("b"); b.textContent = r.title; b.setAttribute("translate", "no");
      const sites = document.createElement("span"); sites.textContent = ` · ${r.sites.join(", ")}`; sites.setAttribute("translate", "no");
      t.append(b, sites);
      const del = document.createElement("button"); del.type = "button"; del.className = "danger"; del.textContent = "Remove"; del.setAttribute("aria-label", `Remove the rule ${r.title}`);
      del.onclick = async () => { if (await save(rules.filter((x) => x.id !== r.id), on)) say("Rule removed. Tabs already grouped stay as they are."); };
      li.append(t, del); ul.append(li);
    }
  };
  $<HTMLInputElement>("auto-on").addEventListener("change", async (e) => {
    const want = (e.target as HTMLInputElement).checked;
    if (await save(rules, want)) say(want ? (rules.length ? "On: new tabs from these sites join their group." : "On. Add a rule below.") : "Off: new tabs stay where they open.");
  });
  $("auto-form").addEventListener("submit", async (e) => {
    e.preventDefault(); const b = $<HTMLButtonElement>("auto-add"); if (b.disabled) return; b.disabled = true;
    const next = [...rules, { id: "", title: $<HTMLInputElement>("auto-title").value, color: $<HTMLSelectElement>("auto-color").value as GroupRule["color"], sites: $<HTMLInputElement>("auto-sites").value.split(",") }];
    const ok = await save(next, on || !rules.length); b.disabled = false;
    if (ok) { say(on ? "Rule added. New tabs from those sites join the group." : "Rule added."); $<HTMLInputElement>("auto-title").value = ""; $<HTMLInputElement>("auto-sites").value = ""; track("autogroup_added", { sites: next[next.length - 1]!.sites.length }); }
  });
  void (async () => { const r = await send<{ rules: GroupRule[]; on: boolean }>({ type: "autogroup-list" }); if (r.ok) { rules = r.rules; on = r.on; draw(); } })();
}
