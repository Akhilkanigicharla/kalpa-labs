// PinVeil v2 plans and usage. Completed sessions are counted per project per UTC calendar month, live and test apart.
// Live counts of all an owner's projects add up against the plan; test mode is never billed but has its own cap per project.
// Paid plans come from the Kalpa app checkout (billing.mjs sets plan + plan_until); the operator can still set a plan with
// no end date by hand (see 08-microapps/pinveil/spec/SERVER.md). A plan whose plan_until has passed reads as Free.
import { cas, month, fail } from "./common.mjs";

export const PLANS = {
  free: { name: "Free", price_usd: 0, monthly: 1_000, projects: 1, modes: ["shuffle", "shift"], webhooks: false, badge: true },
  starter: { name: "Starter", price_usd: 19, monthly: 50_000, projects: 1, modes: ["shuffle", "shift", "veil"], webhooks: true, badge: false },
  pro: { name: "Pro", price_usd: 49, monthly: 250_000, projects: 5, modes: ["shuffle", "shift", "veil"], webhooks: true, badge: false },
};
export const TEST_MONTHLY = 10_000;      // test keys: every mode and webhooks, never billed, capped per project
export const planId = (owner, now = Date.now()) =>
  owner && PLANS[owner.plan] && (!owner.plan_until || owner.plan_until > now) ? owner.plan : "free";
export const planOf = (owner, now = Date.now()) => PLANS[planId(owner, now)];

const useKey = (pid, m) => `use/${pid}/${m}`;

export async function countCompleted(store, pid, mode, now) {
  return cas(store, useKey(pid, month(now)), (cur) => {
    const c = { live: 0, test: 0, ...(cur || {}) };
    c[mode] += 1;
    return { value: { live: c.live, test: c.test }, out: c[mode] };
  });
}

export async function monthUsage(store, pid, m) {
  const u = await store.get(useKey(pid, m), { type: "json" });
  return { month: m, live: (u && u.live) || 0, test: (u && u.test) || 0 };
}

// Last `n` UTC months, newest first, e.g. ["2026-12", "2026-11", ...].
export function lastMonths(now, n) {
  const d = new Date(now), out = [];
  for (let i = 0; i < n; i++) out.push(new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() - i, 1)).toISOString().slice(0, 7));
  return out;
}

// Before a session starts: may this project run one more in this mode? Throws 402 when not.
export async function checkPlan(store, project, owner, keyMode, pinMode, now) {
  if (project.demo) return;
  if (owner && owner.blocked) fail(403, "account_paused", "This PinVeil account is paused. The business can write to hustlerlobo29@gmail.com.");
  const m = month(now);
  if (keyMode === "test") {
    if ((await monthUsage(store, project.id, m)).test >= TEST_MONTHLY)
      fail(402, "plan_limit", `Test keys are capped at ${TEST_MONTHLY.toLocaleString("en-US")} finished sessions a month per project.`);
    return;
  }
  const plan = planOf(owner, now);
  if (!plan.modes.includes(pinMode)) fail(402, "plan_feature", `The ${plan.name} plan doesn't include ${pinMode} mode.`);
  const pids = (owner && owner.projects) || [project.id];
  const used = (await Promise.all(pids.map((p) => monthUsage(store, p, m)))).reduce((s, u) => s + u.live, 0);
  if (used >= plan.monthly) fail(402, "plan_limit", `This month's ${plan.monthly.toLocaleString("en-US")} finished sessions on the ${plan.name} plan are used up.`);
}
