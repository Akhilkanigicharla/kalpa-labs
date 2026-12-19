// Cloudflare KV as the order log (free tier). Binding name: KITS_KV (set in Cloudflare Pages → Settings → Functions).
import type { Env, Store } from "../../src/lib/delivery";
// ALERT_BOT_TOKEN + ALERT_CHAT_ID (optional, Cloudflare env): a Telegram bot token and Akhil's own chat id; set, every order
// that needs a human sends him one message. Unset, orders still wait in KV review:<payId>.
export interface CfEnv { KITS_KV?: { get(k: string): Promise<string | null>; put(k: string, v: string): Promise<void> }; RAZORPAY_WEBHOOK_SECRET?: string; KIT_COPY_URLS?: string;
  ALERT_BOT_TOKEN?: string; ALERT_CHAT_ID?: string }
export function telegramNotify(cf: CfEnv, fetcher: typeof fetch = fetch) {
  const token = cf.ALERT_BOT_TOKEN || "", chat = cf.ALERT_CHAT_ID || "";
  if (!/^\d+:[A-Za-z0-9_-]{20,}$/.test(token) || !/^-?\d{3,20}$/.test(chat)) return undefined;
  return async (text: string) => {
    await fetcher(`https://api.telegram.org/bot${token}/sendMessage`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: chat, text, disable_web_page_preview: true }), signal: AbortSignal.timeout(8000) });
  };
}
export function envOf(cf: CfEnv): Env {
  const kv = cf.KITS_KV;
  const store: Store = kv ? { get: (k) => kv.get(k), put: (k, v) => kv.put(k, v) } : { get: async () => null, put: async () => { throw new Error("KITS_KV binding missing"); } };
  return { RAZORPAY_WEBHOOK_SECRET: cf.RAZORPAY_WEBHOOK_SECRET, KIT_COPY_URLS: cf.KIT_COPY_URLS, store, notify: telegramNotify(cf) };
}
export const noStore = { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" };
/** The webhook's log line: which event, what happened. Nothing personal (no email, no payment id). */
export function webhookLog(raw: string, r: { status: number; result: string }) {
  let event = "unreadable"; try { event = String(JSON.parse(raw).event || "none").slice(0, 40); } catch { /* bad json is logged as such */ }
  return JSON.stringify({ at: new Date().toISOString(), fn: "razorpay-webhook", event, status: r.status, result: r.result });
}
