// v2.0 (12 Dec 2026): optional passphrase lock for Google Drive backups. Even Google can't read a locked backup, and
// Kalpa Labs never could. Research: /mnt/project-files/tab-lifeboat-2/research/oss-payments-drive-2026-12-12.md
// (AES-GCM-256, random salt and IV, PBKDF2-SHA-256 at 600,000 iterations = OWASP's figure and Bitwarden's default).
// The browser's own WebCrypto does all of it: no library, nothing sent anywhere.
//
// File layout (all numbers big-endian):  "TLBE" | 1 (version) | iterations (4 bytes) | salt (16) | iv (12) | ciphertext+tag
// The derived key is kept on this computer (chrome.storage.local) so hourly backups can run without asking; the
// passphrase itself is never stored. A new computer needs the passphrase once to open a locked backup.

export const MAGIC = [0x54, 0x4c, 0x42, 0x45];   // "TLBE"
export const VAULT_VERSION = 1;
export const ITERATIONS = 600_000;
export const MIN_PASSPHRASE = 10;
export const MAX_PASSPHRASE = 500;
const HEAD = MAGIC.length + 1 + 4 + 16 + 12;

export interface VaultKey { key: CryptoKey; salt: Uint8Array; iterations: number }

export const isLocked = (b: Uint8Array) => b.length > HEAD && MAGIC.every((m, i) => b[i] === m);

/** Plain-English problem with a passphrase, or null when it is fine. */
export function passphraseIssue(p: string): string | null {
  if (typeof p !== "string" || p.trim().length < MIN_PASSPHRASE) return `Use at least ${MIN_PASSPHRASE} characters. A short sentence you will remember works well.`;
  if (p.length > MAX_PASSPHRASE) return "That passphrase is too long. Keep it under 500 characters.";
  return null;
}

export async function deriveKey(passphrase: string, salt: Uint8Array, iterations = ITERATIONS, subtle: SubtleCrypto = crypto.subtle): Promise<CryptoKey> {
  if (!Number.isSafeInteger(iterations) || iterations < 1000 || iterations > 10_000_000) throw new Error("This locked backup has unusual settings and can't be opened.");
  const base = await subtle.importKey("raw", new TextEncoder().encode(passphrase.normalize("NFC")) as BufferSource, "PBKDF2", false, ["deriveKey"]);
  return subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt: salt as BufferSource, iterations }, base, { name: "AES-GCM", length: 256 }, true, ["encrypt", "decrypt"]);
}

/** A new lock: fresh random salt, key derived from the passphrase. */
export async function newVault(passphrase: string, iterations = ITERATIONS): Promise<VaultKey> {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  return { key: await deriveKey(passphrase, salt, iterations), salt, iterations };
}

export async function lock(v: VaultKey, plain: Uint8Array): Promise<Uint8Array> {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv: iv as BufferSource }, v.key, plain as BufferSource));
  const out = new Uint8Array(HEAD + ct.length);
  out.set(MAGIC, 0); out[4] = VAULT_VERSION;
  new DataView(out.buffer).setUint32(5, v.iterations);
  out.set(v.salt, 9); out.set(iv, 25); out.set(ct, HEAD);
  return out;
}

export function header(b: Uint8Array): { iterations: number; salt: Uint8Array; iv: Uint8Array } {
  if (!isLocked(b)) throw new Error("This backup isn't locked.");
  if (b[4] !== VAULT_VERSION) throw new Error("This backup was locked by a newer version of Tab Lifeboat. Update the extension first.");
  return { iterations: new DataView(b.buffer, b.byteOffset).getUint32(5), salt: b.slice(9, 25), iv: b.slice(25, HEAD) };
}

export const WRONG = "That passphrase doesn't open this backup. Check it and try again.";

const fits = (v: VaultKey | null | undefined, h: { iterations: number; salt: Uint8Array }) =>
  !!v && v.iterations === h.iterations && v.salt.length === h.salt.length && v.salt.every((x, i) => x === h.salt[i]);
/** v2.2: the key that opens this file, made from the passphrase and the file's own salt (kept so sync can open the
 *  other computers' locked backups after the passphrase was typed once). */
export async function keyFor(b: Uint8Array, passphrase: string): Promise<VaultKey> {
  const h = header(b); return { key: await deriveKey(passphrase, h.salt, h.iterations), salt: h.salt, iterations: h.iterations };
}
/** Opens a locked backup with a stored key (same salt: this computer's own, or one remembered for another computer)
 *  or the passphrase the person typed. */
export async function unlock(b: Uint8Array, opts: { vault?: VaultKey | null; known?: VaultKey[]; passphrase?: string }): Promise<Uint8Array> {
  const h = header(b);
  const stored = [opts.vault, ...(opts.known ?? [])].find((v) => fits(v, h));
  const key = stored ? stored.key : opts.passphrase ? await deriveKey(opts.passphrase, h.salt, h.iterations) : null;
  if (!key) throw new LockedError();
  try {
    return new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv: h.iv as BufferSource }, key, b.slice(HEAD) as BufferSource));
  } catch { throw new Error(WRONG); }   // GCM's tag check fails for a wrong passphrase and for any changed byte
}

/** The backup is locked and no passphrase was given: the page asks for one. */
export class LockedError extends Error {
  constructor() { super("This backup is locked. Type your backup passphrase to open it."); this.name = "LockedError"; }
}

// The key is stored as base64 raw bytes plus its salt and iteration count.
const b64 = (u: Uint8Array) => btoa(String.fromCharCode(...u));
const unb64 = (s: string) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
export interface StoredVault { k: string; s: string; i: number }
export async function toStored(v: VaultKey): Promise<StoredVault> {
  return { k: b64(new Uint8Array(await crypto.subtle.exportKey("raw", v.key))), s: b64(v.salt), i: v.iterations };
}
export async function fromStored(x: unknown): Promise<VaultKey | null> {
  const o = x as StoredVault | null;
  if (!o || typeof o.k !== "string" || typeof o.s !== "string" || !Number.isSafeInteger(o.i)) return null;
  try {
    const raw = unb64(o.k), salt = unb64(o.s);
    if (raw.length !== 32 || salt.length !== 16) return null;
    return { key: await crypto.subtle.importKey("raw", raw as BufferSource, { name: "AES-GCM" }, true, ["encrypt", "decrypt"]), salt, iterations: o.i };
  } catch { return null; }
}
