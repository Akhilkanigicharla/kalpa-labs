// GET /health for the status page and uptime monitors. Says only "ok" / "missing" / "error" / "backlog" per check, the
// store's round-trip time and when it checked; never a value, a key name or an error text. 503 when PIN entry can't run.
// "webhooks" counts retries that are more than 15 minutes overdue: a backlog slows webhooks but PIN entry still works,
// so it shows as degraded (200) rather than down.
import { json, fail } from "./common.mjs";

export const BACKLOG_AT = 25, OVERDUE_MS = 15 * 60_000;

export async function health(req, store, secretOk, now, version) {
  if (req.method !== "GET") fail(405, "method_not_allowed", "Use GET.");
  let st = "missing", hooks = "missing", ms = null;
  if (store) {
    const t0 = Date.now();
    try { await store.get("health/probe"); st = "ok"; ms = Date.now() - t0; } catch { st = "error"; }
    if (st === "ok") {
      try {
        const { blobs } = await store.list({ prefix: "whq/" });
        const overdue = blobs.filter((b) => Number(b.key.slice(4, 19)) < now - OVERDUE_MS).length;
        hooks = overdue >= BACKLOG_AT ? "backlog" : "ok";
      } catch { hooks = "error"; }
    }
  }
  const ok = st === "ok" && secretOk;
  const status = !ok ? "down" : hooks === "ok" ? "operational" : "degraded";
  return json(ok ? 200 : 503, { ok, status, version, checked_at: new Date(now).toISOString(), store_ms: ms,
    checks: { store: st, secret: secretOk ? "ok" : "missing", webhooks: hooks } });
}
