// Dashboard routes for webhooks, the delivery log, usage and events (split out of dash.mjs, 23 Dec 2026). The dashboard
// polls the GET routes every few seconds while it is open; each answer carries a weak ETag and a quiet project gets a
// bodiless 304 (common.mjs `tagged`). `h` brings dash.mjs's owner checks: ownProject, editProject, audit, keyMode.
import { fail, json, limited, readBody, tagged, tok } from "./common.mjs";
import { envOf, newWhsec, seal, unseal } from "./projects.mjs";
import { planOf, planId, lastMonths, monthUsage } from "./usage.mjs";
import { deliver, getEvent, listDeliveries, listEvents, logDelivery, newEvent, validWebhookUrl } from "./webhooks.mjs";

export const EVT_ID = /^evt_[0-9a-z]{9}[A-Za-z0-9_-]{16}$/, DLV_ID = /^dlv_[0-9a-z]{9}[A-Za-z0-9_-]{16}$/;
export const RESEND_PER_MIN = 20;
const resends = new Map();

function page(req, idRx) {
  const u = new URL(req.url), limit = Number(u.searchParams.get("limit") || 50), after = u.searchParams.get("starting_after");
  if (!Number.isInteger(limit) || limit < 1 || limit > 100) fail(400, "invalid_limit", "limit must be 1 to 100.");
  if (after && !idRx.test(after)) fail(400, "invalid_cursor", "starting_after must be an id from this list.");
  return { u, limit, starting_after: after };
}
// One signed POST sent from the dashboard (test or resend), logged like any other attempt.
async function sendNow(ctx, env, w, ev, how) {
  const t0 = Date.now(), r = await deliver(ctx, w.url, unseal(ctx.k.whenc, w.sec), JSON.stringify(ev), ctx.now);
  const row = await logDelivery(ctx.store, env, ev, 1, r, ctx.now, Date.now() - t0, null, how);
  return { delivered: r.ok, status: r.status, event: ev.id, delivery: row };
}

// Returns a Response, or null when the route isn't one of these.
export async function hookRoutes(ctx, req, R, parts, owner, pid, h) {
  const { store, now } = ctx;
  if (R === "PUT projects/:pid/webhook") {
    await h.ownProject(ctx, owner, pid);
    const b = await readBody(req), mode = h.keyMode(b.mode);
    if (b.url !== null && !validWebhookUrl(b.url)) fail(400, "invalid_url", "The webhook address must be a public https:// URL.");
    if (b.url !== null && mode === "live" && !planOf(owner, now).webhooks) fail(402, "plan_feature", `The ${planOf(owner, now).name} plan doesn't include webhooks.`);
    let secret = null;
    await h.editProject(ctx, owner, pid, (p) => {
      const hooks = { ...(p.webhooks || {}) };
      if (b.url === null) delete hooks[mode];
      else if (hooks[mode]) hooks[mode] = { ...hooks[mode], url: b.url };
      else { secret = newWhsec(); hooks[mode] = { url: b.url, sec: seal(ctx.k.whenc, secret) }; }
      return { ...p, webhooks: hooks };
    });
    await h.audit(ctx, owner.id, b.url === null ? "webhook.removed" : "webhook.set", { project: pid, mode });
    return json(200, { mode, url: b.url, ...(secret ? { secret, note: "Copy the signing secret now. It won't be shown again." } : {}) });
  }
  if (R === "POST projects/:pid/webhook/:mode/roll") {
    await h.ownProject(ctx, owner, pid);
    const mode = parts[4], secret = newWhsec();
    await h.editProject(ctx, owner, pid, (p) => {
      if (!p.webhooks || !p.webhooks[mode]) fail(404, "not_found", `No ${mode} webhook is set.`);
      return { ...p, webhooks: { ...p.webhooks, [mode]: { ...p.webhooks[mode], sec: seal(ctx.k.whenc, secret) } } };
    });
    await h.audit(ctx, owner.id, "webhook_secret.rolled", { project: pid, mode });
    return json(200, { mode, secret, note: "The old signing secret no longer works. Copy this one now." });
  }
  if (R === "POST projects/:pid/webhook/:mode/test") {
    const p = await h.ownProject(ctx, owner, pid), mode = parts[4], w = p.webhooks && p.webhooks[mode];
    if (!w) fail(404, "not_found", `No ${mode} webhook is set.`);
    if (limited(resends, owner.id, RESEND_PER_MIN, 60_000, now)) fail(429, "rate_limited", "Too many test or resent webhooks this minute.", { retry_after_s: 60 });
    const ev = newEvent("webhook.test", { session: "ses_test_" + tok(16), user: "test_user", mode: "shuffle", attempts_left: 10 }, now);
    return json(200, await sendNow(ctx, envOf(pid, mode), w, ev, "test"));
  }
  // POST /dash/projects/{pid}/events/{evt}/resend {"mode"}: sends a logged event again, signed with today's time.
  if (req.method === "POST" && parts[3] === "events" && parts[5] === "resend" && parts.length === 6) {
    const p = await h.ownProject(ctx, owner, pid), mode = h.keyMode((await readBody(req)).mode), w = p.webhooks && p.webhooks[mode];
    if (!EVT_ID.test(parts[4])) fail(400, "invalid_event", "That isn't an event id.");
    if (!w) fail(404, "not_found", `No ${mode} webhook is set.`);
    if (mode === "live" && !planOf(owner, now).webhooks) fail(402, "plan_feature", `The ${planOf(owner, now).name} plan doesn't include webhooks.`);
    if (limited(resends, owner.id, RESEND_PER_MIN, 60_000, now)) fail(429, "rate_limited", "Too many test or resent webhooks this minute.", { retry_after_s: 60 });
    const env = envOf(pid, mode), ev = await getEvent(store, env, parts[4]);
    if (!ev) fail(404, "not_found", "That event is gone (events are kept 30 days).");
    return json(200, await sendNow(ctx, env, w, ev, "resend"));
  }
  if (R === "GET projects/:pid/usage") {
    await h.ownProject(ctx, owner, pid);
    const months = await Promise.all(lastMonths(now, 7).map((m) => monthUsage(store, pid, m)));
    const plan = planOf(owner, now);
    const allLive = (await Promise.all((owner.projects || []).map((x) => monthUsage(store, x, months[0].month)))).reduce((s, u) => s + u.live, 0);
    return tagged(req, { months, plan: planId(owner, now), limit: plan.monthly, used_this_month_all_projects: allLive });
  }
  if (R === "GET projects/:pid/events" || R === "GET projects/:pid/deliveries") {
    await h.ownProject(ctx, owner, pid);
    const q = page(req, R.endsWith("events") ? EVT_ID : DLV_ID), mode = h.keyMode(q.u.searchParams.get("mode") || "live");
    const list = R.endsWith("events") ? listEvents : listDeliveries;
    return tagged(req, await list(store, envOf(pid, mode), { limit: q.limit, starting_after: q.starting_after }));
  }
  return null;
}

