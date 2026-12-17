// POST /tlb/api/webhook : Dodo Payments events for Tab Lifeboat Pro. Only a body whose Standard Webhooks signature
// checks out is read; each webhook-id is handled once (Dodo retries up to 8 times and may send events out of order).
// Every event leaves one log line (type, ids, result; never an email or key).
import { blobStore, dodoApi, handleEvent, json, logLine, settings, verifyWebhook } from "./_tlb/core.mjs";
export const MAX_BODY = 256 * 1024;
export async function webhook(req, { env = process.env, store, now = Date.now(), fetchFn = fetch } = {}) {
  const s = settings(env);
  if (s.missing.length) { logLine("webhook", { result: "not-set-up", missing: s.missing }); return json({ error: "not set up" }, 503); }
  const body = await req.text();
  if (body.length > MAX_BODY) return json({ error: "too big" }, 413);
  if (!(await verifyWebhook(s.webhookSecret, req.headers, body, now))) { logLine("webhook", { result: "bad-signature" }); return json({ error: "bad signature" }, 401); }
  let ev; try { ev = JSON.parse(body); } catch { return json({ error: "bad json" }, 400); }
  store ??= await blobStore();
  const id = req.headers.get("webhook-id"), hook = `hook:${id}`;
  const d = ev?.data ?? {}; const ids = { hook: id, type: String(ev?.type).slice(0, 60), payment: d.payment_id, subscription: d.subscription_id };
  const mark = { at: now, type: ids.type };
  // Claim the webhook-id first (atomic where the store can do it), so two copies arriving together can't both run.
  if (store.claim ? !(await store.claim(hook, mark)) : !!(await store.get(hook))) { logLine("webhook", { ...ids, result: "duplicate" }); return json({ ok: true, duplicate: true }); }
  let r;
  try { r = await handleEvent(s, store, ev, now, dodoApi(s, fetchFn)); }
  catch (e) { r = { error: String(e?.message || e).slice(0, 120) }; }
  logLine("webhook", { ...ids, result: r.error ? "error" : r.ignored ? "ignored" : "ok", ...(r.error ? { error: r.error } : {}), ...(r.stopped?.length ? { stopped: r.stopped.length } : {}) });
  if (r.error) { if (store.del) await store.del(hook).catch(() => {}); return json({ error: "retry" }, 500); }   // Dodo retries; the claim is released
  if (!store.claim) await store.set(hook, mark);
  return json(r);
}
export default async (req) => webhook(req);
export const config = { path: "/tlb/api/webhook", method: "POST" };
