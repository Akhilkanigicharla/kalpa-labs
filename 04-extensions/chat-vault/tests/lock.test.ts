import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it } from "vitest";
import * as db from "../lib/db";
import { changePass, lockFolder, moveOut, openChat, removeLock, strength, unlockFolder } from "../lib/lock";
import { makeMsg } from "../lib/model";

beforeEach(async () => {
  try { (await Promise.race([db.db(), new Promise<null>((r) => setTimeout(() => r(null), 50))]))?.close(); } catch {}
  db._reset();
  await new Promise((r) => { const q = indexedDB.deleteDatabase(db.DB_NAME); q.onsuccess = q.onerror = q.onblocked = r; });
});
const PASS = "purple elephant river tea";

describe("private folder lock", () => {
  it("seals chats so no readable text is stored, and opens them with the passphrase", async () => {
    const f = await db.addFolder("Health");
    await db.saveChat({ site: "claude", siteChatId: "1", title: "My blood test", url: "", messages: [makeMsg("user", "cholesterol 240 what now")], tags: ["health"] }, "page");
    await db.updateChat("claude:1", { folderId: f.id });
    await lockFolder(f, PASS);
    const raw = (await db.getChat("claude:1"))!;
    expect(JSON.stringify(raw)).not.toMatch(/cholesterol|blood|health/);
    expect(raw.title).toBe("Locked chat");
    const locked = (await db.allFolders()).find((x) => x.id === f.id)!;
    await expect(unlockFolder(locked, "wrong passphrase!!")).rejects.toThrow("wrong-pass");
    const key = await unlockFolder(locked, PASS);
    const open = await openChat(raw, key);
    expect(open.messages[0]!.text).toBe("cholesterol 240 what now");
    expect(open.sealed).toBeTruthy();   // still treated as private everywhere
  }, 20000);
  it("never lets plain text land on a sealed chat", async () => {
    const f = await db.addFolder("Money");
    await db.saveChat({ site: "claude", siteChatId: "2", title: "Loan", url: "", messages: [makeMsg("user", "my loan")] }, "page");
    await db.updateChat("claude:2", { folderId: f.id });
    await lockFolder(f, PASS);
    await expect(db.saveChat({ site: "claude", siteChatId: "2", title: "Loan", url: "", messages: [makeMsg("user", "my loan"), makeMsg("assistant", "new")] }, "page")).rejects.toThrow("sealed");
    await expect(db.updateChat("claude:2", { title: "Loan" })).rejects.toThrow("sealed");
    await db.saveChat({ site: "claude", siteChatId: "3", title: "Other", url: "", messages: [makeMsg("user", "x")] }, "page");
    await expect(db.updateChat("claude:3", { folderId: f.id })).rejects.toThrow("locked-folder");
  }, 20000);
  it("changes the passphrase, moves a chat out, and removes the lock", async () => {
    const f = await db.addFolder("Work");
    for (const id of ["4", "5"]) { await db.saveChat({ site: "claude", siteChatId: id, title: `T${id}`, url: "", messages: [makeMsg("user", `secret ${id}`)] }, "page"); await db.updateChat(`claude:${id}`, { folderId: f.id }); }
    let key = await lockFolder(f, PASS);
    const lf = () => db.allFolders().then((l) => l.find((x) => x.id === f.id)!);
    key = await changePass(await lf(), key, "another long passphrase here");
    await expect(unlockFolder(await lf(), PASS)).rejects.toThrow("wrong-pass");
    await moveOut((await db.getChat("claude:4"))!, key, null);
    expect((await db.getChat("claude:4"))!.messages[0]!.text).toBe("secret 4");
    await removeLock(await lf(), key);
    expect((await db.getChat("claude:5"))!.sealed).toBeUndefined();
    expect((await lf()).lock).toBeUndefined();
  }, 30000);
  it("asks for a long enough passphrase", () => {
    expect(strength("short").ok).toBe(false);
    expect(strength("four unrelated words here").words).toBe("Strong.");
  });
});
