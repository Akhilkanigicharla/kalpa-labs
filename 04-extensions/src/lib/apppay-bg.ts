// v2.9: the background half of app-checkout Pro (lib/apppay.ts). Kept out of entrypoints/background.ts, which may only shrink.
// Stored under "appPro" in storage.local. The signed unlock alone is not trusted: every new one is confirmed with our
// server first (/apps/api/unlock), then once a day (a refund ends Pro; 7 days offline keep it on).
import { appOk, appState, kindOf, recheck, restore, validUnlock, type AppPro } from "./apppay";
import { PAY_ORIGINS, type ProState } from "./pay";

type Store = { get(k: string): Promise<Record<string, unknown>>; set(o: Record<string, unknown>): Promise<void>; remove(k: string): Promise<void> };
export interface AppDeps { store: Store; f?: typeof fetch; now?: () => number; thanks?: (r: AppPro) => void | Promise<void>; allowed?: () => Promise<boolean> }   // allowed: Firefox data consent
const DAY = 864e5;

export async function appRecord(d: AppDeps): Promise<AppPro | null> {
  const r = (await d.store.get("appPro")).appPro as AppPro | undefined;
  return r && validUnlock(r.unlock) ? r : null;
}
/** True while app-checkout Pro is on. */
export async function appPro(d: AppDeps): Promise<boolean> { return appOk(await appRecord(d), (d.now ?? Date.now)()); }
export async function appStatus(d: AppDeps): Promise<ProState | null> { return appState(await appRecord(d), (d.now ?? Date.now)()); }

/** Keeps a record only if it gives at least as much Pro as the one stored (never lifetime -> 30 days). */
async function keep(d: AppDeps, r: AppPro): Promise<void> {
  const cur = await appRecord(d), now = (d.now ?? Date.now)();
  const reach = (x: AppPro) => (x.unlock.exp === 0 ? Infinity : x.unlock.exp);
  if (cur && appOk(cur, now) && reach(cur) > reach(r)) return;
  await d.store.set({ appPro: r });
  await d.thanks?.(r);
}

/** "I paid": the payment ID from the receipt. */
export async function appRestore(d: AppDeps, pid: string): Promise<{ ok: true; state: ProState | null } | { ok: false; message: string }> {
  const now = (d.now ?? Date.now)();
  if (d.allowed && !(await d.allowed())) return { ok: false, message: "Firefox asked, and the answer was no, so nothing was sent. Pro needs one check of your payment with Kalpa Labs." };
  const r = await restore(pid, d.f, now);
  if (!r.ok) return r;
  await keep(d, r.record);
  return { ok: true, state: appState(r.record, now) };
}

/** The paid page on our site hands the unlock over (Chrome only: externally_connectable). Only from our checkout pages,
 *  only a well-formed unlock, and only after our server says it is good. Returns null when the message is not one. */
export async function appHandoff(d: AppDeps, origin: string | undefined, url: string | undefined, m: unknown): Promise<{ ok: boolean } | null> {
  if (!origin || !PAY_ORIGINS.includes(origin)) return null;
  try { if (!url || !new URL(url).pathname.startsWith("/apps/pay/tlb-")) return null; } catch { return null; }
  const o = m as Record<string, unknown> | null;
  if (!o || typeof o !== "object" || o.type !== "app-unlock" || !validUnlock(o.unlock)) return null;
  const now = (d.now ?? Date.now)();
  const checked = await recheck({ unlock: o.unlock, checkedAt: 0, ok: false, kind: kindOf(o.unlock, now) }, d.f, now);
  if (!checked.ok) return { ok: false };
  await keep(d, checked);
  return { ok: true };
}

/** Once a day (from the existing alarm): ask the server whether the stored unlock still stands. */
export async function appDaily(d: AppDeps): Promise<void> {
  const r = await appRecord(d), now = (d.now ?? Date.now)();
  if (!r || now - r.checkedAt < DAY || (d.allowed && !(await d.allowed()))) return;
  await d.store.set({ appPro: await recheck(r, d.f, now) });
}
export async function appClear(d: AppDeps): Promise<void> { await d.store.remove("appPro"); }
