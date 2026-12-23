// Reads a zip a piece at a time, straight from the file on disk: only the zip's table of contents and the files we want
// are read, so a 2 GB Google Takeout full of photos costs a few reads, and pictures are never unpacked. Big entries are
// unpacked in 1 MB steps with a pause between steps, so the page keeps answering and can show progress.
// Format: PKWARE APPNOTE.TXT 6.3.10 (end of central directory, ZIP64 records, central and local headers).
import { Inflate } from "fflate";

/** Where the zip's bytes come from: a File/Blob in the vault, plain bytes in tests. */
export interface Source { size: number; read(start: number, end: number): Promise<Uint8Array> }
export const fromBytes = (b: Uint8Array): Source => ({ size: b.byteLength, read: async (s, e) => b.subarray(s, e) });
export const fromBlob = (b: Blob): Source => ({ size: b.size, read: async (s, e) => new Uint8Array(await b.slice(s, e).arrayBuffer()) });

export interface Entry { name: string; method: number; compSize: number; size: number; offset: number; encrypted: boolean; dir: boolean }

const u16 = (b: Uint8Array, i: number) => b[i]! | (b[i + 1]! << 8);
const u32 = (b: Uint8Array, i: number) => (b[i]! | (b[i + 1]! << 8) | (b[i + 2]! << 16) | (b[i + 3]! << 24)) >>> 0;
const u64 = (b: Uint8Array, i: number) => u32(b, i) + u32(b, i + 4) * 2 ** 32;
const MAX32 = 0xffffffff;

/** Starts with "PK\3\4" (a zip) or a gzip mark (Google Takeout's .tgz). */
export const kindOf = (head: Uint8Array): "zip" | "gzip" | "other" =>
  head[0] === 0x50 && head[1] === 0x4b && (head[2] === 3 || head[2] === 5) ? "zip" : head[0] === 0x1f && head[1] === 0x8b ? "gzip" : "other";

/** The list of files inside, from the central directory at the end of the zip. Throws "not-zip" when it is damaged. */
export async function listEntries(src: Source): Promise<Entry[]> {
  const tailLen = Math.min(src.size, 65557);   // end record (22 bytes) + the longest comment (65535)
  const tail = await src.read(src.size - tailLen, src.size);
  let e = -1;
  for (let i = tail.length - 22; i >= 0; i--) if (u32(tail, i) === 0x06054b50) { e = i; break; }
  if (e < 0) throw new Error("not-zip");
  let count = u16(tail, e + 10), cdSize = u32(tail, e + 12), cdOff = u32(tail, e + 16);
  if (count === 0xffff || cdSize === MAX32 || cdOff === MAX32) {   // ZIP64: the real numbers sit in the zip64 end record
    const loc = e - 20;
    if (loc < 0 || u32(tail, loc) !== 0x07064b50) throw new Error("not-zip");
    const recOff = u64(tail, loc + 8);
    const rec = await src.read(recOff, recOff + 56);
    if (u32(rec, 0) !== 0x06064b50) throw new Error("not-zip");
    count = u64(rec, 32); cdSize = u64(rec, 40); cdOff = u64(rec, 48);
  }
  if (cdOff + cdSize > src.size) throw new Error("not-zip");
  const cd = await src.read(cdOff, cdOff + cdSize);
  const out: Entry[] = [];
  const dec = new TextDecoder();
  for (let p = 0, n = 0; n < count && p + 46 <= cd.length; n++) {
    if (u32(cd, p) !== 0x02014b50) throw new Error("not-zip");
    const flags = u16(cd, p + 8), method = u16(cd, p + 10);
    let compSize = u32(cd, p + 20), size = u32(cd, p + 24), offset = u32(cd, p + 42);
    const nameLen = u16(cd, p + 28), extraLen = u16(cd, p + 30), commentLen = u16(cd, p + 32);
    const name = dec.decode(cd.subarray(p + 46, p + 46 + nameLen));
    for (let x = p + 46 + nameLen; x + 4 <= p + 46 + nameLen + extraLen;) {   // ZIP64 extra field: only the values that overflowed
      const id = u16(cd, x), len = u16(cd, x + 2);
      if (id === 1) {
        let q = x + 4;
        if (size === MAX32) { size = u64(cd, q); q += 8; }
        if (compSize === MAX32) { compSize = u64(cd, q); q += 8; }
        if (offset === MAX32) offset = u64(cd, q);
      }
      x += 4 + len;
    }
    out.push({ name, method, compSize, size, offset, encrypted: (flags & 1) === 1, dir: name.endsWith("/") });
    p += 46 + nameLen + extraLen + commentLen;
  }
  return out;
}

/** Gives the page a moment to draw and answer clicks (setTimeout 0, so it works in tests and in the vault). */
export const breathe = () => new Promise<void>((r) => setTimeout(r, 0));
const STEP = 1 << 20;

/** The bytes of one file inside the zip, unpacked in steps. onBytes reports how many packed bytes were read so far. */
export async function readEntry(src: Source, e: Entry, onBytes?: (n: number) => void): Promise<Uint8Array> {
  if (e.encrypted) throw new Error("encrypted");
  if (e.method !== 0 && e.method !== 8) throw new Error("method");
  const head = await src.read(e.offset, e.offset + 30);
  if (u32(head, 0) !== 0x04034b50) throw new Error("not-zip");
  const start = e.offset + 30 + u16(head, 26) + u16(head, 28);
  const parts: Uint8Array[] = [];
  let total = 0;
  const keep = (c: Uint8Array) => { parts.push(c); total += c.length; };
  const inflate = e.method === 8 ? new Inflate((c) => keep(c)) : null;
  if (!e.compSize && inflate) inflate.push(new Uint8Array(0), true);
  for (let at = 0; at < e.compSize; at += STEP) {
    const end = Math.min(at + STEP, e.compSize);
    const chunk = await src.read(start + at, start + end);
    if (inflate) inflate.push(chunk, end === e.compSize); else keep(chunk.slice());
    onBytes?.(end);
    if (e.compSize > STEP) await breathe();
  }
  if (parts.length === 1) return parts[0]!;
  const out = new Uint8Array(total);
  let o = 0;
  for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
}
