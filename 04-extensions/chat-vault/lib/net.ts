// Every network request the extension makes goes through netFetch, so the trust screen can show exactly what left this
// computer (feature 1). Chats are never sent; this records the host, the purpose and how many bytes went out.
import { kvGet, kvSet } from "./db";

export interface NetEntry { at: number; host: string; purpose: string; bytesOut: number; ok: boolean }
export const NET_LOG = "net.log";
const MAX = 200;

const bodySize = (b: BodyInit | null | undefined): number => {
  if (b == null) return 0;
  if (typeof b === "string") return new TextEncoder().encode(b).length;
  if (b instanceof Blob) return b.size;
  if (b instanceof ArrayBuffer) return b.byteLength;
  if (ArrayBuffer.isView(b)) return b.byteLength;
  if (b instanceof URLSearchParams) return new TextEncoder().encode(b.toString()).length;
  return 0;
};

export async function record(e: NetEntry) {
  const log = (await kvGet<NetEntry[]>(NET_LOG)) ?? [];
  log.unshift(e);
  await kvSet(NET_LOG, log.slice(0, MAX));
}
export const netLog = async () => (await kvGet<NetEntry[]>(NET_LOG)) ?? [];

/** fetch, plus a line in the trust log. `purpose` is shown to the person in plain words. */
export async function netFetch(url: string, init: RequestInit & { purpose: string }): Promise<Response> {
  const { purpose, ...rest } = init;
  const host = new URL(url).host;
  const bytesOut = bodySize(rest.body) + new TextEncoder().encode(url).length;
  try {
    const r = await fetch(url, rest);
    await record({ at: Date.now(), host, purpose, bytesOut, ok: r.ok }).catch(() => {});
    return r;
  } catch (err) {
    await record({ at: Date.now(), host, purpose, bytesOut, ok: false }).catch(() => {});
    throw err;
  }
}
