// Cloudflare KV as the order log (free tier). Binding name: KITS_KV (set in Cloudflare Pages → Settings → Functions).
// Secrets (Cloudflare encrypted env vars, Akhil sets): RAZORPAY_WEBHOOK_SECRET, KIT_COPY_URLS, optional DOWNLOAD_LINK_SECRET,
// optional ALERT_BOT_TOKEN + ALERT_CHAT_ID (Akhil's PRIVATE chat id; group/channel ids are refused).
import type { Env, Store } from "../../src/lib/delivery";
import { API_HEADERS } from "../../src/lib/guard";
type KV = { get(k: string): Promise<string | null>; put(k: string, v: string, o?: { expirationTtl?: number }): Promise<void> };
export interface CfEnv { KITS_KV?: KV; RAZORPAY_WEBHOOK_SECRET?: string; KIT_COPY_URLS?: string; DOWNLOAD_LINK_SECRET?: string; ALERT_BOT_TOKEN?: string; ALERT_CHAT_ID?: string }
export interface Ctx { request: Request; env: CfEnv; waitUntil?: (p: Promise<unknown>) => void }
export function envOf(cf: CfEnv): Env {
  const kv = cf.KITS_KV;
  const store: Store = kv ? { get: (k) => kv.get(k), put: (k, v, o) => kv.put(k, v, o) }
    : { get: async () => { throw new Error("KITS_KV binding missing"); }, put: async () => { throw new Error("KITS_KV binding missing"); } };
  return { RAZORPAY_WEBHOOK_SECRET: cf.RAZORPAY_WEBHOOK_SECRET, KIT_COPY_URLS: cf.KIT_COPY_URLS, DOWNLOAD_LINK_SECRET: cf.DOWNLOAD_LINK_SECRET,
    ALERT_BOT_TOKEN: cf.ALERT_BOT_TOKEN, ALERT_CHAT_ID: cf.ALERT_CHAT_ID, store };
}
export const noStore = API_HEADERS;
