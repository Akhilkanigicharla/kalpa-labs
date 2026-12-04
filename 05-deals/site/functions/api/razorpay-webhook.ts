// POST /api/razorpay-webhook  (Razorpay Dashboard → Webhooks → this URL; events: payment.captured, order.paid)
// Order: rate limit (per IP) → size cap (413) → HMAC signature (constant time) → event-id dedupe → schema → replay window
// → payment-id idempotency → price + consent check → log. Never echoes the body; 5xx carries an error id only.
import { handleWebhook, MAX_BODY } from "../../src/lib/delivery";
import { clientIp, errorId, limited, log, text } from "../../src/lib/guard";
import { envOf, type Ctx } from "./_store";
export const onRequestPost = async ({ request, env, waitUntil }: Ctx) => {
  try {
    const stop = limited([[`wh:ip:${clientIp(request)}`, 120, 60_000]]); // Razorpay sends a few per payment; 429 is retried by Razorpay
    if (stop) return stop;
    const len = Number(request.headers.get("content-length") || 0);
    if (len > MAX_BODY) return text("too large", 413);
    const raw = await request.text(); // the RAW body: signatures are over these exact bytes
    const r = await handleWebhook(raw, request.headers.get("x-razorpay-signature") || "", (request.headers.get("x-razorpay-event-id") || "").slice(0, 128), envOf(env),
      { defer: waitUntil ? (p) => waitUntil(p) : undefined });
    return text(r.errorId ? `${r.result} (error id ${r.errorId})` : r.result, r.status, r.retryAfter ? { "Retry-After": String(r.retryAfter) } : {});
  } catch (e) {
    const id = errorId(); log("error", "webhook.crash", { errorId: id, reason: e instanceof Error ? e.name : "unknown" });
    return text(`error (error id ${id})`, 500);
  }
};
