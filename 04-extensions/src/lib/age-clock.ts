// v2.8.1 (second check, 31 Dec 2026): deleting by age (snapshot history past 90 days, Recently deleted past 7 days)
// follows this clock instead of the computer's clock straight away. Ordinary time passing (up to 2 days between runs,
// a weekend away included) is followed at once. A bigger jump forward is held until the new time has itself run on
// for 3 days: a clock set a year ahead by mistake is usually put right within that time, and then nothing was lost,
// while someone back after a real month away gets the normal clean-up 3 days later. How often it runs doesn't matter.
type Store = { get(k: string | string[]): Promise<Record<string, unknown>>; set(o: Record<string, unknown>): Promise<void> };
const DAY = 864e5;
export const AGE_BIG_JUMP = 2 * DAY, AGE_HOLD = 3 * DAY;
const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : null);

export async function ageNow(store: Store, now: number): Promise<number> {
  const st = await store.get(["ageAt", "ageJump"]);
  const prev = num(st.ageAt) ?? now, jump = num(st.ageJump);
  let next = prev, nextJump = jump;
  if (now - prev <= AGE_BIG_JUMP) { next = now; nextJump = null; }   // time going on (or back): follow it
  else if (jump === null || now < jump) nextJump = now;               // a big jump: hold, and note when it was first seen
  else if (now - jump >= AGE_HOLD) { next = now; nextJump = null; }   // the new time has run on for 3 days: follow it
  if (next !== num(st.ageAt) || nextJump !== jump) await store.set({ ageAt: next, ageJump: nextJump });
  return next;
}
