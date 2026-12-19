// Backup files locked with the person's own passphrase (Pro). Nobody else, Kalpa included, can open them.
// AES-256-GCM with a fresh random 12-byte IV per file, key from PBKDF2-HMAC-SHA256 at 600,000 rounds
// (OWASP Password Storage Cheat Sheet; Chrome's client-side encryption guide; both read 19 Dec 2026). WebCrypto only.

export const ITER = 600_000;
const b64 = (u: Uint8Array) => btoa(String.fromCharCode(...u));
const unb64 = (s: string) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
function b64big(u: Uint8Array): string {
  let s = "";
  for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode(...u.subarray(i, i + 0x8000));
  return btoa(s);
}

export interface Locked { kind: "ai-chat-vault-locked"; v: 1; kdf: "PBKDF2-SHA256"; iter: number; salt: string; iv: string; data: string }

async function keyFrom(pass: string, salt: Uint8Array, iter: number): Promise<CryptoKey> {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(pass.normalize("NFC")) as BufferSource, "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt: salt as BufferSource, iterations: iter }, base, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}

/** A passphrase is accepted at 10+ characters: a long one is what protects a file that can be attacked offline. */
export const passOk = (p: string) => p.normalize("NFC").length >= 10;

export async function lock(plain: string, pass: string, iter = ITER): Promise<Locked> {
  if (!passOk(pass)) throw new Error("weak-pass");
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await keyFrom(pass, salt, iter);
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv: iv as BufferSource }, key, new TextEncoder().encode(plain) as BufferSource));
  return { kind: "ai-chat-vault-locked", v: 1, kdf: "PBKDF2-SHA256", iter, salt: b64(salt), iv: b64(iv), data: b64big(ct) };
}

/** Throws "wrong-pass" for a wrong passphrase or a changed file (GCM checks both). */
export async function unlock(f: Locked, pass: string): Promise<string> {
  if (f?.kind !== "ai-chat-vault-locked" || f.v !== 1 || !Number.isSafeInteger(f.iter) || f.iter < 100_000 || f.iter > 10_000_000) throw new Error("not-locked-file");
  const key = await keyFrom(pass, unb64(f.salt), f.iter);
  try {
    const pt = await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(f.iv) as BufferSource }, key, unb64(f.data) as BufferSource);
    return new TextDecoder().decode(pt);
  } catch { throw new Error("wrong-pass"); }
}
