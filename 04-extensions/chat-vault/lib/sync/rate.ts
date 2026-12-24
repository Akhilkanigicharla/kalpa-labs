// Gentle requests for account sync. One request at a time, at least the policy's gap apart (2.5 s; Claude 4 s), each gap
// stretched by up to 30% at random so it never looks like a burst. On 429 or a server error it waits (about 1 minute,
// then about 5, or longer if the site's Retry-After asks, up to 30 minutes) and then stops for good: the person retries
// later. It stops at once, with no retry, on 401/403 (signed out), on a challenge or captcha page, on a redirect, and on
// any answer that isn't what the site's own app gets (not JSON). Pause and cancel are checked before every request.
// Clock and sleep are passed in so tests run instantly.

export interface Clock { now(): number; sleep(ms: number, signal?: AbortSignal): Promise<void>; random(): number }
export const realClock: Clock = {
  now: () => Date.now(),
  random: () => Math.random(),
  sleep: (ms, signal) => new Promise<void>((res, rej) => {
    if (signal?.aborted) { rej(new SyncCancelled()); return; }
    const t = setTimeout(() => { signal?.removeEventListener("abort", stop); res(); }, Math.max(0, ms));
    const stop = () => { clearTimeout(t); rej(new SyncCancelled()); };
    signal?.addEventListener("abort", stop, { once: true });
  }),
};

export class SyncCancelled extends Error { constructor() { super("cancelled"); this.name = "SyncCancelled"; } }
/** 401/403: the person isn't signed in (or the site refused): stop and ask them to sign in. */
export class SignInNeeded extends Error { constructor(public status: number) { super("sign-in"); this.name = "SignInNeeded"; } }
/** The site kept saying "too many" or kept failing after the retries. */
export class SiteBusy extends Error { constructor(public status: number) { super(`busy ${status}`); this.name = "SiteBusy"; } }
/** A challenge, captcha or "verify you're human" page, a redirect, or an answer that isn't the site's data. Never retried. */
export class SiteChallenge extends Error { constructor(public why: string) { super(`challenge ${why}`); this.name = "SiteChallenge"; } }
export class SyncHttpError extends Error { constructor(public status: number) { super(`http ${status}`); this.name = "SyncHttpError"; } }

/** Pause / resume / cancel for one run. */
export class Control {
  readonly abort = new AbortController();
  private paused = false;
  private wake: Array<() => void> = [];
  get signal() { return this.abort.signal; }
  get isPaused() { return this.paused; }
  get cancelled() { return this.abort.signal.aborted; }
  pause() { this.paused = true; }
  resume() { this.paused = false; for (const w of this.wake.splice(0)) w(); }
  cancel() { this.abort.abort(); this.resume(); }
  /** Waits while paused; throws once cancelled. */
  async gate() {
    while (this.paused && !this.cancelled) await new Promise<void>((r) => this.wake.push(r));
    if (this.cancelled) throw new SyncCancelled();
  }
}

/** Spaces requests at least gapMs apart, each gap stretched by 0 to 30% at random. */
export class Limiter {
  private next = 0;
  constructor(readonly gapMs: number, private clock: Clock, private jitter = 0.3) {}
  async wait(signal?: AbortSignal) {
    const now = this.clock.now();
    const at = Math.max(now, this.next);
    this.next = at + this.gapMs * (1 + this.clock.random() * this.jitter);
    if (at > now) await this.clock.sleep(at - now, signal);
  }
}

/** Waits after a 429 or 5xx: about 1 minute, then about 5. */
export const BACKOFF_MS = [60_000, 300_000] as const;
const MAX_WAIT = 30 * 60_000;
/** How long to wait before retry number `attempt` (0-based), or null to stop: the schedule above varied by ±10%, or what
 *  the site's Retry-After asks (seconds or a date) when that is longer. Over 30 minutes: stop. */
export function backoffMs(attempt: number, retryAfter: string | null | undefined, clock: Pick<Clock, "now" | "random">): number | null {
  const base = BACKOFF_MS[attempt];
  if (base === undefined) return null;
  let asked = 0;
  if (retryAfter) {
    const secs = Number(retryAfter);
    if (retryAfter.trim() !== "" && Number.isFinite(secs) && secs >= 0) asked = secs * 1000;
    else { const at = Date.parse(retryAfter); if (Number.isFinite(at)) asked = Math.max(0, at - clock.now()); }
  }
  const ms = Math.max(Math.round(base * (0.9 + clock.random() * 0.2)), Math.round(asked));
  return ms > MAX_WAIT ? null : ms;
}

// Signs of an anti-bot page rather than the site's answer (as agent-tincan's extension/ops.js checks them, MIT).
const ANTI_BOT = /just a moment\.\.\.|cf-challenge|challenge-platform|captcha|verify (that )?you are (a )?human/i;
export const looksLikeChallenge = (text: string) => ANTI_BOT.test(text.slice(0, 64 * 1024));
export const contentType = (r: Response) => (r.headers.get("content-type") ?? "").split(";")[0]!.trim().toLowerCase();

/** What an answer means before its body is read: ok, retry later, or stop (thrown). */
export function judge(r: Response): "ok" | "retry" {
  if (r.type === "opaqueredirect" || (r.status >= 300 && r.status < 400)) throw new SiteChallenge("redirect");
  if (r.headers.get("cf-mitigated")) throw new SiteChallenge("challenge");
  if (r.status === 401) throw new SignInNeeded(401);
  if (r.status === 403) {
    if (contentType(r) === "text/html") throw new SiteChallenge("blocked");
    throw new SignInNeeded(403);
  }
  if (r.ok) return "ok";
  if (r.status === 429 || r.status >= 500) return "retry";
  throw new SyncHttpError(r.status);
}

export interface RequestOpts { limiter: Limiter; clock: Clock; control: Control; onWait?: (ms: number, status: number) => void }

/** Runs one request with the limiter, the waits and the stop rules. `send` must make a fresh request each time. */
export async function politely(send: () => Promise<Response>, o: RequestOpts): Promise<Response> {
  for (let attempt = 0; ; attempt++) {
    await o.control.gate();
    await o.limiter.wait(o.control.signal);
    await o.control.gate();
    let r: Response | null = null;
    try { r = await send(); }
    catch (e) {
      if (o.control.cancelled) throw new SyncCancelled();
      if (e instanceof SyncCancelled) throw e;
      // offline or the connection dropped: the same calm waits as a busy site
    }
    if (r && judge(r) === "ok") return r;
    const wait = backoffMs(attempt, r?.headers.get("retry-after"), o.clock);
    if (wait === null) throw new SiteBusy(r?.status ?? 0);
    o.onWait?.(wait, r?.status ?? 0);
    await o.clock.sleep(wait, o.control.signal);
  }
}
