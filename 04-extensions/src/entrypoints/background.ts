import { withNote } from "../lib/notes";
import { backupFileName, backupSet, keepRestored, parseBackup, toBackup } from "../lib/backup";
import { captureAll, lazyAtFor, restore, stamp } from "../lib/capture";
import { baseline, diffTabs, SINCE, type Since } from "../lib/diff";
import { isSpace, leaveWrites, MAX_SPACES, openPart, planLeave, SPACE_SOURCE, spaceNameIssue } from "../lib/spaces";
import { cleanPulled, isDeviceId, newDeviceId, syncable, toPull } from "../lib/sync";
import { DRIVE_SCOPE, type DriveDeps, DriveError, deviceName, download as driveDownload, driveFileName, list as driveList, pack, remove as driveRemove, sha256, toPrune, unpack, upload as driveUpload, verifyBackup } from "../lib/drive";
import { authUrl, needsWebFlow, parseRedirect, randomState, type WebToken } from "../lib/oauth";
import { ARCHIVE_CHOICES, archiveName, type LiveTab, REST_CHOICES, toArchive, toRest } from "../lib/rest";
import { groupBySite, groupTitle } from "../lib/sites";
import { addSnooze, cleanSnoozed, dueNow, nextWake, openDue, SNOOZE_CHOICES, type SnoozeChoice, type Snoozed, wakeTime } from "../lib/snooze";
import { fromStored, isLocked as isLockedBytes, keyFor, LockedError, newVault, passphraseIssue, toStored, type VaultKey } from "../lib/vault";
import { answerRating, daysLeft, RATE_DEFAULT, type RateState, STORE_REVIEW_URL, shouldAskRating, TRIAL_DAYS, trialActive, UNINSTALL_PAGE } from "../lib/feedback";
import { supported, translate } from "../lib/i18n";
import { detectAndParse, newImports, sessionsOf } from "../lib/importers";
import { changedSince, isEmpty, mergeSessions, moveTab, removeTab, tabAt, version } from "../lib/edit";
import { toBookmarksHtml, exportName, toCsv, toMarkdown, toUrlList } from "../lib/export";
import { checkMsg, errorText, fromUs } from "../lib/messages";
import { usageOf } from "../lib/usage";
import { installPoints, pointsMsg } from "../lib/points-bg";
import { appClear, appDaily, appHandoff, appPro, appRestore, appStatus } from "../lib/apppay-bg"; import { healedNote, syncSpare } from "../lib/spare";
import { damagedCount } from "../lib/points"; import { lastProEnd, notePaid, notePastEnd } from "../lib/pro-end"; import { ageNow } from "../lib/age-clock";
import { LICENCE_TEXT, publicJwk, verifyLicence, parseLicence } from "../lib/licence";
import { DODO_KEY, externalKey, externalShare, LICENCE_API, proState, refreshDue, replaces } from "../lib/pay";
import { backoffMs, batchBody, bucket, clean, cleanFeedback, enqueue, failWord, FLUSH_AT, POSTHOG, post, type Queued } from "../lib/telemetry"; import { hasConsent, isFirefox } from "../lib/consent";
import { CAPS, clip, countTabs, fingerprint, iconUrls, newId, restorable, safeUrl, sameKey, type SavedTab, type SavedWindow, type Session } from "../lib/model";
import { applyEdit, deleteForever, emptyTrash, getSession, undoEdit, LIMITS, listSessions, listTrash, pruneAuto, purgeTrash, putSession, restoreAll, trashAll, trashCopy, trashSession, undeleteSession } from "../lib/store";
import { decodeShare, shareToSession } from "../lib/share";
import { applyInvite, cleanCode, newSecret, REF_API, refCode, SECRET_RE } from "../lib/refer";
import { checkSchedule, type Focus, focusLeft, nextAt, type Schedule, SCHEDULES } from "../lib/schedule";
import { PACKS } from "../lib/packs";
import { closedSession, closingCopy, type Live, mergeWindows, noteTabClose, shrinkOf, upsertLive } from "../lib/closed";
import { checkRules, type GroupRule, ruleFor } from "../lib/autogroup";
import { BANNER_DAYS, type Banner, type BannerKind, backupDue, bannerSession, clock, findDuplicates, findStale, missingTabs, type OpenTab, searchTabs, skippedPart, staleSince, tabTimeline, upgradeNudge } from "../lib/tools";

export const SNAPSHOT_MINUTES = 5;

/** v0.5: "pro" when a licence is stored OR the 14-day Pro trial is running. planInfo says which.
 *  v0.8 (hacker checklist, 12 Dec 2026): "pro" only for a licence key signed by Kalpa Labs (lib/licence.ts); the old
 *  hand-settable "plan: pro" flag no longer counts. The check is cached per key for an hour (WebCrypto verify is cheap,
 *  but planInfo runs on every message). */
const LICENCE_PUB = publicJwk(import.meta.env.WXT_LICENCE_PUBLIC_KEY);
let licCache: { key: string; at: number; ok: boolean } | null = null;
async function licenceOk(key: unknown, now: number): Promise<boolean> {
  if (typeof key !== "string" || !key) return false;
  if (licCache && licCache.key === key && now - licCache.at < 36e5) return licCache.ok;
  const ok = (await verifyLicence(key, LICENCE_PUB, now)).ok;
  licCache = { key, at: now, ok };
  return ok;
}
async function planInfo(now = Date.now()): Promise<{ kind: "free" | "trial" | "pro"; trialEnds: number | null }> {
  const { licence, trialEnds } = await browser.storage.local.get(["licence", "trialEnds"]);
  const ends = num(trialEnds);
  return { kind: (await licenceOk(licence, now)) || (await appPro(appDeps)) ? "pro" : trialActive(ends, now) ? "trial" : "free", trialEnds: ends };
}
const appDeps = { get store() { return browser.storage.local as never; }, thanks: () => celebrate(), allowed: () => hasConsent("pay") };   // v2.9 app checkout (lib/apppay-bg.ts)
// v2.9 spare copy in storage.local, refreshed 3 s after any change, healing the session list if it was emptied (lib/spare.ts)
const spareNow = () => syncSpare({ get store() { return browser.storage.local as never; }, list: listSessions, trash: () => listTrash(), restoreAll }).catch(() => 0);   // before a forever-delete too
let spareT: ReturnType<typeof setTimeout> | undefined; const spareSoon = () => { spareT ??= setTimeout(() => { spareT = undefined; void spareNow(); }, 3000); };   // at most one run per 3 s
async function plan(): Promise<"free" | "pro"> { return (await planInfo()).kind === "free" ? "free" : "pro"; }
const pointDeps = { br: browser, plan, proEnded: () => proUntil(), boot: () => bootAt(), banner: (at: number) => setBanner("restart", at) }; const ageClock = () => ageNow(browser.storage.local as never, Date.now());   // v2.8.1: lib/pro-end.ts, lib/age-clock.ts
/** v2.4 payments: where the stored licence stands (lib/pay.ts). An expired key still says when it ended. */
async function licenceStatus(now = Date.now()) {
  const { licence } = await browser.storage.local.get("licence");
  if (typeof licence !== "string" || !licence) return (await appStatus(appDeps)) ?? proState(null, now);
  const r = await verifyLicence(licence, LICENCE_PUB, now);
  if (r.ok) return proState(r.licence, now);
  return r.reason === "expired" ? proState(parseLicence(licence)?.payload ?? null, now) : proState(null, now);
}
/** v2.6: renewals and refunds. A weekly or monthly key is swapped for the newest one our server signed after Dodo
 *  renewed the plan; a refunded or charged-back purchase ends Pro here. Only the key is sent (licence id, plan, dates).
 *  No key, or no public key in this build: no request at all. */
async function refreshLicence(now = Date.now()) {
  if (!LICENCE_PUB) return;
  const { licence, licCheckAt } = await browser.storage.local.get(["licence", "licCheckAt"]);
  if (typeof licence !== "string" || !licence) return;
  const lic = parseLicence(licence)?.payload ?? null;
  if (!refreshDue(lic, num(licCheckAt), now)) return;
  await browser.storage.local.set({ licCheckAt: now });
  const r = (await fetch(LICENCE_API, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ key: licence }), signal: AbortSignal.timeout(15000), credentials: "omit", cache: "no-store" })
    .then((x) => (x.ok ? x.json() : null)).catch(() => null)) as { state?: string; key?: unknown } | null;
  if (!r || !lic) return;
  if (r.state === "revoked") { await browser.storage.local.remove("licence"); await browser.storage.local.set({ licenceRevokedAt: now }); licCache = null; return; }
  if (r.state === "newer" && typeof r.key === "string") {
    const v = await verifyLicence(r.key, LICENCE_PUB, now);
    if (v.ok && replaces(lic, v.licence)) { await browser.storage.local.set({ licence: r.key }); licCache = null; }   // quiet: a renewal needs no message
  }
}
/** Snapshots and restore points made while Pro was on (trial or paid) are kept after it ends: the end of the last Pro
 *  period that is over (lib/pro-end.ts). Promised on the Pro card: "nothing you saved is deleted". */
async function proUntil(now = Date.now()): Promise<number> {
  const info = await planInfo(now); const seen = await notePaid(browser.storage.local as never, info.kind === "pro", now);
  return lastProEnd(info.trialEnds, await licenceStatus(now), seen, now);
}
/** The moment a key is accepted: a tick on the icon and the "Payment complete" page, straight away. */
async function celebrate() {
  await browser.action.setBadgeText({ text: "✓" }).catch(() => {}); await browser.action.setBadgeBackgroundColor({ color: "#1D3A25" }).catch(() => {});
  setTimeout(() => { void setBadge(null).catch(() => {}); }, 6000);
  await browser.tabs.create({ url: browser.runtime.getURL("/thanks.html" as "/options.html"), active: true }).catch(() => {});
  void track("pro_activated", {});
}

/** Storage can hold anything (an old version, a bad write): read numbers through this, never trust the type. */
const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : null);

async function snapshot() {
  await bootAt(); const s = await captureAll(browser, "auto");   // v2.8.1: this run's start is noted before its first snapshot, so a crash's tabs stay "before"
  // v2.3: a window of only new-tab, settings or our own pages is nothing to keep (a backup file could not restore it either)
  const empty = !s.windows.some((w) => w.tabs.some((t) => safeUrl(t.url)));
  // v0.5.1: nothing changed since the last snapshot (same tabs, pins, groups) → don't store a copy; it's still protected
  const fp = fingerprint(s); const { lastSnapFp } = await browser.storage.local.get("lastSnapFp");
  const prev = lastSnapFp && typeof lastSnapFp === "object" ? (lastSnapFp as { id?: unknown; fp?: unknown }) : null;
  // …and that stored snapshot must still be an untouched automatic one (editing or starring it makes it the person's own)
  const last = !empty && prev?.fp === fp && typeof prev.id === "string" ? await getSession(prev.id) : undefined;
  if (last && last.kind === "auto" && fingerprint(last) === fp) {
    // v2.3: thinning is by age, so it runs even when nothing changed (a still window for hours must not keep every 5-minute copy)
    await pruneAuto(await plan(), Date.now(), [...(await keepIds()), last.id], await proUntil(), await ageClock());
    await browser.storage.local.set({ lastSnapshot: Date.now(), lastAutoRun: Date.now() }); await setBadge(null); return null;
  }
  if (!empty) {
    await putSession(s); await browser.storage.local.set({ lastSnapFp: { id: s.id, fp } });
    await pruneAuto(await plan(), Date.now(), [...(await keepIds()), s.id], await proUntil(), await ageClock());   // never the copy just made
    await browser.storage.local.set({ lastSnapshot: s.createdAt }); // shown in the popup: proof backups happen
  }
  else await pruneAuto(await plan(), Date.now(), await keepIds(), await proUntil(), await ageClock());   // thinning is by age: it runs with nothing to save too
  await browser.storage.local.set({ lastAutoRun: Date.now() });   // ran fine (even with nothing to save): clears the stale warning
  await setBadge(null); spareSoon();
  return empty ? null : s;
}

// ---- v0.3 Group A: stale-snapshot warning, restart/update banner
const ALARMS: Record<string, number> = { snapshot: SNAPSHOT_MINUTES, "daily-backup": 60, "drive-backup": 60, "tab-rest": 5 };
/** Recreate any alarm that went missing (the usual reason auto-save silently stops). Existing alarms keep their schedule. */
async function ensureAlarms() {
  for (const [name, every] of Object.entries(ALARMS)) { const a = await browser.alarms.get(name); if (!a || a.scheduledTime > Date.now() + 2 * every * 60_000) await browser.alarms.create(name, { periodInMinutes: every }); }   // v2.8.1: also one stuck in the future after the clock was put right
}
/** When this browser run started (storage.session is wiped when the browser closes). */
async function bootAt(): Promise<number> {
  const v = num((await browser.storage.session.get("bootAt").catch(() => ({} as Record<string, unknown>))).bootAt);
  if (v !== null) return v;
  const now = Date.now(); await browser.storage.session.set({ bootAt: now }).catch(() => {}); return now;
}
async function setBadge(since: number | null) {
  const a = browser.action; if (!a) return;
  await a.setBadgeText({ text: since === null ? "" : "!" });
  if (since !== null) await a.setBadgeBackgroundColor({ color: "#B13A2D" });
  await a.setTitle({ title: since === null ? "Tab Lifeboat" : `Auto-save hasn't run since ${clock(since)}` });
}
/** Stale = no automatic run for 3 intervals while the browser was open. First try to heal it (alarms back, one snapshot
 *  now); the "!" badge and the popup line stay only if that fails too. Returns the time it last ran, or null when fine. */
async function health(): Promise<number | null> {
  const st = await browser.storage.local.get(["lastAutoRun", "lastSnapshot"]);
  const since = staleSince({ lastRun: num(st.lastAutoRun) ?? num(st.lastSnapshot), bootAt: await bootAt(), now: Date.now(), everyMin: SNAPSHOT_MINUTES });
  if (since === null) return null;
  await ensureAlarms().catch(() => {});
  try { await snapshot(); return null; } catch { await setBadge(since).catch(() => {}); return since; }
}
let healthAt = 0;
const healthSoon = () => { const now = Date.now(); if (now - healthAt > 60_000) { healthAt = now; void health().catch(() => {}); } };

const BANNER_KINDS: BannerKind[] = ["restart", "update", "chrome-update"];
async function readBanner(now = Date.now()): Promise<Banner | null> {
  const b = (await browser.storage.local.get("banner")).banner as Partial<Banner> | null | undefined;
  if (!b || !BANNER_KINDS.includes(b.kind as BannerKind) || num(b.at) === null || typeof b.id !== "string") return null;
  return now - (b.at as number) > BANNER_DAYS * 864e5 ? null : (b as Banner);
}
// v2.8.1 (fourth check): also the newest snapshot from before this browser run, so a start left undone can't lose it
const keepIds = async () => { const b = await readBanner(); const pre = bannerSession(await listSessions(), await bootAt()); return [...(b ? [b.id] : []), ...(pre ? [pre.id] : [])]; };
/** Remember which snapshot was taken just before Chrome restarted or updated. Never opens a tab by itself. */
async function setBanner(kind: BannerKind, at: number) {
  const s = bannerSession(await listSessions(), at);
  await browser.storage.local.set({ banner: s ? { kind, at, id: s.id } : null });
}
async function bannerInfo() {
  const b = await readBanner(); if (!b) return null;
  const s = await getSession(b.id); if (!s) return null;
  const missing = missingTabs(s, (await browser.tabs.query({})).map((t) => t.url ?? ""));
  return missing ? { kind: b.kind, id: b.id, tabs: countTabs(s).tabs, missing, savedAt: s.createdAt } : null;   // all open again: nothing to offer
}
// ---- v0.3 Group B: edits with Undo. The old copies stay in memory for the Undo window (the page shows Undo for 8 s).
// The undo copy lives in storage.session (survives the worker stopping); memory only if it is too big for that (10 MB).
const UNDO_MS = 10_000;
type LastEdit = { at: number; prev: Session[]; trashed: string[] };
let lastEdit: LastEdit | null = null;
async function edit(prev: Session[], puts: Session[], trashed: string[] = [], undoable = true) {
  const now = Date.now();   // every hand edit stamps updatedAt (never equal to the version the page saw)
  puts = puts.map((p) => { const was = prev.find((x) => x.id === p.id); return { ...p, updatedAt: Math.max(now, was ? version(was) + 1 : now) }; });
  await applyEdit(puts, trashed);
  if (!undoable) return { ok: true, trashed: trashed.length > 0 };   // Star and quick Rename in the list don't replace the editor's Undo
  lastEdit = { at: Date.now(), prev, trashed };
  await browser.storage.session.set({ lastEdit }).then(() => { lastEdit = null; }, () => browser.storage.session.remove("lastEdit").catch(() => {}));
  return { ok: true, trashed: trashed.length > 0 };
}
async function takeLastEdit(): Promise<LastEdit | null> {
  const e = lastEdit ?? ((await browser.storage.session.get("lastEdit").catch(() => ({} as Record<string, unknown>))).lastEdit as LastEdit | undefined) ?? null;
  lastEdit = null; await browser.storage.session.remove("lastEdit").catch(() => {});
  return e && num(e.at) !== null && Array.isArray(e.prev) && Array.isArray(e.trashed) ? e : null;
}

/** Plain-English error for a reply; a full disk also lights the icon with the reason (hardening 2.8). */
function plainError(e: unknown): string {
  if (e instanceof DriveError) return e.message;
  const { text, diskFull } = errorText(e);
  if (diskFull) { void browser.action?.setBadgeText({ text: "!" }).catch(() => {}); void browser.action?.setTitle({ title: text }).catch(() => {}); }
  return text;
}
// ---- v0.3 Group C: save this window / selected tabs, from the popup, the toolbar-icon menu and a keyboard shortcut
type Scope = "all" | "window" | "selected";
async function saveScoped(scope: Scope, name?: string, windowId?: number) {
  const only = scope === "all" ? undefined : { windowId: windowId ?? (await browser.windows.getLastFocused({ windowTypes: ["normal"] })).id ?? -1, selected: scope === "selected" };
  const stored: Stored[] = [];
  const s = await captureAll(browser, "manual", name, only, stored);
  const counts = countTabs(s);
  if (!counts.tabs) throw new Error(scope === "selected" ? "No tabs selected. Ctrl-click or Shift-click tabs first." : "No tabs to save in this window.");
  await putSession(s);
  return { session: s, counts, only, stored };
}
type Stored = { id: number; url: string; pinned: boolean; windowId: number };
/** v0.4 "Save and close" (OneTab's memory saver): after the save is safely written, close the saved tabs.
 *  v0.7: closes exactly the tabs that went into the save AND can be reopened (web pages). Local files, chrome:// and
 *  other extensions' pages, pinned tabs, our own pages, and anything opened meanwhile all stay open.
 *  A window that would be left empty keeps one new tab, so no window disappears. */
async function closeSaved(stored: Stored[], focusWin?: number, savedId?: string): Promise<number> {
  const own = browser.runtime.getURL("/");
  const go = stored.filter((t) => !t.pinned && restorable(t.url) && !t.url.startsWith(own));
  if (!go.length) return 0;
  const closing = new Set(go.map((t) => t.id));
  const focus = focusWin ?? (await browser.windows.getLastFocused({ windowTypes: ["normal"] })).id;
  const wins = await browser.windows.getAll({ populate: true, windowTypes: ["normal"] });
  const emptied = wins.filter((w) => w.id !== undefined && (w.tabs ?? []).length > 0 && (w.tabs ?? []).every((t) => t.id !== undefined && closing.has(t.id))).map((w) => w.id as number);
  // Like OneTab: the window you were in shows the saved list (with Restore at the top), so the tabs are one tap away.
  // v2.7 review: the popup closes when its tabs do, so its "Reopen" toast was never seen. The page that opens now says
  // what happened at the top, with one "Reopen them" button (options #saved=<id>).
  if (focus !== undefined) await browser.tabs.create({ windowId: focus, url: browser.runtime.getURL(`/options.html#${savedId && /^[\w-]{1,64}$/.test(savedId) ? `saved=${savedId}` : "sessions"}`), active: true });
  for (const id of emptied) if (id !== focus) await browser.tabs.create({ windowId: id, active: true });
  const alive = new Set(wins.flatMap((w) => (w.tabs ?? []).map((t) => t.id)));
  const ids = go.map((t) => t.id).filter((id) => alive.has(id));
  if (ids.length) await browser.tabs.remove(ids);
  return ids.length;
}
let lastQuickSave = 0;
/** Menu and shortcut saves: ignored if repeated within 2 s; result shown on the icon (text, not colour alone). */
async function quickSave(scope: Scope, windowId?: number, where: "menu" | "shortcut" = "menu", close = false) {
  const now = Date.now(); if (now - lastQuickSave < 2000) return; lastQuickSave = now;
  try {
    const { counts, stored, only, session } = await saveScoped(scope, undefined, windowId);
    // v2.4 shortcut "Save and close this window": saved first (above), so the list's Reopen brings every tab back
    if (close) await closeSaved(stored, only?.windowId, session.id);
    void track("saved", { scope, where, ...counts });
    await browser.action.setBadgeText({ text: "✓" }); await browser.action.setBadgeBackgroundColor({ color: "#1D3A25" });
    await browser.action.setTitle({ title: `Saved ${counts.tabs} tab${counts.tabs === 1 ? "" : "s"}` });
    setTimeout(() => { void setBadge(null).then(() => health()).catch(() => {}); }, 2500);
  } catch (e) {
    const text = plainError(e); await browser.action.setBadgeText({ text: "!" }).catch(() => {}); await browser.action.setTitle({ title: text }).catch(() => {});
  }
}
// ---- v2.1: Tab rest + auto-archive (lib/rest.ts), snooze (lib/snooze.ts), group by site (lib/sites.ts)
async function restCfg(): Promise<{ rest: number; archive: number }> {
  const r = (await browser.storage.local.get(["restMinutes", "archiveHours"])) as { restMinutes?: unknown; archiveHours?: unknown };
  return { rest: (REST_CHOICES as readonly unknown[]).includes(r.restMinutes) ? (r.restMinutes as number) : 0,
    archive: (ARCHIVE_CHOICES as readonly unknown[]).includes(r.archiveHours) ? (r.archiveHours as number) : 0 };
}
async function liveTabs(): Promise<LiveTab[]> {
  return (await browser.tabs.query({})).filter((t) => t.id !== undefined && t.windowId !== undefined && !!t.url).map((t) => ({
    id: t.id as number, windowId: t.windowId as number, url: t.url as string, title: t.title ?? "", active: !!t.active, pinned: !!t.pinned,
    audible: !!t.audible, discarded: !!t.discarded, autoDiscardable: t.autoDiscardable, lastAccessed: (t as { lastAccessed?: number }).lastAccessed,
    groupId: t.groupId, incognito: t.incognito }));
}
let resting: Promise<unknown> | null = null;   // one run at a time (alarm + button)
/** Archive (Pro, off by default) saves first, then closes; rest unloads idle tabs, never closes them.
 *  now=true: the "Rest other tabs now" button: every tab except the one in front, pinned or playing sound. */
async function tabRest(now = false): Promise<{ rested: number; archived: number }> {
  const t0 = Date.now(); const cfg = await restCfg(); let tabs = await liveTabs(); let archived = 0;
  if (!now && cfg.archive > 0 && (await plan()) === "pro") {
    const old = toArchive(tabs, t0, cfg.archive);
    if (old.length) {
      const wins = new Map<number, SavedTab[]>(); const kept: number[] = [];   // v2.8.1: only tabs that were stored are closed
      for (const t of old) { const u = safeUrl(t.url); if (!u) continue; kept.push(t.id); const w = wins.get(t.windowId) ?? []; w.push({ url: u, title: clip(t.title, CAPS.title) || u }); wins.set(t.windowId, w); }
      const session: Session = { id: newId(), name: archiveName(t0), createdAt: t0, kind: "manual", source: "archive", windows: [...wins.values()].map((x) => ({ tabs: x, groups: [] })) };
      await putSession(session);   // saved before anything closes: an archive can never lose a tab
      await browser.tabs.remove(kept).catch(() => { /* retried */ });
      archived = kept.length; const gone = new Set(kept); tabs = tabs.filter((t) => !gone.has(t.id));
    }
  }
  const ids = toRest(tabs, t0, now ? 1e-9 : cfg.rest); let rested = 0;
  for (const id of ids) { try { if (await browser.tabs.discard(id)) rested++; } catch { /* closed meanwhile, or the browser refused */ } }
  return { rested, archived };
}
const restOnce = (now = false) => {
  if (!resting) resting = tabRest(now).finally(() => { resting = null; });
  return resting as Promise<{ rested: number; archived: number }>;
};

async function snoozedList(): Promise<Snoozed[]> { return cleanSnoozed((await browser.storage.local.get("snoozed")).snoozed); }
async function scheduleSnooze(list: Snoozed[]) {
  const n = nextWake(list);
  if (n === null) await browser.alarms.clear("snooze"); else await browser.alarms.create("snooze", { when: Math.max(n, Date.now() + 1000) });
}
let snoozeLock: Promise<unknown> = Promise.resolve();   // storage read-modify-write one at a time
const withSnooze = <T>(f: () => Promise<T>): Promise<T> => { const r = snoozeLock.then(f, f); snoozeLock = r.catch(() => {}); return r; };
async function snoozeTab(tabId: number, choice: SnoozeChoice): Promise<number> {
  return withSnooze(async () => {
    const t = await browser.tabs.get(tabId);
    if (t.incognito) throw new Error("Private tabs can't be snoozed.");
    const now = Date.now(); const s: Snoozed = { id: newId(), url: t.url ?? "", title: clip(t.title, CAPS.title) || (t.url ?? ""), wakeAt: wakeTime(choice, now), at: now };
    const list = addSnooze(await snoozedList(), s);
    await browser.storage.local.set({ snoozed: list }); await scheduleSnooze(list);   // stored before the tab closes
    await browser.tabs.remove(tabId).catch(() => {});
    return s.wakeAt;
  });
}
const openSnoozed = (items: Snoozed[], active = false) => openDue(browser as never, items, active);   // v2.8.1: returns what really opened
/** Opens every tab whose time has come (also after the browser was closed at that time). */
function wakeSnoozed(): Promise<number> {
  return withSnooze(async () => {
    const now = Date.now(); const list = await snoozedList(); const due = dueNow(list, now);
    const opened = due.length ? await openSnoozed(due) : new Set<string>();
    const rest = list.filter((s) => !opened.has(s.id)); await browser.storage.local.set({ snoozed: rest }); await scheduleSnooze(rest);   // what didn't open stays for the next try
    return due.length;
  });
}

// ---- v2.2 spaces (lib/spaces.ts). The space a window is in lives in storage.session (window ids last one browser run).
let spacing = false;
async function spaceMove(to: { name: string } | { id: string }): Promise<Record<string, unknown>> {
  const win = await browser.windows.getLastFocused({ windowTypes: ["normal"], populate: true });
  if (win.id === undefined || win.incognito) return { ok: false, error: "Spaces work in normal windows only." };
  const { spaces: act0 } = (await browser.storage.session.get("spaces").catch(() => ({}))) as { spaces?: Record<string, string> };
  const act = { ...(act0 ?? {}) }; const key = String(win.id);
  const all = await listSessions(); const spaces = all.filter(isSpace);
  const tabs = (win.tabs ?? []).filter((t) => t.id !== undefined).map((t) => ({ id: t.id as number, url: t.url ?? "", title: t.title ?? "", pinned: !!t.pinned, groupId: t.groupId }));
  const groups = browser.tabGroups ? await browser.tabGroups.query({ windowId: win.id }) : [];
  const leave = planLeave(tabs, groups); const now = Date.now();
  if ("name" in to) {   // "Save this window as a space": nothing closes
    const issue = spaceNameIssue(to.name, spaces.map((s) => s.name), (await plan()) === "pro"); if (issue) return { ok: false, error: issue };
    if (!leave.store.tabs.length) return { ok: false, error: "Open the tabs for this space first, then save it." };
    const s: Session = { id: newId(), name: clip(to.name, CAPS.name), createdAt: now, kind: "manual", source: SPACE_SOURCE, windows: [leave.store] };
    await putSession(s); act[key] = s.id; await browser.storage.session.set({ spaces: act });
    return { ok: true, id: s.id, name: s.name, tabs: leave.store.tabs.length };
  }
  const target = spaces.find((s) => s.id === to.id); if (!target) return { ok: false, error: "That space is gone." };
  if (act[key] === target.id) return { ok: true, same: true, name: target.name };
  // 1. keep what this window holds: in the space it was in, or in a new saved session
  const from = spaces.find((s) => s.id === act[key]);
  if (from) { const w = leaveWrites(from, leave.store, now, newId()); if (w.old) await trashCopy(w.old, now); if (w.put) await putSession(w.put); }
  else if (leave.store.tabs.length) await putSession({ id: newId(), name: `Before switching to ${target.name}`.slice(0, CAPS.name), createdAt: now, kind: "manual", windows: [leave.store] });
  // 2. open the target space here, 3. only then close the old tabs
  const part = openPart(target);
  if (part.windows.length) await restore(browser, part, undefined, undefined, [], false, win.id, lazyAtFor((await browser.storage.local.get("restoreMode")).restoreMode));
  else await browser.tabs.create({ windowId: win.id, active: true });
  await browser.tabs.remove(leave.close).catch(() => {});
  act[key] = target.id; await browser.storage.session.set({ spaces: act });
  return { ok: true, name: target.name, saved: from ? from.name : leave.store.tabs.length ? "Before switching" : null, tabs: leave.store.tabs.length, max: MAX_SPACES };
}

const MENU: [Scope, string][] = [["all", "Save all tabs"], ["window", "Save this window"], ["selected", "Save selected tabs"]];

let restoring = false;   // one restore at a time (a double click must not open everything twice)
const GONE = { ok: false, error: "That session changed or is gone. The page has been refreshed." };
const CHANGED = { ok: false, error: "This session changed in another window. The page has been reloaded with the newest copy." };
const row = (s: Session) => ({ id: s.id, name: s.name, kind: s.kind, createdAt: s.createdAt, starred: !!s.starred, icons: iconUrls(s), ...countTabs(s),
  ...(s.note ? { note: s.note } : {}), ...(s.tags?.length ? { tags: s.tags } : {}) });

async function openUrlsUnlessDupes(): Promise<string[]> {
  const { openDupes } = await browser.storage.local.get("openDupes");
  return openDupes === true ? [] : (await browser.tabs.query({})).map((t) => t.url ?? "");
}

const STALE_DAYS = 7;

async function openTabs(): Promise<OpenTab[]> {
  // never private windows (they are not in the "Before cleanup" save) and only pages that can be reopened
  return (await browser.tabs.query({ windowType: "normal" })).filter((t) => t.id !== undefined && t.url && !t.incognito && restorable(t.url))
    .map((t) => ({ id: t.id!, url: t.url!, pinned: !!t.pinned, active: !!t.active, audible: !!t.audible, lastAccessed: (t as { lastAccessed?: number }).lastAccessed }));
}

/** Pro: one backup file a day in Downloads/Tab Lifeboat/ (needs the optional "downloads" permission the user grants). */
async function dailyBackup(now = Date.now()) {
  if ((await plan()) !== "pro") return null;
  const { lastBackupAt, dailyBackupOn } = await browser.storage.local.get(["lastBackupAt", "dailyBackupOn"]);
  if (!dailyBackupOn || !backupDue((lastBackupAt as number) ?? null, now)) return null;
  if (!(await browser.permissions.contains({ permissions: ["downloads"] }))) return null;
  // v2.7 review: the file goes through a data: URL, which Chrome caps at 2 MB. With 90 days of snapshots it failed
  // silently. The file now holds every saved, imported and starred session plus the newest 3 automatic ones.
  const json = JSON.stringify(toBackup(backupSet(await listSessions()), now));
  const url = `data:application/json;charset=utf-8,${encodeURIComponent(json)}`;
  try {
    await browser.downloads.download({ url, filename: `Tab Lifeboat/${backupFileName(now)}`, saveAs: false, conflictAction: "overwrite" });
  } catch (e) {   // v2.6: a very large history can be too big for one download; say so in settings instead of failing silently
    await browser.storage.local.set({ dailyBackupFailedAt: now }); oops("daily_file", e);
    return null;
  }
  await browser.storage.local.set({ lastBackupAt: now }); await browser.storage.local.remove("dailyBackupFailedAt");
  return now;
}

// ---- Pro: backup to the user's own Google Drive (hidden app folder). Plan: 04-extensions/docs/drive-backup-plan.md
const hasChromeClient = () => !!(browser.runtime.getManifest() as { oauth2?: { client_id?: string } }).oauth2?.client_id;
// v2.0: Edge, Brave, Opera and Vivaldi have no getAuthToken; they sign in through launchWebAuthFlow (lib/oauth.ts) with
// a "Web application" client whose public id comes from the build setting WXT_GOOGLE_WEB_CLIENT_ID.
const WEB_CLIENT = (import.meta.env.WXT_GOOGLE_WEB_CLIENT_ID as string | undefined)?.trim() || "";
const hasClientId = () => !isFirefox() && (hasChromeClient() || !!WEB_CLIENT);   // v2.9: Drive is Chrome-only for now
const useWebFlow = () => !hasChromeClient() || needsWebFlow(globalThis.navigator?.userAgent, !!(globalThis.navigator as { brave?: unknown })?.brave);
async function webToken(interactive: boolean): Promise<string> {
  const { webTok } = (await browser.storage.session.get("webTok")) as { webTok?: WebToken };
  if (webTok && webTok.exp > Date.now()) return webTok.token;
  if (!WEB_CLIENT) throw new Error("no web client id");
  const redirectUri = browser.identity.getRedirectURL(); const state = randomState();
  const back = await browser.identity.launchWebAuthFlow({ url: authUrl({ clientId: WEB_CLIENT, redirectUri, scope: DRIVE_SCOPE, state, interactive }), interactive });
  const t = parseRedirect(back ?? "", { redirectUri, state });
  await browser.storage.session.set({ webTok: t });   // session storage: gone when the browser closes, never synced
  return t.token;
}
const driveDeps: DriveDeps = {
  fetch: (...a) => fetch(...a),
  token: async (interactive) => {
    if (!hasClientId()) throw new Error("no client id");
    if (!useWebFlow()) {
      try {
        const r = await browser.identity.getAuthToken({ interactive, scopes: [DRIVE_SCOPE] }) as unknown as { token?: string } | string;
        const t = typeof r === "string" ? r : r?.token;
        if (t) return t;
        throw new Error("no token");
      } catch (e) { if (!WEB_CLIENT) throw e; }   // a Chromium that refuses getAuthToken falls through to the web flow
    }
    return webToken(interactive);
  },
  dropToken: async (token) => {
    const { webTok } = (await browser.storage.session.get("webTok")) as { webTok?: WebToken };
    if (webTok?.token === token) await browser.storage.session.remove("webTok");
    else await browser.identity.removeCachedAuthToken({ token }).catch(() => {});
  },
  sleep: (ms) => new Promise((r) => setTimeout(r, ms)),
};
const vaultNow = async (): Promise<VaultKey | null> => fromStored((await browser.storage.local.get("vault")).vault);
// v2.2: keys for other computers' locked backups, remembered after the passphrase was typed once here (at most 5)
async function vaultKnown(): Promise<VaultKey[]> {
  const raw = (await browser.storage.local.get("vaultKnown")).vaultKnown;
  return (await Promise.all((Array.isArray(raw) ? raw.slice(0, 5) : []).map((x) => fromStored(x)))).filter((v): v is VaultKey => !!v);
}
async function rememberKey(bytes: Uint8Array, passphrase: string | undefined) {
  if (!passphrase || !isLockedBytes(bytes)) return;
  const raw = (await browser.storage.local.get("vaultKnown")).vaultKnown;
  const list = [await toStored(await keyFor(bytes, passphrase)), ...(Array.isArray(raw) ? raw : [])].slice(0, 5);
  await browser.storage.local.set({ vaultKnown: list });
}
async function deviceId(): Promise<string> {
  const { deviceId: d } = await browser.storage.local.get("deviceId");
  if (isDeviceId(d)) return d;
  const id = newDeviceId(); await browser.storage.local.set({ deviceId: id }); return id;
}
async function openBackup(id: string, passphrase?: string): Promise<string> {
  const bytes = await driveDownload(driveDeps, id);
  const text = await unpack(bytes, { vault: await vaultNow(), known: await vaultKnown(), passphrase });
  await rememberKey(bytes, passphrase).catch(() => {});
  return text;
}
type DriveState = { driveOn?: boolean; lastDriveAt?: number; lastDriveHash?: string; lastDriveError?: { message: string; kind: string; at: number } | null; lastVerifiedAt?: number; lastVerifyOk?: boolean };
let driveRunning: Promise<unknown> | null = null;   // one backup at a time (alarm + button can't race)

/** Upload a backup if Drive is on and something changed since the last upload (force = the "Back up now" button). */
async function driveBackup(force = false, interactive = false): Promise<{ uploaded: boolean; at?: number }> {
  if ((await plan()) !== "pro") return { uploaded: false };
  const st = (await browser.storage.local.get(["driveOn", "lastDriveHash"])) as DriveState;
  if (!st.driveOn || !(await browser.permissions.contains({ permissions: ["identity"] }))) return { uploaded: false };
  const sessions = await listSessions();
  if (!sessions.length) return { uploaded: false };
  const json = JSON.stringify(toBackup(sessions.map((x) => ({ ...x })).sort((a, b) => a.createdAt - b.createdAt), 0));   // exportedAt=0 so the hash only changes when tabs change
  const hash = await sha256(json);
  if (!force && hash === st.lastDriveHash) return { uploaded: false };
  const now = Date.now();
  try {
    const counts = sessions.reduce((n, x) => n + countTabs(x).tabs, 0);
    const vault = await vaultNow();
    const body = JSON.stringify(toBackup(sessions, now)); const bodyHash = await sha256(body);
    const f = await driveUpload(driveDeps, await pack(body, vault), { name: driveFileName(now),
      appProperties: { format: "tab-lifeboat-backup", v: "1", sessions: String(sessions.length), tabs: String(counts), device: deviceName(), deviceId: await deviceId(), hash, enc: vault ? "aesgcm" : "none" } }, interactive);
    await browser.storage.local.set({ lastDriveAt: now, lastDriveHash: hash, lastDriveError: null });
    // v2.0: download it again and open it. Only a backup that opens to the same bytes is shown as checked.
    try { const ok = await verifyBackup(driveDeps, f.id, bodyHash, vault); await browser.storage.local.set({ lastVerifiedAt: Date.now(), lastVerifyOk: ok }); } catch { /* offline now: the next run checks again */ }
    try { const me = await deviceId(); for (const id of toPrune(await driveList(driveDeps), now, me)) await driveRemove(driveDeps, id); } catch { /* pruning can wait for the next run */ }
    return { uploaded: true, at: now };
  } catch (e) {
    const err = e instanceof DriveError ? { message: e.message, kind: e.kind } : { message: "Google Drive backup failed. Tab Lifeboat will try again in an hour.", kind: "server" };
    await browser.storage.local.set({ lastDriveError: { ...err, at: now } }); oops("drive_backup", e);
    throw e;
  }
}
const driveOnce = (force: boolean, interactive = false) => {
  if (!driveRunning) driveRunning = driveBackup(force, interactive).finally(() => { driveRunning = null; });
  return driveRunning as Promise<{ uploaded: boolean; at?: number }>;
};
// ---- v2.2 sync between computers through the same Drive folder (lib/sync.ts). Pro, Drive on, and switched on.
type SyncState = { syncOn?: boolean; lastSyncAt?: number; syncLocked?: number; syncSkipped?: number; syncPulled?: unknown; syncGone?: unknown };
async function goneIds(): Promise<Set<string>> {
  const { syncGone } = (await browser.storage.local.get("syncGone")) as SyncState;
  return new Set([...(Array.isArray(syncGone) ? syncGone.filter((x): x is string => typeof x === "string") : []), ...(await listTrash()).map((s) => s.id)]);
}
async function markGone(id: string | string[], gone: boolean) {
  const ids = new Set(Array.isArray(id) ? id : [id]);
  const { syncGone } = (await browser.storage.local.get("syncGone")) as SyncState;
  const list = (Array.isArray(syncGone) ? syncGone.filter((x): x is string => typeof x === "string" && !ids.has(x)) : []);
  await browser.storage.local.set({ syncGone: (gone ? [...ids, ...list] : list).slice(0, 2000) });
}
let syncing: Promise<unknown> | null = null;
async function driveSync(): Promise<{ added: number; computers: number; locked: number }> {
  const st = (await browser.storage.local.get(["syncOn", "driveOn", "syncPulled"])) as SyncState & DriveState;
  if (!st.syncOn || !st.driveOn || (await plan()) !== "pro" || !(await browser.permissions.contains({ permissions: ["identity"] }))) return { added: 0, computers: 0, locked: 0 };
  const files = await driveList(driveDeps); const pulled = cleanPulled(st.syncPulled); const me = await deviceId();
  const gone = await goneIds(); let added = 0, locked = 0, skipped = 0; const todo = toPull(files, me, pulled);
  for (const f of todo) {
    try {
      const p = parseBackup(await openBackup(f.id));
      added += await restoreAll(syncable(p.sessions).filter((s) => !gone.has(s.id)));
      pulled[f.appProperties.deviceId as string] = f.createdTime;
    } catch (e) { if (e instanceof LockedError) locked++; else if (e instanceof DriveError && e.kind !== "bad") throw e; else { skipped++; oops("drive_sync", e); } }   // v2.6: counted and shown, never silent
  }
  const computers = new Set(files.map((f) => f.appProperties.deviceId).filter((d) => isDeviceId(d) && d !== me)).size;
  await browser.storage.local.set({ syncPulled: pulled, lastSyncAt: Date.now(), syncLocked: locked, syncSkipped: skipped });
  return { added, computers, locked };
}
const syncOnce = () => {
  if (!syncing) syncing = driveSync().finally(() => { syncing = null; });
  return syncing as Promise<{ added: number; computers: number; locked: number }>;
};
const driveMsg = (e: unknown) => (e instanceof DriveError ? e.message : "Google Drive isn't reachable right now. Try again in a minute.");

// ---- v0.5 usage insights (opt-in) and the Pro trial. Rules in lib/telemetry.ts; nothing leaves the computer unless
// the user said yes. Before they answer, events wait here on this computer; "No thanks" deletes them.
type Insights = { insights?: "yes" | "no"; tid?: string; tq?: Queued[]; tfails?: number; tnext?: number; lastActiveDay?: string };
// v0.5.1: one queue write at a time. Several events arrive together (popup opens = 3 messages); parallel
// read-modify-write of storage lost some of them.
let tq: Promise<unknown> = Promise.resolve();
const serial = <T>(f: () => Promise<T>): Promise<T> => { const r = tq.then(f, f); tq = r.catch(() => {}); return r; };
function track(event: string, raw: Record<string, unknown> = {}, now = Date.now()) { return serial(() => trackNow(event, raw, now)); }
/** v2.6: count a failure (opt-in insights only): which part, and a fixed reason word; never the error text. */
function oops(area: "snapshot" | "drive_backup" | "drive_sync" | "daily_file", e: unknown) { void Promise.resolve(track("error", { area, fail: failWord(e) })).catch(() => {}); }
async function trackNow(event: string, raw: Record<string, unknown>, now: number) {
  try {
    const props = clean(event, raw); if (!props) return;
    const st = (await browser.storage.local.get(["insights", "tq"])) as Insights;
    if (st.insights !== "yes") return;   // v0.7: nothing is recorded, not even on this computer, until the person says yes
    const q = enqueue(st.tq ?? [], { event, at: now, props }, now);
    await browser.storage.local.set({ tq: q });
    if (st.insights === "yes" && q.length >= FLUSH_AT) void flush();
  } catch { /* insights must never break the extension */ }
}
let flushing = false;
async function flush(force = false, now = Date.now()): Promise<boolean> {
  if (flushing) return false; flushing = true;
  try {
    const st = (await browser.storage.local.get(["insights", "tid", "tq", "tfails", "tnext"])) as Insights;
    if (st.insights !== "yes" || !st.tq?.length || !(await hasConsent("insights"))) return false;   // v2.9: Firefox's own switch too
    if (!force && (st.tnext ?? 0) > now) return false;
    const id = st.tid ?? crypto.randomUUID(); if (!st.tid) await browser.storage.local.set({ tid: id });
    const sent = st.tq.slice(0, 100);
    const ok = await post(batchBody(sent, id, { v: browser.runtime.getManifest().version, browser: browserFamily() }));
    if (ok) await serial(async () => {
      const left = ((await browser.storage.local.get("tq")) as Insights).tq ?? [];
      await browser.storage.local.set({ tq: left.filter((x) => !sent.some((y) => y.at === x.at && y.event === x.event)), tfails: 0, tnext: 0 });
    }); else { const f = (st.tfails ?? 0) + 1; await browser.storage.local.set({ tfails: f, tnext: now + backoffMs(f) }); }
    return ok;
  } catch { return false; } finally { flushing = false; }
}
function browserFamily(): string {
  const brands = (navigator as Navigator & { userAgentData?: { brands?: { brand: string }[] } }).userAgentData?.brands?.map((b) => b.brand).join(" ") ?? navigator.userAgent;
  return /Edg/i.test(brands) ? "edge" : /Opera|OPR/i.test(brands) ? "opera" : /Brave/i.test(brands) ? "brave" : /Firefox/i.test(navigator.userAgent) ? "firefox" : /Chrom/i.test(brands) ? "chrome" : "other";
}
/** Once a day (if insights are on): how big the user's library is, in buckets. Gives active users and retention. */
async function activeDay(now = Date.now()) {
  const day = new Date(now).toISOString().slice(0, 10);
  const st = (await browser.storage.local.get(["lastActiveDay", "installedAt"])) as Insights & { installedAt?: number };
  if (st.lastActiveDay === day) return;
  await browser.storage.local.set({ lastActiveDay: day });
  const all = await listSessions(); const p = await planInfo(now);
  await track("active_day", { sessions: all.length, tabs: all.reduce((a, x) => a + countTabs(x).tabs, 0), starred: all.filter((x) => x.starred).length,
    days: st.installedAt ? Math.floor((now - st.installedAt) / 864e5) : 0, plan: p.kind, trial_left: daysLeft(p.trialEnds, now) }, now);
}
/** Starts the 14-day Pro trial once per computer (new installs and everyone updating to 0.5). A licence skips it. */
async function startTrial(now = Date.now()) {
  const { trialEnds, licence } = await browser.storage.local.get(["trialEnds", "licence"]);
  if (num(trialEnds) !== null || (await licenceOk(licence, now))) return;
  await browser.storage.local.set({ trialEnds: now + TRIAL_DAYS * 864e5 });
  await track("trial_started", { days: TRIAL_DAYS }, now);
}
/** Uninstall page: version and days used, plus the anonymous id only for people who said yes to insights. */
async function setUninstall() {
  try {
    const { insights, tid, installedAt } = (await browser.storage.local.get(["insights", "tid", "installedAt"])) as Insights & { installedAt?: number };
    const u = new URL(UNINSTALL_PAGE); const ok = await hasConsent("insights");   // v2.9: on Firefox, version and days only after its own yes
    if (ok) u.searchParams.set("v", browser.runtime.getManifest().version);
    if (ok && num(installedAt) !== null) u.searchParams.set("d", String(Math.floor((Date.now() - (installedAt as number)) / 864e5)));
    if (insights === "yes" && tid) u.searchParams.set("i", tid);
    const { lang } = await browser.storage.local.get("lang");   // v0.7: the goodbye page opens in the language chosen in settings
    if (typeof lang === "string" && /^[a-z]{2}$/.test(lang)) u.searchParams.set("l", lang);
    await browser.runtime.setUninstallURL(u.toString());
  } catch { /* not supported or offline: nothing to do */ }
}


// ---- v2.7 sharing, invites, schedules, focus timer, starter packs
/** The page a share link (or "v1.…") opens in: our own preview page, where nothing opens until the person taps. */
async function openSharePreview(link: string) {
  await browser.tabs.create({ url: `${browser.runtime.getURL("/share.html" as "/options.html")}#${link}`, active: true });
}
/** A shared link opened as real tabs: one new window, tab groups with their names and colours (lib/capture restore). */
async function openShared(text: string) {
  const sh = await decodeShare(text);
  const out = await restore(browser, shareToSession(sh, newId()));
  return { tabs: out.tabs, groups: sh.groups.filter((g) => g.title || g.color).length };
}
/** My invite code (made once, from a secret that never leaves this browser). */
async function myCode(): Promise<{ code: string; secret: string }> {
  let { refSecret } = await browser.storage.local.get("refSecret");
  if (typeof refSecret !== "string" || !SECRET_RE.test(refSecret)) { refSecret = newSecret(); await browser.storage.local.set({ refSecret }); }
  return { code: await refCode(refSecret as string), secret: refSecret as string };
}
async function useInvite(code: unknown, now = Date.now()) {
  const { invitedBy, trialEnds, licence } = await browser.storage.local.get(["invitedBy", "trialEnds", "licence"]);
  const r = applyInvite(code, { own: (await myCode()).code, invitedBy, trialEnds: num(trialEnds), paid: (await licenceOk(licence, now)) || (await appPro(appDeps)) }, now);
  if (!r.ok) return r;
  await notePastEnd(browser.storage.local as never, num(trialEnds), now); await browser.storage.local.set({ invitedBy: cleanCode(code), trialEnds: r.trialEnds });   // v2.8.1: the ended trial's copies stay
  await track("invite_used", { days: r.days }, now);
  return r;
}
/** Asks our server for referral rewards (1 month of Pro for each friend who bought Pro at least 14 days ago). Only the
 *  secret goes, never tabs. A reward arrives as a signed key; a better key already here (lifetime) is kept. */
async function claimRewards() {
  const { secret } = await myCode();
  const r = await fetch(REF_API, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ secret }), signal: AbortSignal.timeout(8000) }).catch(() => null);
  const j = (r?.ok || r?.status === 503 ? await r.json().catch(() => null) : null) as { state?: string; key?: string; added?: number; pending?: number } | null;
  if (!j?.state) return { ok: false, error: "Couldn't reach Tab Lifeboat's server. Check your connection and try again." };
  if (j.state === "not-set-up") return { ok: true, state: "soon", added: 0, pending: 0 };
  if (j.state !== "ready" || typeof j.key !== "string") return { ok: true, state: "none", added: 0, pending: Number(j.pending) || 0 };
  const v = await verifyLicence(j.key, LICENCE_PUB); if (!v.ok) return { ok: false, error: "That reward couldn't be checked. Nothing was changed." };
  const { licence: cur } = await browser.storage.local.get("licence");
  const c = typeof cur === "string" ? await verifyLicence(cur, LICENCE_PUB) : null;
  if (!c?.ok || replaces(c.licence, v.licence)) { await browser.storage.local.set({ licence: j.key }); licCache = null; }
  return { ok: true, state: "ready", added: Number(j.added) || 0, pending: Number(j.pending) || 0 };
}
async function schedules(): Promise<Schedule[]> { const { schedules: x } = await browser.storage.local.get("schedules"); return Array.isArray(x) ? (x as Schedule[]) : []; }
/** One alarm per schedule for its next open, and one for its next close. Called after any change and on start-up. */
async function armSchedules(now = Date.now()) {
  for (const a of await browser.alarms.getAll()) if (a.name.startsWith("sched:")) await browser.alarms.clear(a.name);
  const p = await plan();
  for (const [i, s] of (await schedules()).entries()) {
    if (!s.on || (p === "free" && i >= SCHEDULES.free)) continue;   // after Pro ends, the first schedule keeps working
    const open = nextAt(s.days, s.at, now); if (open) browser.alarms.create(`sched:open:${s.id}`, { when: open });
    const close = s.closeAt ? nextAt(s.days, s.closeAt, now) : null; if (close) browser.alarms.create(`sched:close:${s.id}`, { when: close });
  }
}
async function runSchedule(kind: "open" | "close", id: string) {
  const s = (await schedules()).find((x) => x.id === id); if (!s?.on) return;
  const sess = await getSession(s.sessionId); if (!sess) return;
  const { schedWins } = await browser.storage.local.get("schedWins"); const wins = (schedWins && typeof schedWins === "object" ? schedWins : {}) as Record<string, number[]>;
  if (kind === "open") {
    const before = new Set((await browser.windows.getAll({ windowTypes: ["normal"] })).map((w) => w.id));
    await restore(browser, sess);
    wins[id] = (await browser.windows.getAll({ windowTypes: ["normal"] })).map((w) => w.id).filter((w): w is number => w !== undefined && !before.has(w));
    await browser.storage.local.set({ schedWins: wins }); void track("schedule_ran", { kind });
  } else {
    // save first (the session now holds today's tabs, so tomorrow it opens where you left off), then close that window
    // v2.7 review: every window it opened goes back into the session together (each window used to overwrite the last),
    // and the copy from before is kept in Recently deleted for 7 days, so a wrong close can be undone.
    const alive = new Set((await browser.windows.getAll({ windowTypes: ["normal"] })).map((w) => w.id));
    const caps: SavedWindow[][] = []; const stored: Stored[] = [];
    for (const w of (wins[id] ?? []).filter((x) => alive.has(x))) caps.push((await captureAll(browser, "manual", sess.name, { windowId: w }, stored)).windows);
    const windows = mergeWindows(caps);
    if (windows.length) {
      const old = { ...sess, id: newId(), name: clip(`${sess.name} (before ${stamp(new Date())})`, CAPS.name) };
      await applyEdit([{ ...sess, windows, updatedAt: Date.now() }, old], [old.id]);
      for (const w of new Set(stored.map((t) => t.windowId))) await closeSaved(stored.filter((t) => t.windowId === w), w);
    }
    delete wins[id]; await browser.storage.local.set({ schedWins: wins }); void track("schedule_ran", { kind });
  }
  await armSchedules();
}
async function focusNow(): Promise<Focus | null> { const { focus } = await browser.storage.local.get("focus"); return focus && typeof focus === "object" ? (focus as Focus) : null; }
async function focusBadge(now = Date.now()) {
  const f = await focusNow(); const left = focusLeft(f, now);
  await browser.action.setBadgeText({ text: f ? `${left}m` : "" }).catch(() => {});
  if (f) await browser.action.setBadgeBackgroundColor({ color: "#7A3E1D" }).catch(() => {});
}
/** Time is up: the focus tabs are saved as a session, then closed. Nothing is lost; Restore brings them back. */
async function endFocus() {
  const f = await focusNow(); await browser.storage.local.remove("focus"); await browser.alarms.clear("focus"); await browser.alarms.clear("focus-tick");
  await browser.action.setBadgeText({ text: "" }).catch(() => {});
  if (!f) return;
  const stored: Stored[] = [];
  let cap: Session;
  try { cap = await captureAll(browser, "manual", `Focus: ${f.label} (${f.minutes} min)`, { windowId: f.windowId }, stored); } catch { return; }
  if (f.groupId !== null) {
    const inGroup = new Set((await browser.tabs.query({ groupId: f.groupId }).catch(() => [])).map((t) => t.id));
    const keep = stored.filter((t) => inGroup.has(t.id)); const urls = new Set(keep.map((t) => t.url));
    cap.windows = cap.windows.map((w) => { const tabs = w.tabs.filter((t) => t.groupKey && urls.has(t.url)); const keys = new Set(tabs.map((t) => t.groupKey)); return { ...w, tabs, groups: w.groups.filter((g) => keys.has(g.key)) }; });
    stored.splice(0, stored.length, ...keep);
  }
  if (!countTabs(cap).tabs) return;
  await putSession(cap); await closeSaved(stored, f.windowId, cap.id); void track("focus_done", { minutes: f.minutes });
}

/** v2.7 auto-group rules: a tab that opens a matching page, and isn't pinned or in a group yet, joins that rule's group
 *  in its own window (an existing group with the same name, else a new one with the rule's colour). */
let ruleCache: { on: boolean; rules: GroupRule[] } | null = null;
async function autoRules() {
  if (!ruleCache) { const { autoGroupOn, autoGroups } = await browser.storage.local.get(["autoGroupOn", "autoGroups"]); const r = checkRules(autoGroups ?? []); ruleCache = { on: autoGroupOn === true, rules: typeof r === "string" ? [] : r }; }
  return ruleCache;
}
async function autoGroup(tabId: number, url: string) {
  const { on, rules } = await autoRules(); if (!on || !rules.length) return;
  const r = ruleFor(url, rules); if (!r) return;
  const t = await browser.tabs.get(tabId).catch(() => null);
  if (!t || t.pinned || t.incognito || (t.groupId ?? -1) >= 0 || t.windowId === undefined) return;
  const same = (await browser.tabGroups.query({ windowId: t.windowId, title: r.title }).catch(() => []))[0];
  if (same) { await browser.tabs.group({ tabIds: [tabId], groupId: same.id }).catch(() => {}); return; }
  const gid = await browser.tabs.group({ tabIds: [tabId], createProperties: { windowId: t.windowId } }).catch(() => null);
  if (gid !== null) await browser.tabGroups.update(gid, { title: r.title, color: r.color }).catch(() => {});
}

// ---- v2.7 review: save a window the moment it closes (lib/closed.ts)
let liveTimer: ReturnType<typeof setTimeout> | undefined;
let liveLock: Promise<unknown> = Promise.resolve();
const withLive = <T>(f: () => Promise<T>): Promise<T> => { const r = liveLock.then(f, f); liveLock = r.catch(() => {}); return r; };
async function liveNow(): Promise<Live> { const v = (await browser.storage.session.get("liveWins").catch(() => ({} as Record<string, unknown>))).liveWins; return v && typeof v === "object" ? (v as Live) : {}; }
/** The last state of every open window, a moment after any tab change (kept in storage.session: survives the worker sleeping). */
const liveSoon = () => { if (liveTimer !== undefined) return; liveTimer = setTimeout(() => void withLive(async () => { liveTimer = undefined;   // v2.8.1: a page that keeps changing can't hold it off
  const ids: number[] = []; const s = await captureAll(browser, "auto", undefined, undefined, undefined, ids);
  await browser.storage.session.set({ liveWins: upsertLive(await liveNow(), ids, s.windows) });
}).catch(() => {}), 1500); };
const tabClosing = (win: number) => void withLive(async () => { const ss = browser.storage.session;   // v2.8.1: lib/closed.ts noteTabClose
  await ss.set({ liveShrink: noteTabClose(await shrinkOf(ss as never), await liveNow(), win, Date.now()) }); }).catch(() => { /* saved as recorded */ });
async function windowClosed(windowId: number) {
  await withLive(async () => {
    const live = await liveNow(); const sh = await shrinkOf(browser.storage.session as never); const w = closingCopy(live, sh, windowId, Date.now());
    delete live[String(windowId)]; delete sh[String(windowId)]; await browser.storage.session.set({ liveWins: live, liveShrink: sh });
    const lang = supported((await browser.storage.local.get("lang")).lang as string ?? browser.i18n?.getUILanguage?.() ?? "en");
    const s = closedSession(w, Date.now(), `${translate("Closed window", lang)} ${stamp(new Date())}`);
    if (!s) return;
    await putSession(s); await pruneAuto(await plan(), Date.now(), [...(await keepIds()), s.id], await proUntil(), await ageClock());
  });
}
/** v2.7 review: alarms can be cleared when the extension updates. Snooze and the focus timer are set up again; after a
 *  browser restart a running focus timer is dropped (its window ids belong to the old run), and its tabs stay open. */
async function rearm(restart: boolean) {
  await withSnooze(async () => scheduleSnooze(await snoozedList()));
  const f = await focusNow(); if (!f) return;
  if (restart) { await browser.storage.local.remove("focus"); await browser.alarms.clear("focus"); await browser.alarms.clear("focus-tick"); await focusBadge(); return; }
  await browser.alarms.create("focus", { when: Math.max(f.until, Date.now() + 1000) }); await browser.alarms.create("focus-tick", { periodInMinutes: 1 }); await focusBadge();
}

export default defineBackground(() => {
  // Our IndexedDB is not evicted under disk pressure because of the "unlimitedStorage" permission (navigator.storage.persist
  // does not exist in a service worker, so the old call here did nothing; v2.7 review).
  browser.runtime.onInstalled.addListener(() => browser.alarms.create("snapshot", { periodInMinutes: SNAPSHOT_MINUTES }));
  // v0.3: after a restart or an update the popup offers the last snapshot (Restore / Dismiss); nothing opens by itself
  browser.runtime.onStartup.addListener(() => { void wakeSnoozed().catch(() => { /* retried */ }); });   // v2.8.1: the restart banner is set by startDue
  browser.runtime.onInstalled.addListener((d) => { if (d.reason === "update" || d.reason === "chrome_update") void setBanner(d.reason === "update" ? "update" : "chrome-update", Date.now()); });
  browser.tabs.onCreated.addListener(healthSoon);
  // Right-click on the toolbar icon (contextMenus: no install warning). removeAll first so an update can't duplicate ids.
  browser.runtime.onInstalled.addListener(() => {
    void browser.contextMenus.removeAll().then(() => { const lang = supported(browser.i18n?.getUILanguage?.() ?? navigator.language); for (const [id, title] of MENU) browser.contextMenus.create({ id: `save-${id}`, title: translate(title, lang), contexts: ["action"] });
      // v2.1: right-click on a page: Snooze this tab > In 1 hour … Next week
      browser.contextMenus.create({ id: "snooze", title: translate("Snooze this tab", lang), contexts: ["page"] });
      for (const c of SNOOZE_CHOICES) browser.contextMenus.create({ id: `snooze-${c.id}`, parentId: "snooze", title: translate(c.label, lang), contexts: ["page"] }); }).catch(() => {});
  });
  browser.contextMenus.onClicked.addListener((info, tab) => {
    const m = MENU.find(([id]) => info.menuItemId === `save-${id}`); if (m) void quickSave(m[0], tab?.windowId);
    const c = SNOOZE_CHOICES.find((x) => info.menuItemId === `snooze-${x.id}`);
    if (c && tab?.id !== undefined) void snoozeTab(tab.id, c.id).catch(() => { /* private tab or 500 already snoozed: nothing closes */ });
  });
  browser.commands.onCommand.addListener((cmd, tab) => { if (cmd === "save-all" || cmd === "save-window" || cmd === "save-close-window") void quickSave(cmd === "save-all" ? "all" : "window", tab?.windowId, "shortcut", cmd === "save-close-window"); });   // checks at most once a minute while the browser is in use
  void bootAt().catch(() => { /* retried */ }); void proUntil().catch(() => { /* retried */ }); void ensureAlarms().catch(() => { /* retried */ }); healthSoon(); spareSoon(); installPoints(pointDeps);   // v2.8 restore points (lib/points-bg.ts); v2.8.1: note this run's start and whether paid Pro is on, first
  // Feedback (27 Nov 2026): the uninstall form opens once, only when the user removes Tab Lifeboat; off until Akhil sets the link.
  // v0.5: a short "why did you leave?" page on our site (sends only if the person presses Send there)
  void setUninstall();
  browser.storage.onChanged.addListener((ch, area) => { if (area === "local" && ch.lang) void setUninstall(); });
  browser.runtime.onInstalled.addListener((d) => {
    void (async () => {
      if (d.reason === "install") {
        await browser.storage.local.set({ installedAt: Date.now() }); await track("installed");
        // v2.3: one welcome tab on a fresh install (never on an update): the first copy is taken there and import is one click away
        void browser.tabs.create({ url: browser.runtime.getURL("/welcome.html" as "/options.html"), active: true }).catch(() => {});
      }
      else if (d.reason === "update") { const { installedAt } = await browser.storage.local.get("installedAt"); if (num(installedAt) === null) await browser.storage.local.set({ installedAt: Date.now() }); await track("updated"); }
      if (d.reason === "install" || d.reason === "update") await startTrial();
      await setUninstall();
    })();
  });
  browser.runtime.onInstalled.addListener(() => browser.alarms.create("insights", { periodInMinutes: 60 }));
  browser.runtime.onStartup.addListener(() => { browser.alarms.create("insights", { periodInMinutes: 60 }); void activeDay(); void flush(); });
  browser.runtime.onStartup.addListener(() => browser.alarms.create("snapshot", { periodInMinutes: SNAPSHOT_MINUTES }));
  browser.runtime.onStartup.addListener(() => { void armSchedules(); void focusBadge(); });
  browser.tabs.onUpdated.addListener((id, change) => { if (change.url) void autoGroup(id, change.url).catch(() => {}); });
  // v2.7 review: keep the last state of each window, and save a window when it closes
  browser.tabs.onUpdated.addListener((_id, change) => { if (change.url || change.status === "complete" || change.pinned !== undefined || change.groupId !== undefined || change.title) liveSoon(); });
  browser.tabs.onCreated.addListener(liveSoon); browser.tabs.onMoved.addListener(liveSoon); browser.tabs.onAttached.addListener(liveSoon); browser.tabs.onDetached.addListener(liveSoon);
  browser.tabs.onRemoved.addListener((_id, info) => { if (!info.isWindowClosing) { tabClosing(info.windowId); liveSoon(); } });
  browser.tabGroups?.onUpdated.addListener(liveSoon);
  browser.windows.onRemoved.addListener((id) => { void windowClosed(id).catch((e) => oops("snapshot", e)); });
  browser.runtime.onStartup.addListener(() => { void rearm(true).catch(() => { /* the alarms are made again on the next wake */ }); liveSoon(); });
  browser.runtime.onInstalled.addListener(() => { void rearm(false).catch(() => {}); liveSoon(); });
  browser.runtime.onInstalled.addListener(() => { void armSchedules(); });
  browser.runtime.onInstalled.addListener(() => browser.alarms.create("daily-backup", { periodInMinutes: 60 }));
  browser.runtime.onStartup.addListener(() => browser.alarms.create("daily-backup", { periodInMinutes: 60 }));
  browser.runtime.onInstalled.addListener(() => browser.alarms.create("drive-backup", { periodInMinutes: 60 }));
  browser.runtime.onStartup.addListener(() => browser.alarms.create("drive-backup", { periodInMinutes: 60 }));
  browser.alarms.onAlarm.addListener((a) => {
    if (a.name === "insights") { void activeDay().then(() => flush()); void setUninstall(); }
    if (a.name === "snapshot") void snapshot().catch((e) => { plainError(e); oops("snapshot", e); });   // a failed run leaves lastAutoRun old, so the warning shows; disk full says so
    else healthSoon();
    if (a.name === "daily-backup") { void dailyBackup().catch(() => { /* retried */ }); void spareNow().then(async () => purgeTrash(await ageClock())).catch(() => { /* tried again by tomorrow's alarm */ }); void refreshLicence().catch(() => { /* retried */ }); void appDaily(appDeps).catch(() => { /* retried */ }); }
    if (a.name === "drive-backup") void driveOnce(false).catch(() => { /* error saved for the settings page */ }).finally(() => { void syncOnce().catch(() => {}); });
    if (a.name === "tab-rest") void restOnce().catch(() => {});
    if (a.name === "snooze") void wakeSnoozed().catch(() => { /* what didn't open stays snoozed for the next alarm */ });
    if (a.name.startsWith("sched:")) { const [, kind, id] = a.name.split(":"); void runSchedule(kind === "close" ? "close" : "open", id ?? "").catch(() => {}); }
    if (a.name === "focus") void endFocus().catch(() => { /* retried */ });
    if (a.name === "focus-tick") void focusBadge();
  });

  // v2.4: the thank-you page on our own site hands the key over right after checkout (manifest externally_connectable).
  // Only a key signed by Kalpa Labs is stored; any other message from any other place gets "no".
  browser.runtime.onMessageExternal?.addListener((raw: unknown, sender, reply) => {
    // v2.7: the share and invite pages on our own site (lib/pay PAY_ORIGINS, path /tab-lifeboat/). Only a tap there sends
    // these; the share still opens only after a second tap in our own preview page.
    const ext = externalShare(sender.origin ?? (sender.url ? new URL(sender.url).origin : undefined), sender.url, raw);
    if (ext) {
      if (ext.type === "ping") { reply({ ok: true, app: "tab-lifeboat", v: browser.runtime.getManifest().version }); return; }
      void (async () => {
        if (ext.type === "share-open") { await openSharePreview(ext.value); return reply({ ok: true }); }
        const r = await useInvite(ext.value); reply(r.ok ? { ok: true, days: r.days } : { ok: false, error: r.error });
      })();
      return true;
    }
    const origin = sender.origin ?? (sender.url ? new URL(sender.url).origin : undefined);   // v2.9: our paid page hands the app unlock over
    if ((raw as { type?: unknown } | null)?.type === "app-unlock") { void appHandoff(appDeps, origin, sender.url, raw).then((r) => reply(r ?? { ok: false })); return true; }
    const key = externalKey(origin, raw);
    if (!key) { reply({ ok: false }); return; }
    void (async () => {
      const r = await verifyLicence(key, LICENCE_PUB);
      if (!r.ok) return reply({ ok: false, error: r.reason });
      // v2.6: the thank-you page may hand the same key over again (reload, second visit): no second "Payment complete" tab,
      // and a working key that gives more Pro (lifetime) is never swapped for a shorter one.
      const { licence: cur } = await browser.storage.local.get("licence");
      if (cur === key) return reply({ ok: true });
      const c = typeof cur === "string" ? await verifyLicence(cur, LICENCE_PUB) : null;
      if (c?.ok && !replaces(c.licence, r.licence)) return reply({ ok: true });
      await browser.storage.local.set({ licence: key }); await browser.storage.local.remove(["plan", "licenceRevokedAt", "licCheckAt"]); licCache = null;
      await celebrate(); reply({ ok: true });
    })();
    return true;
  });
  browser.runtime.onMessage.addListener((raw: unknown, sender, reply) => {
    const msg = checkMsg(raw);
    if (!msg || !fromUs(sender, browser.runtime.id, browser.runtime.getURL("/"))) { reply({ ok: false, error: "unknown message" }); return false; }
    (async () => {
      const br = browser;
      switch (msg.type) {
        case "save": { const scope: Scope = msg.scope === "window" || msg.scope === "selected" ? msg.scope : "all"; return { ok: true, ...(await saveScoped(scope, msg.name)) }; }
        case "save-close": {
          const scope: Scope = msg.scope === "window" || msg.scope === "selected" ? msg.scope : "all";
          const { session, counts, only, stored } = await saveScoped(scope, msg.name);
          return { ok: true, id: session.id, counts, closed: await closeSaved(stored, only?.windowId, session.id) };
        }
        case "star": {   // v0.4: toggle; a starred snapshot becomes a kept ("manual") session so it is never pruned
          const s = await getSession(msg.id ?? ""); if (!s) return GONE;
          const on = !s.starred; const next: Session = { ...s, starred: on || undefined, ...(on && s.kind === "auto" ? { kind: "manual" as const } : {}) };
          if (!on) delete next.starred;
          await edit([s], [next], [], false); return { ok: true, starred: on };
        }
        case "track": {   // events from our pages (popup opened, one tab opened, upgrade clicked…), checked in lib/telemetry.ts
          let props: Record<string, unknown> = {}; try { props = JSON.parse(msg.text ?? "{}"); } catch { /* ignore bad props */ }
          await track(msg.name ?? "", props && typeof props === "object" ? props : {}); return { ok: true };
        }
        case "licence-set": {   // the buyer pastes the key from their receipt; only a key that verifies is stored
          let key = (msg.text ?? "").replace(/\s+/g, "");
          if (!key.startsWith("TLB1.") && LICENCE_PUB && DODO_KEY.test(key)) {   // v2.6: the key Dodo emailed: swap it for ours
            const x = (await fetch(LICENCE_API, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ dodoKey: key }), signal: AbortSignal.timeout(15000), credentials: "omit", cache: "no-store" })
              .then((y) => (y.ok ? y.json() : null)).catch(() => null /* offline */)) as { state?: string; key?: unknown } | null;
            if (!x) return { ok: false, error: "offline", message: "Couldn't check that key right now. Check your connection and try again." };
            if (x.state === "refunded") return { ok: false, error: "refunded", message: "This purchase was refunded, so Pro is off on this computer. Everything you saved stays." };
            if (x.state !== "ready" || typeof x.key !== "string") return { ok: false, error: "waiting", message: x.state === "bad-key" ? LICENCE_TEXT.format : "Your key isn't ready yet. Try again in a minute." };
            key = x.key;
          }
          const r = await verifyLicence(key, LICENCE_PUB);
          if (!r.ok) return { ok: false, error: r.reason, message: LICENCE_TEXT[r.reason] };
          { // v2.6: a pasted shorter key never replaces Pro for life
            const { licence: cur } = await browser.storage.local.get("licence");
            const c = typeof cur === "string" && cur !== key ? await verifyLicence(cur, LICENCE_PUB) : null;
            if (c?.ok && c.licence.exp === null && r.licence.exp !== null) return { ok: false, error: "lifetime", message: "You already have Pro for life on this computer." };
          }
          await browser.storage.local.set({ licence: key }); await browser.storage.local.remove(["plan", "licenceRevokedAt", "licCheckAt"]);
          licCache = null; await celebrate();
          return { ok: true, kind: r.licence.kind, exp: r.licence.exp };
        }
        case "licence-status": { void refreshLicence().catch(() => { /* retried */ }); void appDaily(appDeps).catch(() => undefined); const { licenceRevokedAt } = await browser.storage.local.get("licenceRevokedAt"); return { ok: true, ...(await licenceStatus()), refundedAt: num(licenceRevokedAt) }; }
        case "licence-clear": { await browser.storage.local.remove("licence"); await appClear(appDeps); licCache = null; return { ok: true }; }
        case "pay-restore": { const r = await appRestore(appDeps, msg.text ?? ""); return r.ok ? { ok: true, ...r.state } : { ok: false, error: "pay", message: r.message }; }
        case "insights-set": {
          const yes = msg.name === "yes"; if (yes && !(await hasConsent("insights"))) return { ok: false, error: "Firefox didn't allow it, so insights stay off." };
          await serial(() => browser.storage.local.set(yes ? { insights: "yes" } as Insights : { insights: "no", tq: [] } as Insights));
          if (!yes) await browser.storage.local.remove("tid");   // the anonymous id goes too: later feedback can't be tied to earlier counts
          if (yes) { await track("insights_answered", { ok: true }); await activeDay(); void flush(true); await setUninstall(); } else await setUninstall();
          return { ok: true, insights: yes ? "yes" : "no" };
        }
        case "feedback-send": {   // the feedback page: sent because the person pressed Send (no insights consent needed)
          let raw: Record<string, unknown> = {}; try { raw = JSON.parse(msg.text ?? "{}"); } catch { return { ok: false, error: "Something went wrong. Nothing was sent." }; }
          const f = cleanFeedback(raw); if (!f.ok) return f; if (!(await hasConsent(f.value.email ? "feedbackEmail" : "feedback"))) return { ok: false, error: "Firefox didn't allow sending, so nothing was sent." };
          const now = Date.now(); const { fbTimes } = await browser.storage.local.get("fbTimes");
          const recent = (Array.isArray(fbTimes) ? fbTimes : []).filter((t) => typeof t === "number" && now - t < 3600e3);
          if (recent.length >= 5) return { ok: false, error: "Thanks, we've got several messages from you this hour. Please try again later." };
          const all = await listSessions(); const p = await planInfo(now);
          const fbSt = (await browser.storage.local.get(["tid", "installedAt", "insights"])) as Insights & { installedAt?: number };
          const tid = fbSt.insights === "yes" ? fbSt.tid : undefined; const installedAt = fbSt.installedAt;
          const tech = raw.tech === true ? { sessions: bucket(all.length), tabs: bucket(all.reduce((a, x) => a + countTabs(x).tabs, 0)), plan: p.kind,
            days_used: num(installedAt) !== null ? Math.floor((now - (installedAt as number)) / 864e5) : null, browser_family: browserFamily(), ua: navigator.userAgent.slice(0, 200) } : {};
          const ok = await post({ api_key: POSTHOG.key, batch: [{ event: "tl_feedback", timestamp: new Date(now).toISOString(),
            properties: { distinct_id: tid ?? `fb-${crypto.randomUUID()}`, $process_person_profile: !!tid, app_version: browser.runtime.getManifest().version, ...f.value, ...tech } }] });
          if (!ok) return { ok: false, error: "Couldn't send right now (no connection?). Your message is still here; try again in a minute." };
          await browser.storage.local.set({ fbTimes: [...recent, now] }); return { ok: true };
        }
        case "snapshot": return { ok: true, session: await snapshot() };
        case "session-get": {
          const s = await getSession(msg.id ?? ""); if (!s) return GONE;
          return { ok: true, session: s, others: (await listSessions()).filter((x) => x.id !== s.id).map(row) };
        }
        case "edit-remove-tab": {
          const s = await getSession(msg.id ?? "");
          if (s && changedSince(s, msg.v)) return CHANGED;
          if (!s || msg.wi === undefined || msg.ti === undefined || !tabAt(s, msg.wi, msg.ti, msg.url)) return GONE;
          const next = removeTab(s, msg.wi, msg.ti);
          return isEmpty(next) ? edit([s], [], [s.id]) : edit([s], [next]);   // last tab gone: the session goes to Recently deleted
        }
        case "edit-move-tab": {
          const [from, to] = [await getSession(msg.id ?? ""), await getSession(msg.to ?? "")];
          if (from && changedSince(from, msg.v)) return CHANGED;
          if (!from || !to || from.id === to.id || msg.wi === undefined || msg.ti === undefined || !tabAt(from, msg.wi, msg.ti, msg.url)) return GONE;
          const [a, b] = moveTab(from, to, msg.wi, msg.ti);
          return isEmpty(a) ? edit([from, to], [b], [a.id]) : edit([from, to], [a, b]);
        }
        case "edit-merge": {   // id = merged away (goes to Recently deleted), to = kept and gets its windows
          const [src, dst] = [await getSession(msg.id ?? ""), await getSession(msg.to ?? "")];
          if (src && changedSince(src, msg.v)) return CHANGED;
          if (!src || !dst || src.id === dst.id) return GONE;
          return edit([dst, src], [mergeSessions(dst, src)], [src.id]);
        }
        case "edit-undo": {
          const e = await takeLastEdit();
          if (!e || Date.now() - e.at > UNDO_MS) return { ok: false, error: "Too late to undo. Merged or emptied sessions are still in Recently deleted." };
          await undoEdit(e.prev, e.trashed); return { ok: true };
        }
        case "banner-dismiss": await browser.storage.local.set({ banner: null }); return { ok: true };
        case "status": { const stale = await health(); const { lastSnapshot, lastFileAt, lastBackupAt, installedAt } = await browser.storage.local.get(["lastSnapshot", "lastFileAt", "lastBackupAt", "installedAt"]); const files = [lastFileAt, lastBackupAt].filter((x): x is number => typeof x === "number"); return { ok: true, stale, installedAt: num(installedAt), banner: await bannerInfo(), healed: healedNote((await browser.storage.local.get("healed")).healed), lastSnapshot: num(lastSnapshot), lastFileAt: files.length ? Math.max(...files) : null, sessions: (await listSessions()).length, persisted: (await globalThis.navigator?.storage?.persisted?.()) ?? false, plan: await plan(), planKind: (await planInfo()).kind, trialEnds: (await planInfo()).trialEnds, insights: ((await browser.storage.local.get("insights")) as Insights).insights ?? null, every: SNAPSHOT_MINUTES, limits: LIMITS }; }
        case "list": return { ok: true, sessions: (await listSessions()).map(row).sort((a, b) => Number(b.starred) - Number(a.starred)) };
        case "restore": {
          const s = await getSession(msg.id ?? ""); if (!s) return { ok: false, error: "That session is gone." };
          if (restoring) return { ok: false, error: "Already restoring. One moment." };
          restoring = true; let out: Awaited<ReturnType<typeof restore>>;
          try {
            if (msg.name === "dupes") {   // "Open N anyway": exactly the pages the last restore skipped, in the same place
              const mem = ((await browser.storage.session.get("skipped").catch(() => ({} as Record<string, unknown>))).skipped ?? null) as { id: string; keys: string[]; here: boolean } | null;
              const part = skippedPart(s, mem);   // memory of another session's restore (or none): open nothing
              if (!part) return { ok: false, error: "Press Restore again to check which pages are open." };
              out = await restore(br, part, undefined, undefined, [], false, (mem?.here ?? false) ? (await browser.windows.getLastFocused({ windowTypes: ["normal"] })).id : undefined);
              await browser.storage.session.remove("skipped").catch(() => { /* retried */ });
            } else {
              const openNow = await openUrlsUnlessDupes(); const openKeys = new Set(openNow.map(sameKey));
              const skipKeys = [...new Set(s.windows.flatMap((w) => w.tabs).filter((t) => restorable(t.url) && openKeys.has(sameKey(t.url))).map((t) => sameKey(t.url)))];
              await browser.storage.session.set({ skipped: { id: s.id, keys: skipKeys, here: msg.scope === "here" } }).catch(() => { /* retried */ });
              out = await restore(br, s, undefined, undefined, openNow, false, msg.scope === "here" ? (await browser.windows.getLastFocused({ windowTypes: ["normal"] })).id : undefined, lazyAtFor((await browser.storage.local.get("restoreMode")).restoreMode));
            }
          } finally { restoring = false; }
          const { rate } = await browser.storage.local.get("rate"); const r = { ...RATE_DEFAULT, ...(rate as RateState | undefined) };
          await browser.storage.local.set({ rate: { ...r, restores: r.restores + 1 } });   // a count only, nothing about the tabs
          return { ok: true, ...out };
        }
        case "rate-ask": { const { rate } = await browser.storage.local.get("rate"); return { ok: true, ask: shouldAskRating({ ...RATE_DEFAULT, ...(rate as RateState | undefined) }) }; }
        case "rate-answer": {
          const { rate } = await browser.storage.local.get("rate");
          const a = msg.name === "rate" ? "rate" : "later";
          await browser.storage.local.set({ rate: answerRating({ ...RATE_DEFAULT, ...(rate as RateState | undefined) }, a) });
          if (a === "rate") await browser.tabs.create({ url: STORE_REVIEW_URL });
          return { ok: true };
        }
        case "delete": await markGone(msg.id ?? "", true).catch(() => {}); return (await trashSession(msg.id ?? "")) ? { ok: true } : { ok: false, error: "That session is already gone." };   // A231: 7 days in Recently deleted
        case "trash-list": return { ok: true, sessions: (await listTrash(await ageClock())).map((s) => ({ id: s.id, name: s.name, kind: s.kind, createdAt: s.createdAt, deletedAt: s.deletedAt, ...countTabs(s) })) };
        case "undelete": await markGone(msg.id ?? "", false).catch(() => { /* retried */ }); return (await undeleteSession(msg.id ?? "")) ? { ok: true } : { ok: false, error: "That session is no longer in Recently deleted." };
        case "delete-all": { const ids = await trashAll(); await markGone(ids, true).catch(() => {}); return { ok: true, n: ids.length }; }
        case "trash-empty": await spareNow(); return { ok: true, n: await emptyTrash() };
        case "delete-forever": await spareNow(); return (await deleteForever(msg.id ?? "")) ? { ok: true } : { ok: false, error: "That session is already gone." };
        case "preview-import": { const p = detectAndParse(msg.text ?? ""); return { ok: true, tabs: p.tabs, groups: p.groups, sessions: sessionsOf(p).length, windows: p.session.windows.length, skipped: p.skipped, format: p.format }; }
        case "import": {
          const p = detectAndParse(msg.text ?? ""); const fresh = newImports(sessionsOf(p), await listSessions());   // same export again: nothing new
          await applyEdit(fresh);   // all sessions of one import in one transaction
          const { lastNudge } = await browser.storage.local.get("lastNudge"); const now = Date.now();
          const nudge = upgradeNudge({ plan: await plan(), importedTabs: p.tabs, lastNudge: (lastNudge as number) ?? null, now });
          if (nudge) await browser.storage.local.set({ lastNudge: now });
          return { ok: true, id: p.session.id, tabs: p.tabs, groups: p.groups, nudge, format: p.format, sessions: fresh.length };
        }
        case "export-text": {   // v0.3: Markdown / URL list / CSV of one session or all, built here, downloaded by the page
          const all = await listSessions(); const pick = msg.id ? all.filter((x) => x.id === msg.id) : all;
          if (!pick.length) return { ok: false, error: "Nothing saved yet to export." };
          const f = msg.name === "html" ? { text: toBookmarksHtml(pick), ext: "html", mime: "text/html" } : msg.name === "md" ? { text: toMarkdown(pick), ext: "md", mime: "text/markdown" } : msg.name === "csv" ? { text: toCsv(pick), ext: "csv", mime: "text/csv" } : { text: toUrlList(pick), ext: "txt", mime: "text/plain" };
          return { ok: true, ...f, fileName: exportName(msg.id ? pick[0]!.name : "all-sessions", f.ext) };
        }
        case "search": return { ok: true, hits: searchTabs(await listSessions(), msg.text ?? "") };
        case "note-set": {   // v2.3: note in text, tags as "a, b" in name; a note makes a snapshot a kept session, like a star
          const s = await getSession(msg.id ?? ""); if (!s) return GONE; if (changedSince(s, msg.v)) return CHANGED;
          const next = withNote(s, msg.text ?? "", msg.name ?? ""); if ((next.note || next.tags) && next.kind === "auto") next.kind = "manual";
          const r = await edit([s], [next], [], false); return { ...r, note: next.note ?? "", tags: next.tags ?? [] };
        }
        case "rename": { const s = await getSession(msg.id ?? ""); if (!s) return GONE; if (changedSince(s, msg.v)) return CHANGED; return edit([s], [{ ...s, name: clip(msg.name, CAPS.name) || s.name }], [], msg.scope !== "quiet"); }
        case "cleanup-preview": { if ((await plan()) !== "pro") return { ok: false, error: "pro" }; const t = await openTabs(); return { ok: true, duplicates: findDuplicates(t).length, stale: findStale(t, STALE_DAYS).length, days: STALE_DAYS }; }
        case "cleanup": { // saves everything first, so a cleanup can always be undone from the list
          if ((await plan()) !== "pro") return { ok: false, error: "pro" };
          const t = await openTabs(); const ids = [...new Set([...findDuplicates(t), ...(msg.name === "stale" ? findStale(t, STALE_DAYS) : [])])];
          if (!ids.length) return { ok: true, closed: 0 };
          await putSession(await captureAll(br, "manual", "Before cleanup"));
          await browser.tabs.remove(ids); return { ok: true, closed: ids.length };
        }
        case "timeline": { if ((await plan()) !== "pro") return { ok: false, error: "pro" }; return { ok: true, timeline: tabTimeline(await listSessions(), msg.text ?? "") }; }
        case "daily-backup": { await browser.storage.local.set({ dailyBackupOn: msg.name === "on" }); return { ok: true, made: msg.name === "on" ? await dailyBackup() : null }; }
        case "drive-status": {
          const st = (await browser.storage.local.get(["driveOn", "lastDriveAt", "lastDriveError", "lastVerifiedAt", "lastVerifyOk"])) as DriveState;
          return { ok: true, ready: hasClientId(), pro: (await plan()) === "pro", on: !!st.driveOn && (await browser.permissions.contains({ permissions: ["identity"] })), lastAt: st.lastDriveAt ?? null, error: st.lastDriveError ?? null,
            locked: !!(await vaultNow()), verifiedAt: st.lastVerifiedAt ?? null, verifyOk: st.lastVerifyOk ?? null,
            ...(await (async () => { const y = (await browser.storage.local.get(["syncOn", "lastSyncAt", "syncLocked", "syncSkipped"])) as SyncState; return { syncOn: !!y.syncOn, lastSyncAt: y.lastSyncAt ?? null, syncLocked: y.syncLocked ?? 0, syncSkipped: y.syncSkipped ?? 0 }; })()) };
        }
        case "drive-connect": {   // the page asked for the "identity" permission first, inside the user's click
          if ((await plan()) !== "pro") return { ok: false, error: "pro" };
          if (!hasClientId()) return { ok: false, error: "Google Drive backup isn't available yet. Your tabs are safe on this computer, and you can save a backup file any time." };
          try { await driveDeps.token(true); await driveList(driveDeps); } catch (e) { return { ok: false, error: e instanceof DriveError ? e.message : "Google sign-in was cancelled. Press Connect again when you're ready." }; }
          await browser.storage.local.set({ driveOn: true, lastDriveError: null });
          try { return { ok: true, ...(await driveOnce(true)) }; } catch (e) { return { ok: false, error: driveMsg(e) }; }
        }
        case "drive-now": { try { return { ok: true, ...(await driveOnce(true)) }; } catch (e) { return { ok: false, error: driveMsg(e) }; } }
        case "drive-list": {
          try { return { ok: true, files: (await driveList(driveDeps)).map((f) => ({ id: f.id, createdTime: f.createdTime, size: f.size, sessions: Number(f.appProperties.sessions ?? 0), tabs: Number(f.appProperties.tabs ?? 0), device: f.appProperties.device ?? "", locked: f.appProperties.enc === "aesgcm" })) }; }
          catch (e) { return { ok: false, error: driveMsg(e) }; }
        }
        case "drive-preview": case "drive-restore": {
          try {
            const p = parseBackup(await openBackup(msg.id ?? "", msg.text));
            const written = msg.type === "drive-restore" ? await restoreAll(keepRestored(p.sessions)) : p.sessions.length;   // restore: only new or changed sessions
            return { ok: true, sessions: written, tabs: p.tabs, groups: p.groups, skipped: p.skipped };
          } catch (e) { return e instanceof LockedError ? { ok: false, error: "locked", message: e.message } : { ok: false, error: plainError(e) }; }
        }
        case "drive-lock": {   // v2.0: lock every new Drive backup with the person's own passphrase (never stored)
          if ((await plan()) !== "pro") return { ok: false, error: "pro" };
          const issue = passphraseIssue(msg.text ?? ""); if (issue) return { ok: false, error: issue };
          await browser.storage.local.set({ vault: await toStored(await newVault(msg.text ?? "")) });
          try { return { ok: true, ...(await driveOnce(true)) }; } catch (e) { return { ok: true, uploaded: false, warn: driveMsg(e) }; }
        }
        case "drive-unlock": {   // stop locking new backups; backups already locked keep needing the passphrase
          await browser.storage.local.remove("vault");
          try { return { ok: true, ...(await driveOnce(true)) }; } catch (e) { return { ok: true, uploaded: false, warn: driveMsg(e) }; }
        }
        case "drive-verify": {   // the "Check my backup" button: open the newest backup in Drive right now
          try {
            const [f] = await driveList(driveDeps);
            if (!f) return { ok: false, error: "No backups in your Google Drive yet." };
            const p = parseBackup(await openBackup(f.id, msg.text));
            await browser.storage.local.set({ lastVerifiedAt: Date.now(), lastVerifyOk: true });
            return { ok: true, at: Date.parse(f.createdTime) || null, sessions: p.sessions.length, tabs: p.tabs };
          } catch (e) {
            if (e instanceof LockedError) return { ok: false, error: "locked", message: e.message };
            if (!(e instanceof DriveError) || e.kind === "bad") await browser.storage.local.set({ lastVerifiedAt: Date.now(), lastVerifyOk: false });
            return { ok: false, error: e instanceof DriveError ? e.message : plainError(e) };
          }
        }
        // ---- v2.2
        case "sync-set": {
          if (msg.name === "on" && (await plan()) !== "pro") return { ok: false, error: "pro" };
          await browser.storage.local.set({ syncOn: msg.name === "on" });
          if (msg.name !== "on") return { ok: true };
          try { return { ok: true, ...(await syncOnce()) }; } catch (e) { return { ok: true, added: 0, warn: driveMsg(e) }; }
        }
        case "sync-now": { try { return { ok: true, ...(await syncOnce()) }; } catch (e) { return { ok: false, error: driveMsg(e) }; } }
        case "restore-mode-set": {
          if (!["big", "always", "never"].includes(msg.name ?? "")) return { ok: false, error: "Pick one of the choices." };
          await browser.storage.local.set({ restoreMode: msg.name }); return { ok: true };
        }
        case "space-list": {
          const win = await browser.windows.getLastFocused({ windowTypes: ["normal"] }).catch(() => null /* retried */);
          const { spaces: act } = (await browser.storage.session.get("spaces").catch(() => ({}))) as { spaces?: Record<string, string> };
          const list = (await listSessions()).filter(isSpace).sort((a, b) => a.name.localeCompare(b.name));
          return { ok: true, active: (win?.id !== undefined && act?.[String(win.id)]) || null, spaces: list.map((s) => ({ id: s.id, name: s.name, tabs: countTabs(s).tabs })) };
        }
        case "space-new": case "space-switch": {
          if (spacing) return { ok: false, error: "Switching. One moment." };
          spacing = true;
          try { return await spaceMove(msg.type === "space-new" ? { name: msg.name ?? "" } : { id: msg.id ?? "" }); } finally { spacing = false; }
        }
        case "diff": case "diff-reopen": {
          const since = (SINCE.find((x) => x.id === msg.name)?.id ?? "morning") as Since;
          const then = baseline(await listSessions(), since, Date.now());
          if (!then) return { ok: true, none: true };
          const nowTabs = (await browser.tabs.query({})).filter((t) => !t.incognito).map((t) => ({ url: t.url ?? "" }));
          const d = diffTabs(then, nowTabs);
          if (msg.type === "diff") return { ok: true, at: d.at, gone: d.gone.slice(0, 200), goneCount: d.gone.length, added: d.added, kept: d.kept };
          const pick = msg.url ? d.gone.filter((t) => t.url === msg.url) : d.gone;
          if (!pick.length) return { ok: false, error: "Those pages are already open." };
          const out = await restore(br, { id: "diff", name: "", createdAt: Date.now(), kind: "manual", windows: [{ tabs: pick, groups: [] }] }, undefined, undefined, [], false,
            pick.length === 1 ? (await browser.windows.getLastFocused({ windowTypes: ["normal"] })).id : undefined, lazyAtFor((await browser.storage.local.get("restoreMode")).restoreMode));
          return { ok: true, tabs: out.tabs };
        }
        // ---- v2.1
        case "rest-status": {
          const cfg = await restCfg(); const tabs = await liveTabs();
          const { restoreMode } = await browser.storage.local.get("restoreMode");
          return { ok: true, rest: cfg.rest, archive: cfg.archive, pro: (await plan()) === "pro", resting: tabs.filter((t) => t.discarded).length, open: tabs.filter((t) => !t.incognito).length, restoreMode: ["always", "never"].includes(restoreMode as string) ? restoreMode : "big" };
        }
        case "rest-set": {
          const m = Number(msg.name); if (!(REST_CHOICES as readonly number[]).includes(m)) return { ok: false, error: "Pick one of the choices." };
          await browser.storage.local.set({ restMinutes: m }); return { ok: true };
        }
        case "archive-set": {
          const h = Number(msg.name); if (!(ARCHIVE_CHOICES as readonly number[]).includes(h)) return { ok: false, error: "Pick one of the choices." };
          if (h > 0 && (await plan()) !== "pro") return { ok: false, error: "pro" };
          await browser.storage.local.set({ archiveHours: h }); return { ok: true };
        }
        case "rest-now": return { ok: true, ...(await restOnce(true)) };
        case "group-sites": {   // the window in front only; nothing is closed, only grouped
          let windowId: number | undefined; try { windowId = (await browser.windows.getLastFocused({ windowTypes: ["normal"] })).id; } catch { /* none */ }
          const tabs = (await liveTabs()).filter((t) => t.windowId === windowId && !t.incognito);
          let groups = 0, tabsGrouped = 0;
          for (const g of groupBySite(tabs)) {
            try { const gid = await browser.tabs.group({ tabIds: g.tabIds as [number, ...number[]], createProperties: { windowId: g.windowId } }); await browser.tabGroups.update(gid, { title: groupTitle(g.site), collapsed: false }); groups++; tabsGrouped += g.tabIds.length; }
            catch { /* a tab closed meanwhile */ }
          }
          return { ok: true, groups, tabs: tabsGrouped };
        }
        case "snooze-add": {   // the popup's "Snooze this tab": the tab in front of the last used window
          const c = SNOOZE_CHOICES.find((x) => x.id === msg.id); if (!c) return { ok: false, error: "Pick when it should come back." };
          const [t] = await browser.tabs.query({ active: true, lastFocusedWindow: true });
          if (!t?.id || !/^https?:\/\//i.test(t.url ?? "")) return { ok: false, error: "Only web pages can be snoozed." };
          return { ok: true, wakeAt: await snoozeTab(t.id, c.id) };
        }
        case "snooze-list": return { ok: true, snoozed: (await snoozedList()).map((s) => ({ id: s.id, url: s.url, title: s.title, wakeAt: s.wakeAt })) };
        case "snooze-open": case "snooze-cancel": {
          return withSnooze(async () => {
            const list = await snoozedList(); const hit = list.find((s) => s.id === msg.id); if (!hit) return { ok: false, error: "That snoozed tab is gone." };
            if (msg.type === "snooze-open" && !(await openSnoozed([hit], true)).has(hit.id)) return { ok: false, error: "That tab couldn't open. It is still snoozed." };
            const rest = list.filter((s) => s.id !== hit.id); await browser.storage.local.set({ snoozed: rest }); await scheduleSnooze(rest);
            return { ok: true };
          });
        }
        case "drive-disconnect": {
          await browser.storage.local.set({ driveOn: false });
          try { const t = await driveDeps.token(false); await driveDeps.dropToken(t); await fetch(`https://oauth2.googleapis.com/revoke?token=${encodeURIComponent(t)}`, { signal: AbortSignal.timeout(8000), method: "POST" }); } catch { /* already signed out */ }
          await browser.permissions.remove({ permissions: ["identity"] }).catch(() => false);
          return { ok: true };
        }
        case "export": { const now = Date.now(); await browser.storage.local.set({ lastFileAt: now }); return { ok: true, fileName: backupFileName(now), json: JSON.stringify(toBackup(await listSessions(), now)) }; }
        case "share-open": { try { return { ok: true, ...(await openShared(msg.text ?? "")) }; } catch { return { ok: false, error: "This link is damaged or incomplete. Ask your friend to send it again." }; } }
        case "share-save": {
          let sh: Awaited<ReturnType<typeof decodeShare>>; try { sh = await decodeShare(msg.text ?? ""); } catch { return { ok: false, error: "This link is damaged or incomplete. Ask your friend to send it again." }; }
          const s = shareToSession(sh, newId()); await putSession(s); return { ok: true, id: s.id, tabs: sh.tabs };
        }
        case "refer-status": {
          const { code } = await myCode(); const { invitedBy } = await browser.storage.local.get("invitedBy");
          return { ok: true, code, invitedBy: typeof invitedBy === "string" ? invitedBy : null };
        }
        case "invite-use": return { ...(await useInvite(msg.name)) };
        case "refer-claim": return claimRewards();
        case "pack-add": {
          const pk = PACKS.find((x) => x.id === msg.id); if (!pk) return { ok: false, error: "That starter pack is gone." };
          const s = shareToSession({ name: pk.title, groups: [{ title: pk.title, color: pk.color, tabs: pk.tabs.map(([url, title]) => ({ url, title })) }] }, newId());
          await putSession(s);
          if (msg.scope === "open") await restore(browser, s);
          return { ok: true, id: s.id, tabs: pk.tabs.length };
        }
        case "autogroup-list": { const r = await autoRules(); return { ok: true, on: r.on, rules: r.rules }; }
        case "autogroup-set": {
          let input: { on?: unknown; rules?: unknown }; try { input = JSON.parse(msg.text ?? "{}"); } catch { return { ok: false, error: "Something went wrong. Try again." }; }
          const rules = checkRules(input.rules ?? []); if (typeof rules === "string") return { ok: false, error: rules };
          await browser.storage.local.set({ autoGroups: rules, autoGroupOn: input.on === true }); ruleCache = null;
          return { ok: true, on: input.on === true, rules };
        }
        case "schedule-list": return { ok: true, schedules: await schedules(), max: (await plan()) === "pro" ? SCHEDULES.pro : SCHEDULES.free };
        case "schedule-set": {
          let input: Partial<Schedule>; try { input = JSON.parse(msg.text ?? "{}"); } catch { return { ok: false, error: "Something went wrong. Try again." }; }
          const sess = await getSession(String(input.sessionId ?? "")); if (!sess) return { ok: false, error: "Pick a saved session first." };
          const s = checkSchedule({ ...input, id: typeof input.id === "string" && input.id ? input.id.slice(0, 60) : newId(), name: sess.name });
          if (typeof s === "string") return { ok: false, error: s };
          const list = await schedules(); const i = list.findIndex((x) => x.id === s.id);
          const max = (await plan()) === "pro" ? SCHEDULES.pro : SCHEDULES.free;
          if (i < 0 && list.length >= max) return { ok: false, error: max === SCHEDULES.free ? "Free has 1 schedule. Pro has up to 20." : `You can have up to ${max} schedules.` };
          if (i < 0) list.push(s); else list[i] = s;
          await browser.storage.local.set({ schedules: list }); await armSchedules(); return { ok: true, schedule: s };
        }
        case "schedule-delete": {
          const list = (await schedules()).filter((x) => x.id !== msg.id); await browser.storage.local.set({ schedules: list }); await armSchedules(); return { ok: true };
        }
        case "focus-start": {
          const minutes = Number(msg.name); if (!Number.isInteger(minutes) || minutes < 1 || minutes > 240) return { ok: false, error: "Pick how many minutes." };
          if ((await plan()) !== "pro") return { ok: false, error: "pro" };
          const [t] = await browser.tabs.query({ active: true, lastFocusedWindow: true });
          if (!t?.windowId || t.incognito) return { ok: false, error: "Open a normal window first." };
          const groupId = t.groupId !== undefined && t.groupId >= 0 ? t.groupId : null;
          const label = groupId !== null ? ((await browser.tabGroups.get(groupId).catch(() => null))?.title || "this tab group") : "this window";
          const f: Focus = { until: Date.now() + minutes * 6e4, minutes, windowId: t.windowId, groupId, label };
          await browser.storage.local.set({ focus: f }); browser.alarms.create("focus", { when: f.until }); browser.alarms.create("focus-tick", { periodInMinutes: 1 });
          await focusBadge(); return { ok: true, focus: f };
        }
        case "focus-stop": { if (msg.name === "now") await endFocus(); else { await browser.storage.local.remove("focus"); await browser.alarms.clear("focus"); await browser.alarms.clear("focus-tick"); await focusBadge(); } return { ok: true }; }
        case "focus-status": { const f = await focusNow(); return { ok: true, focus: f, left: focusLeft(f) }; }
        case "preview-backup": { const p = parseBackup(msg.text ?? ""); return { ok: true, sessions: p.sessions.length, tabs: p.tabs, groups: p.groups, skipped: p.skipped, damaged: await damagedCount(p.sessions) }; }
        case "restore-backup": { const p = parseBackup(msg.text ?? ""); return { ok: true, sessions: await restoreAll(keepRestored(p.sessions)), tabs: p.tabs }; }   // v2.8.1: what you restore stays
        default: return (await pointsMsg(pointDeps, msg)) ?? { ok: false, error: "unknown message" };
      }
    })().then((r) => { const u = usageOf(msg, (r ?? {}) as Record<string, unknown>); if (u) void track(u[0], u[1]); reply(r); if (msg.type !== "status") spareSoon(); }, (e) => reply({ ok: false, error: plainError(e) }));
    return true; // async reply
  });
});
