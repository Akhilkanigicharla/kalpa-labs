// @kalpalabs/pinveil-node: hand-written types (spec/API.md).

export type Mode = "shuffle" | "shift" | "veil";
export type Result = "match" | "no_match" | "locked";
export type EventType = "pin.verified" | "pin.failed" | "pin.locked" | "pairing.rejected" | "account.unlocked";

export interface ClientOptions {
  /** Default https://kalpalabs.dpdns.org/pinveil/api/v1. https only (http for localhost). */
  apiBase?: string;
  /** Per request, default 10000. */
  timeoutMs?: number;
  /** Retries for calls that are safe to repeat, and for 429/503 on any call. Default 2. */
  maxRetries?: number;
  fetch?: typeof fetch;
}
export interface Account { user: string; length: number }
export interface Session {
  session: string;
  /** Give this to the browser together with `session` (and `pair_url` in veil mode). */
  token: string;
  length: number;
  mode: Mode;
  expires_at: string;
  pair_url?: string;
}
export interface Verification {
  session: string;
  user: string;
  result: Result;
  attempts_left: number;
  retry_after_s: number;
  mode: Mode;
  completed_at: string;
}
export interface PinVeilEvent {
  id: string;
  type: EventType;
  created: string;
  data: { session: string | null; user: string; mode: Mode | null; attempts_left: number };
}
export interface EventPage { data: PinVeilEvent[]; has_more: boolean }

export declare class PinVeil {
  constructor(secretKey: string, options?: ClientOptions);
  readonly apiBase: string;
  readonly livemode: boolean;
  accounts: {
    set(user: string, pin: string): Promise<Account>;
    delete(user: string): Promise<null>;
    unlock(user: string): Promise<{ user: string; fails: number }>;
  };
  sessions: {
    create(params: { user: string; mode?: Mode; metadata?: Record<string, string> }): Promise<Session>;
  };
  /** Read once. Trust this, never the browser's done event. */
  verify(session: string): Promise<Verification>;
  events: {
    list(params?: { limit?: number; startingAfter?: string }): Promise<EventPage>;
    all(params?: { limit?: number }): AsyncGenerator<PinVeilEvent>;
  };
  webhooks: { verify: typeof verifyWebhook };
}
export default PinVeil;

/** Throws SignatureVerificationError unless the header matches; returns the parsed event. */
export declare function verifyWebhook(rawBody: string | Uint8Array, header: string | undefined | null, secret: string, tolerance?: number, now?: number): PinVeilEvent;

export declare class PinVeilError extends Error {
  code: string;
  status: number;
  retryAfterS?: number;
  requestId?: string;
}
export declare class InvalidRequestError extends PinVeilError {}
export declare class AuthenticationError extends PinVeilError {}
export declare class NotFoundError extends PinVeilError {}
export declare class LockedError extends PinVeilError {}
export declare class RateLimitError extends PinVeilError {}
export declare class PlanLimitError extends PinVeilError {}
export declare class ApiError extends PinVeilError {}
export declare class ConnectionError extends PinVeilError {}
export declare class SignatureVerificationError extends PinVeilError {}
export declare const VERSION: string;
export declare const DEFAULT_API_BASE: string;
