// PinVeil paid plans through the existing Kalpa app checkout (no new payment code; Akhil's rule: Razorpay in India, PayPal
// abroad, Dodo for the EU/EEA/UK once switched on). The buyer pays on /apps/pay/<offer>/ (catalog.json offers pinveil-*);
// that page stores a server-signed unlock {item, pid, exp, sig} in the browser under "kalpa-unlock:<item>" and sends the
// buyer back to the dashboard, which posts it here:
//   POST /dash/billing/redeem {"unlock": {...}}
// The unlock is checked by the app checkout's own checkUnlock() (signature with APP_UNLOCK_SECRET, end date, refunds and
// disputes asked of Razorpay/PayPal/Dodo), then the owner's plan and plan_until are set. One payment can upgrade only one
// PinVeil account ("bill/<pid>" remembers which), so an unlock copied to another browser can't upgrade a second account.
// A later, longer payment extends; a shorter or older one never cuts an existing plan short. When plan_until passes, the
// account reads as Free again (usage.mjs planOf), its projects and keys stay.
import { cas, fail, readBody, iso } from "./common.mjs";
import { PLANS } from "./usage.mjs";

// app-checkout "unlocks" value -> PinVeil plan
export const UNLOCKS = { "pinveil-starter": "starter", "pinveil-pro": "pro" };
// catalog offers the dashboard links to, by plan, region and period (prices live in _apps/catalog.json only)
export const OFFERS = {
  starter: { in: { month: "pinveil-starter-in" }, intl: { month: "pinveil-starter-intl", year: "pinveil-starter-year-intl" } },
  pro: { in: { month: "pinveil-pro-in" }, intl: { month: "pinveil-pro-intl", year: "pinveil-pro-year-intl" } },
};
const RANK = { free: 0, starter: 1, pro: 2 };
const UNLOCK_BODY = 1024;

async function appCheck(unlock, ip) {
  const [{ checkUnlock }, { appStore }] = await Promise.all([import("../_apps/pay-core.mjs"), import("../_apps/sales.mjs")]);
  const req = new Request("https://local/apps/api/unlock", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ unlock }) });
  const res = await checkUnlock(req, { ip, store: await appStore() });
  return { status: res.status, body: await res.json().catch(() => ({})) };
}

export async function redeem(ctx, req, owner) {
  const b = await readBody(req, UNLOCK_BODY), u = b && b.unlock;
  if (!u || typeof u !== "object" || typeof u.item !== "string" || !Object.prototype.hasOwnProperty.call(UNLOCKS, u.item))
    fail(400, "invalid_unlock", "That isn't a PinVeil plan payment.");
  const check = (ctx.deps && ctx.deps.checkUnlock) || appCheck;
  const r = await check(u, ctx.ip);
  if (r.status === 503) fail(503, "billing_off", "Online payments aren't switched on yet. Nothing was charged.");
  if (r.status === 429) fail(429, "rate_limited", "Too many checks. Wait a minute and try again.", { retry_after_s: 60 });
  const v = r.body || {};
  if (r.status !== 200 || !v.ok) {
    if (v.refunded) fail(410, "unlock_refunded", "That payment was refunded, so it can't start a plan.");
    if (v.expired) fail(410, "unlock_expired", "That payment's plan period has already ended. Pay again to continue.");
    fail(400, "invalid_unlock", "That payment couldn't be checked. If you paid, write to hustlerlobo29@gmail.com with your payment ID.");
  }
  const plan = UNLOCKS[u.item], until = Number(v.exp) || 0;
  if (!until) fail(400, "invalid_unlock", "That payment has no end date.");
  // one payment, one account (first come keeps it; the same owner may redeem again, e.g. from a second browser)
  await cas(ctx.store, "bill/" + u.pid, (cur) => {
    if (cur && cur.owner !== owner.id) fail(409, "unlock_used", "This payment already upgraded another PinVeil account.");
    return cur ? { out: cur } : { value: { owner: owner.id, item: u.item, at: iso(ctx.now) } };
  });
  let changed = false;
  const o = await cas(ctx.store, "owner/" + owner.id, (cur) => {
    const nowPlan = cur.plan && cur.plan_until > ctx.now ? cur.plan : "free";
    // a bigger plan always wins; the same plan keeps the later end; never shorten or downgrade an active plan
    if (RANK[plan] > RANK[nowPlan] || (plan === nowPlan && until > (cur.plan_until || 0))) {
      changed = true;
      const next = { ...cur, plan, plan_until: until, plan_pid: u.pid };
      return { value: next, out: next };
    }
    return { out: cur };
  });
  return { changed, plan: o.plan_until > ctx.now ? o.plan : "free", plan_until: o.plan_until ? iso(o.plan_until) : null, name: PLANS[plan].name };
}
