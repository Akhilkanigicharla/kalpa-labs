// v2.2 (12 Dec 2026): spaces, sync between computers, restored-tab mode, "What changed?".
import { describe, expect, it } from "vitest";
import { LAZY_AT, lazyAtFor } from "../lib/capture";
import { baseline, diffTabs } from "../lib/diff";
import { download, driveFileName, pack, unpack, upload, type DriveFile } from "../lib/drive";
import { checkMsg } from "../lib/messages";
import type { Session } from "../lib/model";
import { FREE_SPACES, isSpace, MAX_SPACES, openPart, planLeave, SPACE_SOURCE, spaceNameIssue } from "../lib/spaces";
import { cleanPulled, newDeviceId, syncable, toPull } from "../lib/sync";
import { keyFor, LockedError, newVault, unlock } from "../lib/vault";
import { fakeDrive } from "./fake-drive";

const NOW = new Date(2026, 11, 12, 15, 0, 0).getTime();
const H = 3_600_000;
const sess = (id: string, at: number, urls: string[], o: Partial<Session> = {}): Session => ({ id, name: id, createdAt: at, kind: "auto", windows: [{ tabs: urls.map((url) => ({ url, title: url })), groups: [] }], ...o });

describe("spaces", () => {
  it("names: required, no duplicates (any case), at most 12", () => {
    expect(spaceNameIssue("  ", [])).toMatch(/Give the space a name/);
    expect(spaceNameIssue("work", ["Work"])).toMatch(/already have/);
    expect(spaceNameIssue("New", Array.from({ length: MAX_SPACES }, (_, i) => `S${i}`))).toMatch(/up to 12/);
    expect(spaceNameIssue("Study", ["Work"])).toBeNull();
  });
  it("Free makes 3 spaces, Pro up to 12; nothing already made is taken away", () => {
    expect(FREE_SPACES).toBe(3);
    expect(spaceNameIssue("Third", ["A", "B"], false)).toBeNull();
    expect(spaceNameIssue("Fourth", ["A", "B", "C"], false)).toMatch(/Free includes 3 spaces\. Pro gives you up to 12; your spaces stay/);
    expect(spaceNameIssue("Fourth", ["A", "B", "C"], true)).toBeNull();
    expect(spaceNameIssue("Sixth", ["A", "B", "C", "D", "E"], false)).toMatch(/Free includes 3/);   // trial left 5: kept, just no new ones
    expect(spaceNameIssue("a", ["A", "B", "C"], false)).toMatch(/already have/);   // the clearer message wins
  });
  it("leaving a window: pinned tabs stay, web tabs and their groups are stored, every loose tab closes", () => {
    const tabs = [{ id: 1, url: "https://mail.test/", title: "Mail", pinned: true }, { id: 2, url: "https://a.test/", title: "A", pinned: false, groupId: 7 },
      { id: 3, url: "https://b.test/", title: "", pinned: false }, { id: 4, url: "chrome://newtab/", title: "New Tab", pinned: false }];
    const p = planLeave(tabs, [{ id: 7, title: "Launch", color: "blue", collapsed: true }, { id: 8, title: "Unused", color: "red" }]);
    expect(p.close).toEqual([2, 3, 4]);
    expect(p.store.tabs).toEqual([{ url: "https://a.test/", title: "A", groupKey: "7" }, { url: "https://b.test/", title: "https://b.test/", groupKey: null }]);
    expect(p.store.groups).toEqual([{ key: "7", title: "Launch", color: "blue", collapsed: true }]);
  });
  it("switching never closes a tab it could not save (local files, settings pages); empty new tabs do close", () => {
    const tabs = [{ id: 1, url: "file:///home/me/report.pdf", title: "report.pdf", pinned: false }, { id: 2, url: "chrome://settings/", title: "Settings", pinned: false },
      { id: 3, url: "https://a.test/", title: "A", pinned: false }, { id: 4, url: "about:blank", title: "", pinned: false }, { id: 5, url: "edge://newtab/", title: "", pinned: false }];
    const p = planLeave(tabs, []);
    expect(p.close).toEqual([3, 4, 5]);
    expect(p.store.tabs.map((t) => t.url)).toEqual(["https://a.test/"]);
  });
  it("a space opens without pinned tabs and is marked as a space", () => {
    const s = sess("w", NOW, [], { kind: "manual", source: SPACE_SOURCE, windows: [{ tabs: [{ url: "https://pin.test/", title: "p", pinned: true }, { url: "https://x.test/", title: "x" }], groups: [] }] });
    expect(isSpace(s)).toBe(true); expect(isSpace({ source: "onetab" })).toBe(false);
    expect(openPart(s).windows[0]!.tabs.map((t) => t.url)).toEqual(["https://x.test/"]);
    expect(openPart({ ...s, windows: [{ tabs: [{ url: "https://pin.test/", title: "p", pinned: true }], groups: [] }] }).windows).toEqual([]);
  });
});

describe("what changed", () => {
  const today8 = new Date(2026, 11, 12, 8, 0).getTime(), today9 = new Date(2026, 11, 12, 9, 0).getTime(), yday = NOW - 25 * H;
  const all = [sess("y", yday, ["https://old.test/"]), sess("m8", today8, ["https://a.test/", "https://b.test/", "https://b.test", "chrome://x/"]),
    sess("m9", today9, ["https://c.test/"]), sess("h", NOW - 2 * H, ["https://d.test/"]), sess("manual", NOW - 90 * 60_000, ["https://e.test/"], { kind: "manual" }),
    sess("space", NOW - 3 * H, ["https://s.test/"], { kind: "manual", source: "space" })];
  it("picks the first snapshot today, the newest an hour back, and the one from yesterday", () => {
    expect(baseline(all, "morning", NOW)?.id).toBe("m8");
    expect(baseline(all, "hour", NOW)?.id).toBe("h");   // the newer manual save loses to an automatic snapshot
    expect(baseline(all, "yesterday", NOW)?.id).toBe("y");
    expect(baseline([], "morning", NOW)).toBeNull();
  });
  it("lists each closed page once, ignores trailing slashes and non-web pages, and counts new pages", () => {
    const d = diffTabs(all[1]!, [{ url: "https://b.test/" }, { url: "https://new.test/" }, { url: "chrome://newtab/" }]);
    expect(d.gone.map((t) => t.url)).toEqual(["https://a.test/"]);
    expect(d.kept).toBe(1); expect(d.added).toBe(1); expect(d.at).toBe(today8);
  });
});

describe("restored tabs: asleep for big sessions, always or never", () => {
  it("maps the setting to the size above which tabs open asleep", () => {
    expect(lazyAtFor("big")).toBe(LAZY_AT); expect(lazyAtFor(undefined)).toBe(LAZY_AT);
    expect(lazyAtFor("always")).toBe(0); expect(lazyAtFor("never")).toBe(Number.POSITIVE_INFINITY);
  });
});

describe("sync between computers (through the person's own Drive folder)", () => {
  const A = newDeviceId(), B = newDeviceId(), C = newDeviceId();
  const f = (id: string, dev: string, t: string): DriveFile => ({ id, name: "x", size: 1, createdTime: t, appProperties: { format: "tab-lifeboat-backup", deviceId: dev } });
  it("takes only the newest backup of each other computer, and only once", () => {
    const files = [f("1", A, "2026-12-12T10:00:00Z"), f("2", B, "2026-12-12T09:00:00Z"), f("3", B, "2026-12-12T11:00:00Z"), f("4", C, "2026-12-12T08:00:00Z"), f("5", "junk", "2026-12-12T12:00:00Z")];
    expect(toPull(files, A, {}).map((x) => x.id).sort()).toEqual(["3", "4"]);
    expect(toPull(files, A, { [B]: "2026-12-12T11:00:00Z" }).map((x) => x.id)).toEqual(["4"]);
    expect(toPull(files, A, { [B]: "2026-12-12T11:00:00Z", [C]: "2026-12-12T08:00:00Z" })).toEqual([]);
  });
  it("automatic snapshots stay on their computer; storage junk is dropped", () => {
    expect(syncable([sess("a", 1, [], { kind: "auto" }), sess("m", 1, [], { kind: "manual" }), sess("i", 1, [], { kind: "import" })]).map((s) => s.id)).toEqual(["m", "i"]);
    expect(cleanPulled({ [A]: "2026-12-12T10:00:00Z", bad: "x", [B]: "not a date" })).toEqual({ [A]: "2026-12-12T10:00:00Z" });
    expect(cleanPulled(null)).toEqual({}); expect(newDeviceId()).toMatch(/^[a-f0-9]{24}$/);
  });
  it("another computer's locked backup opens with the remembered key after its passphrase was typed once", async () => {
    const d = fakeDrive(); const theirs = await newVault("shared family phrase", 2000);
    const file = await upload(d.deps, await pack('{"hello":"ట"}', theirs), { name: driveFileName(NOW), appProperties: { format: "tab-lifeboat-backup", enc: "aesgcm", deviceId: B } });
    const bytes = await download(d.deps, file.id);
    const mine = await newVault("my own phrase here", 2000);
    await expect(unlock(bytes, { vault: mine })).rejects.toBeInstanceOf(LockedError);
    const remembered = await keyFor(bytes, "shared family phrase");
    expect(await unpack(bytes, { vault: mine, known: [remembered] })).toBe('{"hello":"ట"}');
  });
});

describe("new messages pass the gate", () => {
  it("sync, restore mode, spaces and what-changed messages are known", () => {
    for (const type of ["sync-set", "sync-now", "restore-mode-set", "space-list", "space-new", "space-switch", "diff", "diff-reopen"]) expect(checkMsg({ type })?.type).toBe(type);
  });
});

describe("confirmation boxes in every language (triple check, 12 Dec 2026)", () => {
  it("each of the 5 confirm() texts is translated, and a session name inside stays as typed", async () => {
    const { translate } = await import("../lib/i18n");
    const texts = ['Close these tabs? All open tabs are saved first as "Before cleanup", so you can restore them.',
      "Stop backing up to Google Drive? Backups already in your Drive stay there and can be restored if you connect again.",
      "Stop locking new backups? Backups that are already locked still need your passphrase to open.", "Cancel this snooze? The tab won't come back by itself."];
    for (const l of ["ro", "es", "de", "fr", "pt", "hi", "ja", "ru", "id", "it", "tr", "pl"]) {
      for (const t of texts) expect(translate(t, l)).not.toBe(t);
      const d = translate('Delete "Thesis 📚 तेलुगु" forever? This can\'t be undone.', l);
      expect(d).toContain("Thesis 📚 तेलुगु"); expect(d).not.toMatch(/forever/);
    }
  });
});
