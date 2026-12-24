// Random ids, account keys and hashing. Always crypto.getRandomValues, never Math.random (standard row 136).
const ABC = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";

export function randomString(len) {
  const out = [];
  const buf = new Uint8Array(len * 2);
  while (out.length < len) {
    crypto.getRandomValues(buf);
    for (const b of buf) {
      if (b < 248 && out.length < len) out.push(ABC[b % 62]); // 248 = 4*62: rejects the tail so every letter is equally likely
    }
  }
  return out.join("");
}

export const newKey = () => `kq_${randomString(32)}`;
export const newId = (p) => `${p}_${randomString(16)}`;
export const newSlug = () => randomString(7);

export async function sha256(text) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
