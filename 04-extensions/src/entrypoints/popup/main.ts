import { daysLeft, shouldCheckIn } from "../../lib/feedback";
import type { ProState } from "../../lib/pay";
import { type GroupColor, restorable } from "../../lib/model";
import type { ShareGroup } from "../../lib/share";
import { openSharePanel } from "../../lib/share-ui";
import { wireRestore } from "../../lib/restore-ui";
import { favicon, hostOf, plural, type Row, relTime, renderSessions } from "../../lib/session-ui";
import { findOpen } from "../../lib/sites";
import { backupReminder, clock, quietStart } from "../../lib/tools";
import "./style.css"; import "./extras";   // v2.8 restore point line + Someday card
import { translate } from "../../lib/i18n";
import { startI18n } from "../../lib/i18n-dom"; import { countTo, reveal } from "../../lib/motion";
void startI18n().then((l) => { for (const o of document.querySelectorAll<HTMLOptionElement>("#snooze option, #focus option")) o.textContent = translate(o.textContent ?? "", l); });   // v0.6: Romanian (and later more) without touching the English text below

// Never throw: if the background is asleep or busy, callers get { ok: false } and show a plain message (UX pattern 20).
const send = <T = Record<string, unknown>>(msg: object) =>
  (browser.runtime.sendMessage(msg) as Promise<T & { ok: boolean; error?: string }>).catch(() => ({ ok: false, error: "Tab Lifeboat is busy. Try again." }) as T & { ok: boolean; error?: string });
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const n = (x: number) => x.toLocaleString("en-US");
const short = (s: string, max = 40) => (s.length > max ? `${s.slice(0, max)}…` : s);
/** v0.5 opt-in usage insights: the background drops anything not on the allow-list (lib/telemetry.ts). */
const track = (name: string, props: Record<string, unknown> = {}) => void send({ type: "track", name, text: JSON.stringify(props) });

// ---- toast: one line at the bottom with one action (Undo / Reopen), gone after 10 s
let toastT: ReturnType<typeof setTimeout> | undefined;
function toast(text: string, action?: { label: string; run: () => Promise<string | undefined> }) {
  $("toast-msg").textContent = text; const b = $<HTMLButtonElement>("toast-btn");
  b.hidden = !action; b.textContent = action?.label ?? "";
  b.onclick = action ? async () => { b.disabled = true; const done = await action.run(); b.disabled = false; b.hidden = true; $("toast-msg").textContent = done ?? "Done."; clearTimeout(toastT); toastT = setTimeout(() => { $("toast").hidden = true; }, 2500); } : null;
  $("toast").hidden = false; clearTimeout(toastT); toastT = setTimeout(() => { $("toast").hidden = true; }, 10_000);
}

// ---- saved sessions
async function refresh() {
  const r = await send<{ sessions: Row[] }>({ type: "list" });
  if (!r.ok) { $("list").replaceChildren(Object.assign(document.createElement("li"), { className: "empty", textContent: r.error || "Could not load. Close and open again." })); return; }
  const rows = r.sessions ?? [];
  countTo($("count"), rows.length, true);
  renderSessions($("list"), rows, {
    send, refresh, where: "popup", track, limit: 12,
    deleted: (row) => toast(`Deleted "${short(row.name)}".`, { label: "Undo", run: async () => { const x = await send({ type: "undelete", id: row.id }); await refresh(); return x.ok ? "Put back." : (x.error || "Could not undo."); } }),
  }, "No saved sessions yet. Tab Lifeboat also takes a snapshot every 5 minutes on its own."); reveal($("list"));
}

// ---- what to save: all tabs, this window, or the selected tabs. Counts come from the open tabs right now.
type Scope = "all" | "window" | "selected";
let scope: Scope = "all";
const counts: Record<Scope, number> = { all: 0, window: 0, selected: 0 };
async function countOpen() {
  try {
    const wins = await browser.windows.getAll({ populate: true, windowTypes: ["normal"] });
    const cur = await browser.windows.getLastFocused({ windowTypes: ["normal"] });
    const real = (w: (typeof wins)[number]) => (w.incognito ? [] : (w.tabs ?? []).filter((t) => t.url));
    counts.all = wins.reduce((a, w) => a + real(w).length, 0);
    const here = wins.find((w) => w.id === cur.id); counts.window = here ? real(here).length : 0;
    counts.selected = here ? real(here).filter((t) => t.highlighted).length : 0;
  } catch { /* counts stay 0; labels just drop the number */ }
  for (const k of ["all", "window", "selected"] as Scope[]) $(`c-${k}`).textContent = counts[k] ? n(counts[k]) : "";
  label();
}
function label() {
  const c = counts[scope];
  $("save").textContent = scope === "all" ? (c ? `Save ${plural(c, "tab")}` : "Save all tabs") : scope === "window" ? (c ? `Save window · ${n(c)}` : "Save this window") : (c ? `Save ${n(c)} selected` : "Save selected tabs");
  if (!$("save-msg").classList.contains("warn") && !$("save-msg").dataset.done) $("save-msg").textContent = scope === "selected" && c < 2   // v2.9: a fresh "Saved …" line stays
    ? "Tip: Ctrl-click or Shift-click tabs in the tab strip to select several." : SAVE_HINT;
}
const SAVE_HINT = $("save-msg").textContent ?? "";
for (const k of ["all", "window", "selected"] as Scope[]) $(`scope-${k}`).addEventListener("change", () => { scope = k; delete $("save-msg").dataset.done; label(); });

async function doSave(close: boolean) {
  const btns = [$<HTMLButtonElement>("save"), $<HTMLButtonElement>("save-close")]; for (const b of btns) b.disabled = true;
  const name = $<HTMLInputElement>("save-name").value.trim() || undefined;
  const r = await send<{ counts: { tabs: number; groups: number }; id?: string; closed?: number; session?: { id: string } }>({ type: close ? "save-close" : "save", scope, name });
  for (const b of btns) b.disabled = false;
  $("save-msg").classList.toggle("warn", !r.ok);
  if (!r.ok) { $("save-msg").textContent = r.error || "Could not save. Try again."; return; }
  const what = `${plural(r.counts.tabs, "tab")}${r.counts.groups ? ` in ${plural(r.counts.groups, "group")}` : ""}`;
  $("save-msg").textContent = close ? `Saved ${what} and closed ${n(r.closed ?? 0)}.` : `Saved ${what}. Nothing was closed.`; $("save-msg").dataset.done = "1";
  $<HTMLInputElement>("save-name").value = "";
  await refresh(); void countOpen();
  const id = r.id ?? r.session?.id;
  if (close && id && r.closed) toast(`Closed ${plural(r.closed, "tab")}. They're saved.`, { label: "Reopen", run: async () => { const x = await send<{ tabs: number }>({ type: "restore", id, scope: "here" }); return x.ok ? `Reopened ${plural(x.tabs, "tab")}.` : (x.error || "Could not reopen."); } });
}
$("save").addEventListener("click", () => void doSave(false));
$("save-close").addEventListener("click", () => void doSave(true));
$("save-name").addEventListener("keydown", (e) => { if ((e as KeyboardEvent).key === "Enter") $("save").click(); });

// ---- status chip, restart banner, stale warning, backup nudge
type BannerInfo = { kind: "restart" | "update" | "chrome-update"; id: string; tabs: number; missing: number; savedAt: number };
const BANNER_TEXT = { restart: "Chrome restarted.", update: "Tab Lifeboat was updated.", "chrome-update": "Chrome was updated." };
async function status() {
  const r = await send<{ lastSnapshot: number | null; lastFileAt: number | null; sessions: number; stale: number | null; banner: BannerInfo | null; healed?: number | null; planKind: "free" | "trial" | "pro"; trialEnds: number | null; insights: "yes" | "no" | null; installedAt: number | null }>({ type: "status" }); if (!r.ok) return;
  const quiet = quietStart(r.installedAt);   // v2.7 review: no asks or reminders in the first 3 days
  $("insights").hidden = quiet || r.insights !== null || r.sessions < 1;   // ask once the person has used it, not on first sight
  // v2.7 review: one "is it doing what you need?" after the first 3 days, so we learn why people stop
  const { checkinDone } = await browser.storage.local.get("checkinDone");
  $("checkin").hidden = !shouldCheckIn({ installedAt: r.installedAt, done: checkinDone === true, otherAsk: !$("insights").hidden || !$("rate").hidden });
  const left = daysLeft(r.trialEnds);
  $("trial").hidden = r.planKind === "pro" ? true : quiet || (r.planKind !== "trial" && !r.trialEnds);
  $("trial").textContent = r.planKind === "trial" ? `Pro trial · ${left} day${left === 1 ? "" : "s"} left · See what's included` : "Your Pro trial has ended · See Pro";
  // v2.4: a bought plan in its last days, a renewal still processing, or a plan that ended: said once, plainly, no countdown
  const lic = await send<ProState>({ type: "licence-status" });
  if (lic.ok && (lic.phase === "soon" || lic.phase === "grace" || lic.phase === "ended")) {
    const d = (t: number | null) => new Date(t ?? 0).toLocaleDateString(document.documentElement.lang || "en-GB", { day: "numeric", month: "short" });
    $("trial").hidden = false;
    $("trial").textContent = lic.phase === "soon" ? `Pro renews or ends on ${d(lic.endsAt)} · Details` : lic.phase === "grace" ? `Pro renewal processing · on until ${d(lic.graceUntil)}` : `Pro ended on ${d(lic.endsAt)} · See Pro`;
  }
  $("stale").hidden = r.stale == null; $("healed").hidden = !r.healed; if (r.healed) $("healed").textContent = r.healed === 1 ? "Your browser emptied Tab Lifeboat's storage, so 1 saved session was brought back from the spare copy." : `Your browser emptied Tab Lifeboat's storage, so ${r.healed} saved sessions were brought back from the spare copy.`;
  if (r.stale != null) $("stale-msg").textContent = `Auto-save hasn't run since ${clock(r.stale)}. Your saved sessions are fine; save now to be safe.`;
  $("auto").classList.toggle("bad", r.stale != null);
  const b = r.banner; $("banner").hidden = !b;
  if (b) {
    wireRestore($<HTMLButtonElement>("banner-restore"), $("banner-msg"), b.id, b.tabs, send, "Restore", () => {
      $("banner-dismiss").textContent = "Close"; void send({ type: "banner-dismiss" });
    });
    $("banner-msg").textContent = `${BANNER_TEXT[b.kind] ?? "Chrome restarted."} Your ${plural(b.tabs, "tab")} from ${clock(b.savedAt)} are safe.`;
  }
  const nudge = quiet ? null : backupReminder({ lastFileAt: r.lastFileAt, sessions: r.sessions });
  $("nudge").hidden = !nudge; $("nudge").textContent = nudge ? `${nudge} Download one in Backups & settings.` : "";
  // v2.9 review: the "Your tabs are safe" card repeated the Protected chip and pushed the restore list down; the chip says it
  $("auto-text").textContent = r.stale != null ? "Auto-save paused" : r.lastSnapshot ? `Protected · ${relTime(r.lastSnapshot)}` : "Auto-save on";
  $("auto").title = "Tab Lifeboat copies every open window, tab and group every 5 minutes.";
}
$("banner-dismiss").addEventListener("click", async () => { $("banner").hidden = true; await send({ type: "banner-dismiss" }); });
$("stale-save").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("stale-save"); b.disabled = true; b.textContent = "Saving…";
  const r = await send({ type: "snapshot" });
  b.disabled = false; b.textContent = "Save now";
  if (r.ok) { $("stale").hidden = true; void status(); void refresh(); } else $("stale-msg").textContent = `Could not save: ${r.error || "try again"}. Download a backup file in Backups & settings.`;
});

// ---- search every saved tab (title + address). "/" focuses, arrows move, Enter opens in a new tab, Esc clears.
type Hit = { url: string; title: string; sessionName: string; alsoIn: number; openId?: number; openWin?: number };
let searchT: ReturnType<typeof setTimeout> | undefined;
let hits: Hit[] = []; let pick = -1; let findT: ReturnType<typeof setTimeout> | undefined; let findSeq = 0;
const find = $<HTMLInputElement>("find"), hitList = $("hits");
function showHits(text?: string) {
  hitList.replaceChildren(); hitList.hidden = !find.value.trim(); find.setAttribute("aria-expanded", String(!hitList.hidden));
  if (text !== undefined) { const li = document.createElement("div"); li.className = "empty off"; li.setAttribute("role", "status"); li.textContent = text; hitList.append(li); return; }
  hits.forEach((h, i) => {
    const li = document.createElement("div"); li.id = `hit-${i}`; li.setAttribute("role", "option"); li.setAttribute("aria-selected", String(i === pick));
    if (!restorable(h.url)) li.classList.add("off");   // javascript:, file: … from an old import: shown, never opened
    const meta = document.createElement("div"); meta.className = "meta";
    const b = document.createElement("strong"); b.textContent = h.title || h.url;
    const sub = document.createElement("span"); sub.textContent = `${hostOf(h.url) || h.url} · ${h.sessionName}${h.alsoIn ? ` · +${n(h.alsoIn)} older` : ""}`;
    meta.append(b, sub); li.append(favicon(h.url), meta); li.onclick = () => openHit(i); hitList.append(li);
  });
  if (pick >= 0) { find.setAttribute("aria-activedescendant", `hit-${pick}`); document.getElementById(`hit-${pick}`)?.scrollIntoView({ block: "nearest" }); }
  else find.removeAttribute("aria-activedescendant");
}
function openHit(i: number) {
  const h = hits[i]; if (!h) return;
  if (h.openId !== undefined) {   // v2.1 quick switch: an open tab is brought to the front instead of opened again
    void browser.tabs.update(h.openId, { active: true }).then(() => (h.openWin !== undefined ? browser.windows.update(h.openWin, { focused: true }) : undefined)).then(() => { if (!inPanel) window.close(); }).catch(() => {});
    return;
  }
  if (restorable(h.url)) { track("tab_opened", { where: "popup" }); void browser.tabs.create({ url: h.url }); }
}
/** v2.1: open tabs matching the search come first ("Open now": Enter switches to them). Private windows are left out. */
async function openMatches(q: string): Promise<Hit[]> {
  try {
    const tabs = (await browser.tabs.query({})).filter((t) => !t.incognito && t.id !== undefined && t.windowId !== undefined && /^https?:/i.test(t.url ?? ""));
    return findOpen(tabs.map((t) => ({ id: t.id as number, windowId: t.windowId as number, title: t.title ?? "", url: t.url ?? "" })), q, 5)
      .map((h) => ({ url: h.url, title: h.title, sessionName: "Open now", alsoIn: 0, openId: h.id, openWin: h.windowId }));
  } catch { return []; }
}
find.addEventListener("input", () => {
  clearTimeout(findT); const q = find.value; const seq = ++findSeq;
  if (!q.trim()) { hits = []; pick = -1; showHits(); return; }
  findT = setTimeout(async () => {   // debounced; an older answer arriving late is ignored
    const [r, open] = await Promise.all([send<{ hits: Hit[] }>({ type: "search", text: q.slice(0, 200) }), openMatches(q.slice(0, 200))]);
    if (seq !== findSeq) return;
    hits = [...open, ...(r.ok ? (r.hits ?? []).slice(0, 50) : [])]; pick = hits.length ? 0 : -1;
    clearTimeout(searchT); searchT = setTimeout(() => track("searched", { where: "popup", hits: hits.length }), 1500);   // one event per search, not per key
    showHits(!r.ok ? (r.error || "Search is busy. Try again.") : hits.length ? undefined : "No matches");
  }, 150);
});
find.addEventListener("keydown", (e) => {
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (!hits.length) return; pick = (pick + (e.key === "ArrowDown" ? 1 : hits.length - 1)) % hits.length; showHits(); }
  else if (e.key === "Enter" && pick >= 0) { e.preventDefault(); openHit(pick); }
  else if (e.key === "Escape" && find.value) { e.preventDefault(); find.value = ""; find.dispatchEvent(new Event("input")); }
});
document.addEventListener("keydown", (e) => {
  const t = e.target as HTMLElement;
  if (e.key === "/" && !/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) { e.preventDefault(); find.focus(); }
});

// ---- footer
const openSettings = (hash = "") => void browser.tabs.create({ url: browser.runtime.getURL(`/options.html${hash}` as "/options.html") });
$("more").addEventListener("click", () => void browser.runtime.openOptionsPage());
$("settings").addEventListener("click", () => void browser.runtime.openOptionsPage());
$("import").addEventListener("click", () => openSettings("#import"));
// v0.5: our own feedback page (sent only when the person presses Send there)
const feedback = (topic = "") => void browser.tabs.create({ url: browser.runtime.getURL(`/feedback.html?from=popup${topic ? `&topic=${topic}` : ""}` as "/feedback.html") });
$("feedback").addEventListener("click", () => feedback());
$("rate-bad").addEventListener("click", async () => { $("rate").hidden = true; await send({ type: "rate-answer", name: "later" }); feedback("bug"); });
// v0.5 insights question: asked once, in the popup, never blocking anything
for (const [id, a] of [["insights-yes", "yes"], ["insights-no", "no"]] as const)
  $(id).addEventListener("click", async () => { $("insights").hidden = true; const r = await send({ type: "insights-set", name: a }); if (r.ok) toast(a === "yes" ? "Thank you! Change this any time in Backups & settings." : "No problem. Nothing is shared."); });
$("trial").addEventListener("click", () => openSettings("#pro"));
async function rateAsk() { const r = await send<{ ask: boolean }>({ type: "rate-ask" }); $("rate").hidden = !(r.ok && r.ask); }
for (const [id, a] of [["rate-yes", "rate"], ["rate-no", "later"]] as const)
  $(id).addEventListener("click", async () => { $("rate").hidden = true; await send({ type: "rate-answer", name: a }); });
void refresh(); void status(); void rateAsk(); void countOpen(); track("popup_opened");

// ---- v2.1 tidy tools. Every reply is plain words; nothing here can throw.
const inPanel = !browser.extension?.getViews?.({ type: "popup" }).includes(window);
if (inPanel) document.documentElement.classList.add("panel");
const sidePanel = (browser as unknown as { sidePanel?: { open(o: { windowId: number }): Promise<void> } }).sidePanel;
let winId: number | undefined; void browser.windows.getCurrent().then((w) => { winId = w.id; }).catch(() => {});
$("panel").hidden = inPanel || !sidePanel;
const toolsMsg = (text: string, good = true) => { $("tools-msg").textContent = text; $("tools-msg").classList.toggle("warn", !good); };
const whenBack = (at: number) => new Date(at).toLocaleString(undefined, { weekday: "short", hour: "numeric", minute: "2-digit" });
$<HTMLSelectElement>("snooze").addEventListener("change", async (e) => {
  const sel = e.target as HTMLSelectElement; const id = sel.value; if (!id) return;
  sel.disabled = true; const r = await send<{ wakeAt: number }>({ type: "snooze-add", id }); sel.disabled = false; sel.value = "";
  toolsMsg(r.ok ? `Snoozed. It comes back ${whenBack(r.wakeAt)}. Find it in Backups & settings.` : (r.error || "Could not snooze this tab."), r.ok);
});
$("group").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("group"); b.disabled = true; const r = await send<{ groups: number; tabs: number }>({ type: "group-sites" }); b.disabled = false;
  toolsMsg(!r.ok ? (r.error || "Could not group tabs.") : r.groups ? `Grouped ${plural(r.tabs, "tab")} into ${plural(r.groups, "group")} by site. Nothing was closed.` : "No site has 2 or more loose tabs in this window.", r.ok);
});
$("rest").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("rest"); b.disabled = true; const r = await send<{ rested: number }>({ type: "rest-now" }); b.disabled = false;
  toolsMsg(!r.ok ? (r.error || "Could not rest tabs.") : r.rested ? `Rested ${plural(r.rested, "tab")}. They stay in your tab strip and reload when you click them.` : "No other tabs to rest right now.", r.ok);
});
$("panel").addEventListener("click", () => {   // must run inside the click, so the window id was read when the popup opened
  if (!sidePanel || winId === undefined) { toolsMsg("This browser can't keep Tab Lifeboat on the side.", false); return; }
  void sidePanel.open({ windowId: winId }).then(() => window.close()).catch(() => toolsMsg("This browser can't keep Tab Lifeboat on the side.", false));
});

// ---- v2.2 spaces: switching saves this window's tabs into the space it was in (or a "Before switching" session),
// opens the other space here and only then closes the old tabs. Pinned tabs stay in every space.
type SpaceRow = { id: string; name: string; tabs: number };
const spaceMsg = (text: string, good = true) => { $("space-msg").textContent = text; $("space-msg").classList.toggle("warn", !good); };
async function spacesRefresh() {
  const r = await send<{ spaces: SpaceRow[]; active: string | null }>({ type: "space-list" }); if (!r.ok) return;
  $("space-list").replaceChildren(...(r.spaces ?? []).map((sp) => {
    const b = document.createElement("button"); b.type = "button"; b.className = "space-btn"; b.setAttribute("aria-pressed", String(sp.id === r.active));
    b.textContent = sp.name; b.setAttribute("translate", "no"); b.title = plural(sp.tabs, "tab");
    b.onclick = async () => {
      if (sp.id === r.active) { spaceMsg(`You're in ${sp.name}.`); return; }
      for (const x of $("space-list").querySelectorAll("button")) (x as HTMLButtonElement).disabled = true;
      const s2 = await send<{ name: string; saved: string | null; tabs: number }>({ type: "space-switch", id: sp.id });
      spaceMsg(!s2.ok ? (s2.error || "Could not switch.") : s2.saved ? `Switched to ${s2.name}. What you had open (${plural(s2.tabs, "tab")}) is saved in "${s2.saved}".` : `Switched to ${s2.name}.`, s2.ok);
      await spacesRefresh(); void refresh();
    };
    return b;
  }));
}
async function spaceAdd() {
  const name = $<HTMLInputElement>("space-name").value.trim();
  const r = await send<{ name: string; tabs: number }>({ type: "space-new", name });
  spaceMsg(r.ok ? `Saved this window as the space "${r.name}" (${plural(r.tabs, "tab")}). Switch between spaces with one click.` : (r.error || "Could not save the space."), r.ok);
  if (r.ok) { $<HTMLInputElement>("space-name").value = ""; await spacesRefresh(); void refresh(); }
}
$("space-add").addEventListener("click", () => void spaceAdd());
$<HTMLInputElement>("space-name").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); void spaceAdd(); } });
void spacesRefresh();

// ---- v2.7 share the tab group you're in (or the whole window when the tab isn't in a group)
$("share").addEventListener("click", async () => {
  if ($("share-box").childElementCount) { $("share-box").replaceChildren(); return; }
  const [active] = await browser.tabs.query(inPanel ? { active: true, lastFocusedWindow: true } : { active: true, currentWindow: true });
  if (!active?.windowId) { toolsMsg("Open a normal browser window first.", false); return; }
  const gid = active.groupId !== undefined && active.groupId >= 0 ? active.groupId : null;
  const tabs = await browser.tabs.query(gid !== null ? { groupId: gid } : { windowId: active.windowId });
  let name = "", groups: ShareGroup[];
  if (gid !== null) {
    const g = await browser.tabGroups.get(gid).catch(() => null); name = g?.title || "Tab group";
    groups = [{ title: g?.title ?? "", color: (g?.color ?? "grey") as GroupColor, tabs: tabs.map((t) => ({ url: t.url ?? "", title: t.title ?? "" })) }];
  } else {
    // the window, keeping its tab groups in order
    const meta = new Map<number, { title: string; color: GroupColor }>();
    for (const t of tabs) if (t.groupId !== undefined && t.groupId >= 0 && !meta.has(t.groupId)) { const g = await browser.tabGroups.get(t.groupId).catch(() => null); meta.set(t.groupId, { title: g?.title ?? "", color: (g?.color ?? "grey") as GroupColor }); }
    groups = []; let last: number | undefined = -2;
    for (const t of tabs) { const id = t.groupId ?? -1; if (id !== last) { const m = meta.get(id); groups.push({ title: m?.title ?? "", color: m?.color ?? "", tabs: [] }); last = id; } groups[groups.length - 1]!.tabs.push({ url: t.url ?? "", title: t.title ?? "" }); }
    name = "My tabs";
  }
  track("share_opened", { where: "popup", group: gid !== null });
  await openSharePanel({ name, groups }, { send, track, into: $("share-box"), onClose: () => { $("share-box").replaceChildren(); $("share").focus(); } });
});

// ---- v2.7 focus timer (Pro): the tab group you're in (or this window) gets N minutes, then it is saved and closed
async function focusShow() {
  const r = await send<{ focus: { label: string; minutes: number } | null; left: number }>({ type: "focus-status" });
  const on = r.ok && !!r.focus; $("focus-line").hidden = !on; $<HTMLSelectElement>("focus").hidden = on;
  if (on) $<HTMLDetailsElement>("more-tools").open = true;   // a running timer is never hidden
  if (on && r.focus) $("focus-text").textContent = `Focus on ${r.focus.label}: ${r.left} min left. Then it's saved and closed.`;
}
$<HTMLSelectElement>("focus").addEventListener("change", async (e) => {
  const sel = e.target as HTMLSelectElement; const min = sel.value; if (!min) return;
  sel.disabled = true; const r = await send<{ focus: { label: string } }>({ type: "focus-start", name: min }); sel.disabled = false; sel.value = "";
  if (!r.ok && r.error === "pro") { toolsMsg("The focus timer is part of Pro. Your free trial or Pro turns it on.", false); return; }
  toolsMsg(r.ok ? `Focus started on ${r.focus.label}. When the time is up it's saved, then closed. Nothing is lost.` : (r.error || "Could not start the timer."), r.ok);
  void focusShow();
});
$("focus-end").addEventListener("click", async () => { await send({ type: "focus-stop", name: "now" }); toolsMsg("Saved and closed. Restore it any time from Saved sessions."); void focusShow(); void refresh(); });
$("focus-cancel").addEventListener("click", async () => { await send({ type: "focus-stop" }); toolsMsg("Timer stopped. Your tabs stay open."); void focusShow(); });
void focusShow();

// v2.7 review: "More tools" stays as the person left it (closed for a new user, so the saved list is in view)
{
  const d = $<HTMLDetailsElement>("more-tools");
  void browser.storage.local.get("toolsOpen").then(({ toolsOpen }) => { if (toolsOpen === true) d.open = true; }).catch(() => {});
  d.addEventListener("toggle", () => { void browser.storage.local.set({ toolsOpen: d.open }).catch(() => {}); });
}

// v2.7 review: the one-time check-in. "Not really" opens the feedback form; either answer hides it for good.
for (const [btn, no] of [["checkin-yes", false], ["checkin-no", true]] as const)
  $(btn).addEventListener("click", () => { $("checkin").hidden = true; void browser.storage.local.set({ checkinDone: true }).catch(() => {}); if (no) feedback("other"); });
