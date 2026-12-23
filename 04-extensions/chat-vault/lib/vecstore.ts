// Where meaning search keeps what it learned: its own IndexedDB database in this browser, apart from the chats, so
// turning the feature off deletes exactly this and nothing else. One row per passage (chat id + message index + passage
// number), stored as int8 (lib/quant.ts); one row per chat with the message keys it was learned from, so after a
// restart or a new message only what changed is learned again.
import { type DBSchema, type IDBPDatabase, openDB } from "idb";
import type { Learned } from "./chunk";
import { type Matrix, toMatrix } from "./quant";

export interface PassageRow { id: string; chatId: string; i: number; q: Int8Array; s: number }
interface MeaningDB extends DBSchema {
  passages: { key: string; value: PassageRow; indexes: { chatId: string } };
  learned: { key: string; value: Learned };
  meta: { key: string; value: { k: string; v: unknown } };
}

export const MEANING_DB = "chat-vault-meaning";
let dbp: Promise<IDBPDatabase<MeaningDB>> | null = null;
export function vdb(): Promise<IDBPDatabase<MeaningDB>> {
  dbp ??= openDB<MeaningDB>(MEANING_DB, 1, {
    upgrade(d) {
      d.createObjectStore("passages", { keyPath: "id" }).createIndex("chatId", "chatId");
      d.createObjectStore("learned", { keyPath: "chatId" });
      d.createObjectStore("meta", { keyPath: "k" });
    },
  });
  return dbp;
}
/** Tests only. */
export const _resetVdb = () => { dbp = null; };

export async function metaGet<T>(k: string): Promise<T | undefined> { return (await (await vdb()).get("meta", k))?.v as T | undefined; }
export async function metaSet(k: string, v: unknown) { await (await vdb()).put("meta", { k, v }); }

export async function learnedMap(): Promise<Map<string, Learned>> {
  return new Map((await (await vdb()).getAll("learned")).map((l) => [l.chatId, l]));
}

/** Removes the passages of whole chats (deleted or locked) and of single messages that changed. */
export async function dropPassages(gone: string[], msgs: { chatId: string; i: number }[]) {
  const d = await vdb();
  const tx = d.transaction(["passages", "learned"], "readwrite");
  const byChat = new Map<string, Set<number>>();
  for (const m of msgs) (byChat.get(m.chatId) ?? byChat.set(m.chatId, new Set()).get(m.chatId)!).add(m.i);
  for (const id of new Set([...gone, ...byChat.keys()])) {
    const whole = gone.includes(id);
    for (const key of await tx.objectStore("passages").index("chatId").getAllKeys(id)) {
      const i = Number(key.split("|").at(-2));
      if (whole || byChat.get(id)?.has(i)) await tx.objectStore("passages").delete(key);
    }
    if (whole) await tx.objectStore("learned").delete(id);
  }
  await tx.done;
}

export async function putPassages(rows: PassageRow[]) {
  const tx = (await vdb()).transaction("passages", "readwrite");
  for (const r of rows) await tx.store.put(r);
  await tx.done;
}
export async function putLearned(rows: Learned[]) {
  const tx = (await vdb()).transaction("learned", "readwrite");
  for (const r of rows) await tx.store.put(r);
  await tx.done;
}

/** Every passage as one block for searching (read once, then kept in step in memory by the indexer). */
export async function loadMatrix(): Promise<Matrix> {
  return toMatrix(await (await vdb()).getAll("passages"));
}
export async function counts(): Promise<{ passages: number; chats: number }> {
  const d = await vdb();
  return { passages: await d.count("passages"), chats: await d.count("learned") };
}
/** Turning meaning search off: every learned passage goes. */
export async function clearAll() {
  const d = await vdb();
  const tx = d.transaction(["passages", "learned", "meta"], "readwrite");
  await Promise.all([tx.objectStore("passages").clear(), tx.objectStore("learned").clear(), tx.objectStore("meta").clear()]);
  await tx.done;
}
