// Private folder lock (feature 12, Pro). Chats in a locked folder are stored encrypted: AES-256-GCM, key from the
// folder's passphrase by PBKDF2-SHA256 at 600,000 rounds (the same settings as locked backups, lib/crypto.ts). While
// locked, a chat keeps no readable title, text or tags. Unlocking keeps the key in this page's memory only; nothing
// plain is written back. Forget the passphrase and nobody can open these chats, not even us.
import { allChats, db, putChat } from "./db";
import type { Chat, Folder } from "./model";

export const LOCK_ITER = 600_000;
const enc = new TextEncoder(), dec = new TextDecoder();
const b64 = (u: Uint8Array) => { let s = ""; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode(...u.subarray(i, i + 0x8000)); return btoa(s); };
const unb64 = (s: string) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const CHECK = "chat-vault folder lock v1";

export async function deriveKey(pass: string, salt: Uint8Array, iter = LOCK_ITER): Promise<CryptoKey> {
  const base = await crypto.subtle.importKey("raw", enc.encode(pass.normalize("NFC")) as BufferSource, "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt: salt as BufferSource, iterations: iter }, base, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}
async function seal(key: CryptoKey, text: string): Promise<string> {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv: iv as BufferSource }, key, enc.encode(text) as BufferSource));
  return `${b64(iv)}:${b64(ct)}`;
}
async function open(key: CryptoKey, blob: string): Promise<string> {
  const [iv = "", ct = ""] = blob.split(":");
  try { return dec.decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(iv) as BufferSource }, key, unb64(ct) as BufferSource)); }
  catch { throw new Error("wrong-pass"); }
}

/** Rough strength, for the hint under the passphrase box. */
export function strength(p: string): { ok: boolean; words: string } {
  const n = p.normalize("NFC").length, kinds = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].filter((r) => r.test(p)).length, spaces = (p.match(/\s+/g) ?? []).length;
  if (n < 10) return { ok: false, words: "Too short: use at least 10 characters. A few unrelated words work well." };
  if (n >= 20 || (spaces >= 3 && n >= 16) || (n >= 14 && kinds >= 3)) return { ok: true, words: "Strong." };
  return { ok: true, words: "OK. Longer is stronger: four or five unrelated words are easy to remember and hard to guess." };
}

export type Sealable = Pick<Chat, "title" | "messages" | "tags" | "summary">;
export async function sealChat(c: Chat, key: CryptoKey): Promise<Chat> {
  if (c.sealed) return c;
  const body: Sealable = { title: c.title, messages: c.messages, tags: c.tags, summary: c.summary };
  const { summary: _s, ...rest } = c;
  return { ...rest, title: "Locked chat", messages: [], tags: [], sealed: await seal(key, JSON.stringify(body)) };
}
/** The readable chat, in memory only. It keeps `sealed`, so every feature still treats it as private. */
export async function openChat(c: Chat, key: CryptoKey): Promise<Chat> {
  if (!c.sealed) return c;
  const body = JSON.parse(await open(key, c.sealed)) as Sealable;
  return { ...c, ...body };
}
async function unsealChat(c: Chat, key: CryptoKey): Promise<Chat> {
  const o = await openChat(c, key);
  const { sealed: _x, ...plain } = o;
  return plain as Chat;
}

/** Locks a folder: seals every chat in it. Returns the key so the folder stays open for this session. */
export async function lockFolder(f: Folder, pass: string): Promise<CryptoKey> {
  if (f.lock) throw new Error("already-locked");
  if (!strength(pass).ok) throw new Error("weak-pass");
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const key = await deriveKey(pass, salt);
  const lock = { salt: b64(salt), iter: LOCK_ITER, check: await seal(key, CHECK) };
  for (const c of (await allChats()).filter((x) => x.folderId === f.id)) await putChat(await sealChat(c, key));
  await (await db()).put("folders", { ...f, lock });
  return key;
}
/** Checks the passphrase; returns the key (throws "wrong-pass"). */
export async function unlockFolder(f: Folder, pass: string): Promise<CryptoKey> {
  if (!f.lock) throw new Error("not-locked");
  const key = await deriveKey(pass, unb64(f.lock.salt), f.lock.iter);
  if ((await open(key, f.lock.check)) !== CHECK) throw new Error("wrong-pass");
  return key;
}
/** Takes the lock off: every chat goes back to plain storage. */
export async function removeLock(f: Folder, key: CryptoKey) {
  for (const c of (await allChats()).filter((x) => x.folderId === f.id && x.sealed)) await putChat(await unsealChat(c, key));
  const { lock: _l, ...plain } = f;
  await (await db()).put("folders", plain);
}
/** New passphrase: re-seals every chat. */
export async function changePass(f: Folder, key: CryptoKey, pass: string): Promise<CryptoKey> {
  if (!strength(pass).ok) throw new Error("weak-pass");
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const k2 = await deriveKey(pass, salt);
  for (const c of (await allChats()).filter((x) => x.folderId === f.id && x.sealed)) await putChat(await sealChat(await unsealChat(c, key), k2));
  await (await db()).put("folders", { ...f, lock: { salt: b64(salt), iter: LOCK_ITER, check: await seal(k2, CHECK) } });
  return k2;
}
/** Moves a chat into a locked folder that is open this session (sealed on the way in). */
export async function moveIn(c: Chat, f: Folder, key: CryptoKey) { await putChat(await sealChat({ ...c, folderId: f.id }, key)); }
/** Moves a chat out of a locked folder that is open this session (plain again, in the folder it goes to). */
export async function moveOut(c: Chat, key: CryptoKey, to: string | null) { await putChat({ ...(await unsealChat(c, key)), folderId: to }); }
