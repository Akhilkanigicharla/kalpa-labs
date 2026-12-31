// v2.8.1 (second check, 31 Dec 2026): deleting by age (snapshot history past 90 days, Recently deleted past 7 days)
// follows this clock, which moves forward at most one day per run. A computer clock that jumps a year ahead can then no
// longer wipe the whole history and Recently deleted at once; if the clock is put right, nothing was lost.
type Store = { get(k: string): Promise<Record<string, unknown>>; set(o: Record<string, unknown>): Promise<void> };
const DAY = 864e5;

export async function ageNow(store: Store, now: number): Promise<number> {
  const { ageAt } = await store.get("ageAt");
  const had = typeof ageAt === "number" && Number.isFinite(ageAt), prev = had ? (ageAt as number) : now;
  const next = now <= prev ? now : prev + Math.min(now - prev, DAY);   // back: follow it; ahead: one day per run at most
  if (!had || next !== prev) await store.set({ ageAt: next });
  return next;
}
