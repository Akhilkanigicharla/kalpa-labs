// @kalpalabs/pinveil/phone: the page a Phone Veil QR code opens on the person's own phone.
import type { PinVeilError } from "./index";
export { PinVeilError } from "./index";

export interface PhoneLabels {
  pairing?: string; merchant?: string; checkCode?: string; waiting?: string; tapSame?: string;
  progress?: (count: number, length: number) => string;
  done?: string; noLink?: string; reused?: string; expired?: string; offline?: string; failed?: string;
}
export interface PhoneOptions {
  apiBase?: string;
  labels?: PhoneLabels;
  pollMs?: number;
  styleNonce?: string;
  onEnd?: (d: { reason: string }) => void;
  /** For tests. */
  location?: { hash: string; pathname: string; search: string };
  fetch?: typeof fetch;
}
export declare const PHONE_LABELS: Required<PhoneLabels>;
export declare function readFragment(hash: string): { s: string; p: string } | null;
export declare function startPhone(target: string | Element, options?: PhoneOptions): { stop(): void };
export type { PinVeilError as _PinVeilError };
