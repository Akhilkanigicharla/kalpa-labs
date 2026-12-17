// POST /tlb/api/webhook : Dodo Payments events for Tab Lifeboat Pro. Only a body whose Standard Webhooks signature
// checks out is read; each webhook-id is handled once (Dodo retries up to 8 times and may send events out of order).
import { blobStore, handleEvent, json, settings, verifyWebhook } from "./_tlb/core.mjs";
export const MAX_BODY = 256 * 1024;
export async function webhook(req, { env = process.env, store, now = Date.now() } = {}) {
  const s = settings(env);
  if (s.missing.length) return json({ error: "not set up" }, 503);
  const body = await req.text();
  if (body.length > MAX_BODY) return json({ error: "too big" }, 413);
  if (!(await verifyWebhook(s.webhookSecret, req.headers, body, now))) return json({ error: "bad signature" }, 401);
  let ev; try { ev = JSON.parse(body); } catch { return json({ error: "bad json" }, 400); }
  store ??= await blobStore();
  const hook = `hook:${req.headers.get("webhook-id")}`;
  if (await store.get(hook)) return json({ ok: true, duplicate: true });
  const r = await handleEvent(s, store, ev, now);
  if (r.error) return json(r, 500);   // Dodo retries; the event is not marked done
  await store.set(hook, { at: now, type: String(ev.type).slice(0, 60) });
  return json(r);
}
export default async (req) => webhook(req);
export const config = { path: "/tlb/api/webhook", method: "POST" };
