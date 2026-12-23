// Google Takeout can also deliver .tgz (a gzip-packed tar). A gzip has no table of contents, so the whole archive is
// unpacked as a stream, 1 MB at a time with a pause between steps; only the files we want are kept, everything else
// (photos, videos) passes through without being stored. Tar layout: POSIX ustar headers of 512 bytes, plus PAX 'x'
// records and GNU 'L' records for long names.
import { Gunzip } from "fflate";
import { breathe, type Source } from "./zip-stream";

export interface TarFile { name: string; bytes: Uint8Array }

const field = (b: Uint8Array, s: number, n: number) => {
  let e = s;
  while (e < s + n && b[e] !== 0) e++;
  return new TextDecoder().decode(b.subarray(s, e));
};
const octal = (b: Uint8Array, s: number, n: number) => parseInt(field(b, s, n).trim() || "0", 8) || 0;

/** Unpacks a .tgz and returns the files `want` asks for. onBytes reports packed bytes read so far. */
export async function readTgz(src: Source, want: (name: string, size: number) => boolean, onBytes?: (n: number) => void): Promise<{ files: TarFile[]; names: string[] }> {
  const files: TarFile[] = [];
  const names: string[] = [];
  let buf = new Uint8Array(0);
  let need = 512, mode: "head" | "body" | "pad" = "head", size = 0, name = "", keep = false, longName = "";
  let body: Uint8Array[] = [];
  let ended = false;
  const take = (c: Uint8Array) => {
    let joined = new Uint8Array(buf.length + c.length);
    joined.set(buf); joined.set(c, buf.length);
    let p = 0;
    while (!ended && joined.length - p >= need) {
      if (mode === "head") {
        const h = joined.subarray(p, p + 512); p += 512;
        if (h.every((x) => x === 0)) { ended = true; break; }
        size = octal(h, 124, 12);
        const type = String.fromCharCode(h[156] || 48);
        const prefix = field(h, 345, 155);
        name = longName || (prefix ? `${prefix}/${field(h, 0, 100)}` : field(h, 0, 100));
        longName = "";
        const meta = type === "x" || type === "L";
        keep = meta || (type === "0" || type === "7") && want(name, size);
        if (!meta && (type === "0" || type === "7")) names.push(name);
        body = [];
        if (meta) name = `\u0000${type}`;
        mode = "body"; need = size;
        if (!size) { mode = "pad"; need = 0; }
      } else if (mode === "body") {
        if (keep) body.push(joined.slice(p, p + need));
        p += need;
        const all = new Uint8Array(body.reduce((n, x) => n + x.length, 0));
        let o = 0;
        for (const x of body) { all.set(x, o); o += x.length; }
        if (name === "\u0000L") longName = field(all, 0, all.length);
        else if (name === "\u0000x") longName = new TextDecoder().decode(all).match(/\d+ path=([^\n]*)\n/)?.[1] ?? "";
        else if (keep) files.push({ name, bytes: all });
        body = [];
        mode = "pad"; need = (512 - (size % 512)) % 512;
      } else {
        p += need; mode = "head"; need = 512;
      }
      if (mode === "body" && need > 0 && !keep && joined.length - p < need) {   // skip a big unwanted file without storing it
        need -= joined.length - p; p = joined.length;
        joined = new Uint8Array(0); p = 0;
        if (need === 0) { mode = "pad"; need = (512 - (size % 512)) % 512; }
      }
    }
    buf = joined.slice(p);
  };
  const gz = new Gunzip((c) => take(c));
  const STEP = 1 << 20;
  for (let at = 0; at < src.size; at += STEP) {
    const end = Math.min(at + STEP, src.size);
    gz.push(await src.read(at, end), end === src.size);
    onBytes?.(end);
    await breathe();
  }
  return { files, names };
}
