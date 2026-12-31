// Sessions live in IndexedDB (not chrome.storage, whose quota and wipe-on-update stories sank OneTab users).
import { openDB, type IDBPDatabase } from "idb";
import { restorePlan } from "./backup";
import { closedToDrop } from "./closed";
import { FUTURE_SLACK } from "./points";
import type { Session } from "./model";

export const LIMITS = { freeAutoSnapshots: 3, proAutoDays: 90 }; // pending CEO approval (E7)
export const TRASH_DAYS = 7;   // A231: "Delete" moves a session to Recently deleted for this long
export type Trashed = Session & { deletedAt: number };

let dbp: Promise<IDBPDatabase> | null = null;
function db() {
  dbp ??= openDB("tab-lifeboat", 2, { upgrade(d, old) {
    if (old < 1) { const s = d.createObjectStore("sessions", { keyPath: "id" }); s.createIndex("createdAt", "createdAt"); s.createIndex("kind", "kind"); }
    if (old < 2) d.createObjectStore("trash", { keyPath: "id" });   // v2 (A231): sessions kept 7 days after Delete
  } });
  return dbp;
}
export async function _clearForTests() { const d = await db(); await d.clear("sessions"); await d.clear("trash"); }

/** Data read back from IndexedDB is checked before use: a record without an id or a windows list (old bug, manual edit) is ignored. */
const valid = (s: unknown): s is Session => !!s && typeof (s as Session).id === "string" && Array.isArray((s as Session).windows)
  && (s as Session).windows.every((w) => !!w && Array.isArray(w.tabs) && Array.isArray(w.groups ?? []));
export async function putSession(s: Session) { await (await db()).put("sessions", s); return s; }
/** Old or hand-edited records may lack `groups`; every reader gets a complete shape. */
const whole = (s: Session): Session => (s.windows.every((w) => Array.isArray(w.groups)) ? s : { ...s, windows: s.windows.map((w) => ({ ...w, groups: w.groups ?? [] })) });
export async function getSession(id: string): Promise<Session | undefined> { const s = await (await db()).get("sessions", id); return valid(s) ? whole(s) : undefined; }
export async function listSessions(): Promise<Session[]> {
  const all = (await (await db()).getAllFromIndex("sessions", "createdAt")) as unknown[];
  return all.filter(valid).map(whole).reverse(); // newest first
}

/** v0.3 edits: one transaction writes every changed session first, then moves emptied/merged ones to Recently deleted.
 *  Either all of it happens or none of it (IndexedDB aborts the whole transaction on any error). */
export async function applyEdit(puts: Session[], trashIds: string[] = [], now = Date.now()) {
  const tx = (await db()).transaction(["sessions", "trash"], "readwrite");
  const ss = tx.objectStore("sessions"), tr = tx.objectStore("trash");
  await all(tx, async () => {
    for (const s of puts) await ss.put(s);
    for (const id of trashIds) { const s = (await ss.get(id)) as Session | undefined; if (s) { await tr.put({ ...s, deletedAt: now }); await ss.delete(id); } }
  });
}
/** A request can throw before IndexedDB sees it (bad key, uncloneable value); that does NOT abort the transaction by
 *  itself, so abort it here: none of the earlier writes are kept. */
async function all(tx: { abort(): void; done: Promise<void> }, work: () => Promise<void>) {
  try { await work(); } catch (e) { try { tx.abort(); } catch { /* already finished */ } await tx.done.catch(() => {}); throw e; }
  await tx.done;
}
/** Undo of applyEdit: put the old copies back and take the trashed ones out of Recently deleted, in one transaction. */
export async function undoEdit(prev: Session[], trashIds: string[] = []) {
  const tx = (await db()).transaction(["sessions", "trash"], "readwrite");
  const ss = tx.objectStore("sessions"), tr = tx.objectStore("trash");
  await all(tx, async () => { for (const s of prev) await ss.put(s); for (const id of trashIds) await tr.delete(id); });
}

/** v0.5.1 history thinning (Pro and trial). A snapshot every 5 minutes for 90 days would be ~26,000 copies of every tab
 *  (hundreds of MB, a slow popup). Keep: everything from the last 2 hours, the newest one per hour for the last 2 days,
 *  the newest one per day up to 90 days. That is at most ~24 + 48 + 90 ≈ 160 snapshots, and every day stays reachable.
 *  Same idea as Time Machine and Workona's 90-day backups. Pure: returns the ids to keep. */
export function thinHistory(autos: Pick<Session, "id" | "createdAt">[], now: number): Set<string> {
  const keep = new Set<string>(); const hour = 36e5, day = 864e5;
  const seen = new Set<string>();
  for (const s of [...autos].sort((a, b) => b.createdAt - a.createdAt)) {   // newest first: the newest in each bucket wins
    const age = now - s.createdAt;
    if (age > LIMITS.proAutoDays * day) continue;
    if (age <= 2 * hour) { keep.add(s.id); continue; }
    const bucket = age <= 2 * day ? `h${Math.floor(s.createdAt / hour)}` : `d${Math.floor(s.createdAt / day)}`;
    if (seen.has(bucket)) continue; seen.add(bucket); keep.add(s.id);
  }
  return keep;
}

/** Keep manual and imported sessions forever; prune automatic snapshots by plan. */
export async function pruneAuto(plan: "free" | "pro", now = Date.now(), keep: string[] = [], graceUntil = 0, ageNow = now) {
  // keep = the snapshot the restart banner points at: it must outlive the new snapshots taken after a crash
  // v2.8.1: copies dated in the future (clock was ahead) are left alone and don't count; thinning by age uses ageNow
  const every = (await listSessions()).filter((s) => s.createdAt <= now + FUTURE_SLACK);
  // v2.7 review: "Closed window" copies have their own limit (lib/closed.ts) and never push out a 5-minute snapshot
  const autos = every.filter((s) => s.kind === "auto" && !s.closed && !s.point && !s.kept && !keep.includes(s.id));   // v2.8: restore points have their own limit (lib/points.ts)
  // Free: the newest 3. Pro/trial: thinned history (above). v0.5: snapshots taken during the Pro trial
  // (createdAt <= graceUntil) keep the thinned Pro history even after it ends, so the trial ending deletes nothing new.
  const thin = plan === "pro" ? autos : autos.filter((s) => s.createdAt <= graceUntil);
  const thinned = new Set([...thinHistory(thin, now), ...thinHistory(thin, Math.min(now, ageNow))]);   // new copies thin by the real clock; nothing older goes until the age clock says so
  const newest = new Set(autos.slice(0, LIMITS.freeAutoSnapshots).map((s) => s.id));
  const drop = autos.filter((s) => !thinned.has(s.id) && (plan === "pro" || !newest.has(s.id)));
  return dropAutos([...drop.map((s) => s.id), ...closedToDrop(every.filter((s) => !keep.includes(s.id)))]);
}
/** Deletes the listed snapshots in one transaction, each only if it is still an unstarred automatic one: a snapshot
 *  starred or edited after the list was read (it became "manual") is kept. Returns how many went. */
export async function dropAutos(ids: string[]) {
  const tx = (await db()).transaction("sessions", "readwrite"); const ss = tx.objectStore("sessions"); let n = 0;
  await all(tx, async () => {
    for (const id of ids) { const s = (await ss.get(id)) as Session | undefined; if (s && s.kind === "auto" && !s.starred && !s.kept) { await ss.delete(id); n++; } }
  });
  return n;
}

/** Restore a backup without eating newer edits (restorePlan). A "(from backup …)" copy already stored is left as it
 *  is, so restoring the same file twice adds nothing. Returns how many sessions were written. */
export async function restoreAll(sessions: Session[]) {
  let n = 0;
  for (const b of sessions) for (const x of restorePlan(await getSession(b.id), b)) {
    if (x.id !== b.id && (await getSession(x.id))) continue;
    await putSession(x); n++;
  }
  return n;
}

/** A231: Delete moves the session to "trash" in one transaction, so it is never in both lists or in neither. */
export async function trashSession(id: string, now = Date.now()) {
  const tx = (await db()).transaction(["sessions", "trash"], "readwrite");
  const s = (await tx.objectStore("sessions").get(id)) as Session | undefined;
  if (s) { await tx.objectStore("trash").put({ ...s, deletedAt: now }); await tx.objectStore("sessions").delete(id); }
  await tx.done; return !!s;
}
export async function undeleteSession(id: string) {
  const tx = (await db()).transaction(["sessions", "trash"], "readwrite");
  const t = (await tx.objectStore("trash").get(id)) as Trashed | undefined;
  // v2.8.1: if a session with this id is live again (restored from a file and edited), both are kept: the deleted one comes back as a copy
  if (t) { const { deletedAt: _, ...s } = t; const live = await tx.objectStore("sessions").get(id); await tx.objectStore("sessions").put(live ? { ...s, id: `${id}-${Date.now().toString(36)}` } : s); await tx.objectStore("trash").delete(id); }
  await tx.done; return !!t;
}
/** v2.8.1: keeps a copy in Recently deleted (7 days) without touching the session list: a space's tabs before a switch. */
export async function trashCopy(s: Session, now = Date.now()) { await (await db()).put("trash", { ...s, deletedAt: now }); }
export async function deleteForever(id: string) {
  const d = await db(); const had = !!(await d.get("trash", id)); await d.delete("trash", id); return had;
}
/** v2.6 "Delete all saved sessions": everything moves to Recently deleted in one transaction (7 days to change your mind). */
export async function trashAll(now = Date.now()): Promise<string[]> {
  const tx = (await db()).transaction(["sessions", "trash"], "readwrite"); const ids: string[] = [];
  for (const s of (await tx.objectStore("sessions").getAll()) as Session[]) { await tx.objectStore("trash").put({ ...s, deletedAt: now }); await tx.objectStore("sessions").delete(s.id); ids.push(s.id); }
  await tx.done; return ids;
}
/** v2.6 "Empty Recently deleted": gone for good now, without waiting 7 days. Returns how many went. */
export async function emptyTrash(): Promise<number> {
  const d = await db(); const n = await d.count("trash"); await d.clear("trash"); return n;
}
/** Drops sessions deleted more than TRASH_DAYS ago; returns how many went. */
export async function purgeTrash(now = Date.now()) {
  const d = await db(); let n = 0;
  for (const t of (await d.getAll("trash")) as Trashed[]) if (now - t.deletedAt > TRASH_DAYS * 864e5) { await d.delete("trash", t.id); n++; }
  return n;
}
/** Recently deleted, newest first. Reading never deletes (v2.8.1: purgeTrash, on the age clock, is the one place
 *  that does). With `ageNow`, items past 7 days by that clock are hidden, as the popup shows them. */
export async function listTrash(ageNow?: number): Promise<Trashed[]> {
  const all = ((await (await db()).getAll("trash")) as Trashed[]).sort((a, b) => b.deletedAt - a.deletedAt);
  return ageNow === undefined ? all : all.filter((t) => ageNow - t.deletedAt <= TRASH_DAYS * 864e5);
}
