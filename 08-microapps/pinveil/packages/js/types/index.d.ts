// @kalpalabs/pinveil: hand-written types for the browser SDK (spec/API.md "Browser routes").

export type PinVeilMode = "shuffle" | "shift" | "veil";
export type PinVeilPhase = "loading" | "earphones" | "pairing" | "ready" | "finished" | "restarting" | "expired" | "rejected" | "error";
export type RestartReason = "timeout" | "expired" | "clear" | "network" | "manual";

/** Every error the SDK reports. `code` is snake_case and stable; `message` is a plain sentence. */
export declare class PinVeilError extends Error {
  readonly name: "PinVeilError";
  readonly code: string;
  /** HTTP status, or 0 for errors raised in the browser. */
  readonly status: number;
  /** Seconds to wait, when the server sent `retry_after_s` (for example `locked`). */
  readonly retryAfterS?: number;
  constructor(code: string, message: string, status?: number, extra?: Record<string, unknown>);
}

/** A new browser session from your server (POST /sessions). Never a secret key. */
export interface PinVeilSessionTokens {
  session: string;
  token: string;
  /** Veil mode only. Either spelling is accepted. */
  pairUrl?: string;
  pair_url?: string;
}

/** CSS colours and sizes; each becomes a `--pv-*` custom property on the pad's host. */
export interface PinVeilTheme {
  accent?: string; accentFg?: string; fg?: string; muted?: string; bad?: string; focus?: string;
  padBg?: string; keyBg?: string; fnBg?: string; fnFg?: string; border?: string;
  radius?: string; font?: string; width?: string;
}

/** Words the pad shows. String labels must not contain digits (mount throws if they do). */
export interface PinVeilLabels {
  title?: string; pad?: string; padBlank?: string; clear?: string; clearName?: string; back?: string; backName?: string;
  progress?: (count: number, length: number) => string;
  checking?: string; finished?: string; loading?: string; reminder?: string; timedOut?: string; expired?: string;
  restart?: string; restarting?: string; failed?: string; offline?: string;
  earphonesPrompt?: string; earphonesConfirm?: string; sayAgain?: string; shiftHint?: string;
  /** Spoken through earphones only; `{k}` is replaced by the offset. */
  shiftSay?: string;
  noSpeech?: string; scan?: string; qrName?: string; waitingPhone?: string; matchPrompt?: string;
  sasName?: (spokenWords: string) => string;
  match?: string; noMatch?: string; rejected?: string; veilHint?: string;
  rows?: [string, string, string, string]; cols?: [string, string, string];
}

export interface PinVeilOptions {
  /** `session` from POST /sessions on your server. */
  session: string;
  /** `token` from POST /sessions on your server. */
  token: string;
  /** Defaults to https://kalpalabs.dpdns.org/pinveil/api/v1. Must be https (http only for localhost). */
  apiBase?: string;
  /** Informational: the server's session decides the mode. */
  mode?: PinVeilMode;
  /** Veil mode: the `pair_url` from POST /sessions, drawn as a QR code. */
  pairUrl?: string;
  /** Speech language for Earphone Shift, e.g. "en-GB". */
  lang?: string;
  /** Called when the last digit was sent. Carries no result: ask your server, which calls POST /verify. */
  onDone?: (d: { session: string }) => void;
  /** Count-only progress. */
  onChange?: (d: { count: number; length: number }) => void;
  onError?: (e: PinVeilError) => void;
  onRestart?: (d: { reason: RestartReason }) => void;
  /** Live state: fires on every phase change and every Phone Veil pairing change (no digits, no layout, no result). */
  onState?: (s: PinVeilState) => void;
  /** Shows a "Use another way to sign in" button (WCAG 2.2 SC 3.3.8 asks for a non-memory alternative); called on tap. */
  onAlternative?: (d: { phase: PinVeilPhase }) => void;
  /** Ask your server for a fresh session (after a timeout, expiry, Clear or Back). Without it the pad stops and reports `expired`/`timeout`. */
  refresh?: (why: { reason: RestartReason }) => Promise<PinVeilSessionTokens>;
  theme?: PinVeilTheme;
  labels?: PinVeilLabels;
  /** One identical short buzz per key. Off by default. */
  haptics?: boolean;
  /** One identical short tone per key. Off by default. */
  sound?: boolean;
  /** Puts Back on the left and Clear on the right. */
  leftHand?: boolean;
  largeKeys?: boolean;
  /** Milliseconds; defaults 10000 and 30000. */
  idleReminderMs?: number;
  idleClearMs?: number;
  /** Veil pairing poll interval, default 1500 ms. */
  pollMs?: number;
  timeoutMs?: number;
  /** CSP nonce for the fallback <style> element (browsers without constructable stylesheets). */
  styleNonce?: string;
  /** For tests: a fetch implementation. */
  fetch?: typeof fetch;
}

export type PinVeilPairing = "waiting" | "claimed" | "confirmed" | "expired" | null;
export interface PinVeilState {
  phase: PinVeilPhase;
  mode: PinVeilMode;
  pairing: PinVeilPairing;
  count: number;
  length: number;
}

export interface PinVeilController {
  readonly count: number;
  readonly length: number;
  readonly mode: PinVeilMode;
  readonly phase: PinVeilPhase;
  readonly busy: boolean;
  restart(): Promise<void>;
  destroy(): void;
}

export declare function mount(target: string | Element, options: PinVeilOptions): PinVeilController;
/** Registers <pin-veil-pad> (the IIFE build does this on load). Returns the class, or null outside a browser. */
export declare function defineElement(name?: string): CustomElementConstructor | null;
export declare const DEFAULT_API_BASE: string;
export declare const DEFAULT_LABELS: Required<PinVeilLabels>;
export declare const VERSION: string;
