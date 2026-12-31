// v2.9 spare copy (lib/spare.ts): if the session database comes back empty, your sessions come back by themselves.
import { describe, expect, it } from "vitest";
import type { Session } from "../lib/model";
import { healedNote, syncSpare } from "../lib/spare";
import { translate } from "../lib/i18n";

const NOW = Date.UTC(2026, 11, 24), DAY = 864e5;
const ses = (id: string, kind: Session["kind"] = "manual", at = NOW): Session => ({ id, name: id, createdAt: at, kind, windows: [{ tabs: [{ url: `https://example.com/${id}`, title: id, pinned: false }], groups: [] }] } as unknown as Session);
function world(start: Session[]) {
  let db = [...start]; const trash: Session[] = []; const m: Record<string, unknown> = {};
  const d = {
    store: { get: async (k: string | string[]) => Object.fromEntries((Array.isArray(k) ? k : [k]).filter((x) => x in m).map((x) => [x, m[x]])), set: async (o: Record<string, unknown>) => { Object.assign(m, o); } },
    list: async () => db, trash: async () => trash,
    restoreAll: async (s: Session[]) => { for (const x of s) if (!db.some((y) => y.id === x.id)) db.push(x); return s.length; },
    now: () => NOW,
  };
  return { d, m, wipe: () => { db = []; }, trash, set: (s: Session[]) => { db = s; } };
}

describe("spare copy", () => {
  it("keeps your own sessions and the newest 3 snapshots, never a hundred old ones", async () => {
    const autos = Array.from({ length: 10 }, (_, i) => ses(`a${i}`, "auto", NOW - i * 60_000));
    const w = world([ses("work"), ses("trip"), ...autos]);
    expect(await syncSpare(w.d)).toBe(0);
    const kept = JSON.parse(String(w.m.spare)).sessions.map((s: Session) => s.id);
    expect(kept).toEqual(expect.arrayContaining(["work", "trip", "a0", "a1", "a2"])); expect(kept).toHaveLength(5);
  });
  it("brings everything back when the browser empties the session database, and says so", async () => {
    const w = world([ses("work"), ses("trip"), ses("a0", "auto")]);
    await syncSpare(w.d);
    w.wipe();
    expect(await syncSpare(w.d)).toBe(3);
    expect((await w.d.list()).map((s) => s.id).sort()).toEqual(["a0", "trip", "work"]);
    expect(healedNote(w.m.healed, NOW)).toBe(2);
    expect(healedNote(w.m.healed, NOW + 8 * DAY)).toBeNull();
  });
  it("heals after a fresh snapshot landed in the emptied database too", async () => {
    const w = world([ses("work")]); await syncSpare(w.d);
    w.set([ses("new-auto", "auto")]);
    expect(await syncSpare(w.d)).toBe(1);
    expect((await w.d.list()).map((s) => s.id).sort()).toEqual(["new-auto", "work"]);
  });
  it("never brings back what you deleted yourself", async () => {
    const w = world([ses("work"), ses("trip")]); await syncSpare(w.d);
    w.set([ses("trip")]); w.trash.push(ses("work"));   // "work" moved to Recently deleted
    expect(await syncSpare(w.d)).toBe(0);
    w.trash.push(ses("trip")); w.set([]);
    expect(await syncSpare(w.d)).toBe(0);   // "Delete forever" syncs first (background.ts), while both are still in Recently deleted
    w.trash.length = 0;
    expect(await syncSpare(w.d)).toBe(0); expect(await w.d.list()).toEqual([]);
  });
  it("a damaged spare copy is replaced, not trusted", async () => {
    const w = world([ses("work")]); w.m.spare = "{not json";
    expect(await syncSpare(w.d)).toBe(0);
    expect(JSON.parse(String(w.m.spare)).sessions).toHaveLength(1);
  });
  it("the popup line is translated, with counted forms", () => {
    expect(translate("Your browser emptied Tab Lifeboat's storage, so 5 saved sessions were brought back from the spare copy.", "ru")).toMatch(/5 сохранённых сессий/);
    expect(translate("Your browser emptied Tab Lifeboat's storage, so 1 saved session was brought back from the spare copy.", "de")).toMatch(/1 gespeicherte Sitzung/);
    expect(translate("You have Pro until 24 Dec 2026.", "es")).toBe("Tienes Pro hasta el 24 Dec 2026.");
  });
});
