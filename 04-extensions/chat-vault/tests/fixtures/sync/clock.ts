// A fake clock for account-sync tests: sleeps return at once and move time on, so waits of minutes run instantly.
import { type Clock, SyncCancelled } from "../../../lib/sync/rate";

export function fakeClock(rand = 0.5, start = 1_000_000) {
  const sleeps: number[] = [];
  let t = start;
  const clock: Clock = {
    now: () => t,
    random: () => rand,
    sleep: async (ms, signal) => { if (signal?.aborted) throw new SyncCancelled(); sleeps.push(ms); t += ms; },
  };
  return { clock, sleeps, tick: (ms: number) => { t += ms; } };
}
