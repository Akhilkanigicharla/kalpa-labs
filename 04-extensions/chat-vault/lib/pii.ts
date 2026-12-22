// Hides personal details before a chat leaves the vault as a file (feature 1, "Share safely"). Runs on this computer only.
// Written fresh for Kalpa. Each kind is matched narrowly and, where a number has a check digit (cards: Luhn, IBANs: mod 97),
// the check must pass, so ordinary prose, dates, prices and version numbers are left alone.
import { type Chat, codeFrom, type Part } from "./model";

export type PiiKind = "key" | "email" | "iban" | "card" | "ip" | "phone";
export type PiiCounts = Record<PiiKind, number>;
export const PII_KINDS: PiiKind[] = ["key", "email", "iban", "card", "ip", "phone"];
export const PII_LABEL: Record<PiiKind, [string, string]> = {
  key: ["key", "keys"], email: ["email", "emails"], iban: ["bank account (IBAN)", "bank accounts (IBAN)"],
  card: ["card number", "card numbers"], ip: ["IP address", "IP addresses"], phone: ["phone number", "phone numbers"],
};
const MASK: Record<PiiKind, string> = {
  key: "[key hidden]", email: "[email hidden]", iban: "[IBAN hidden]", card: "[card hidden]", ip: "[IP hidden]", phone: "[phone hidden]",
};
export const emptyCounts = (): PiiCounts => ({ key: 0, email: 0, iban: 0, card: 0, ip: 0, phone: 0 });

/** Luhn check digit test (payment cards). */
export function luhn(digits: string): boolean {
  if (!/^\d{2,}$/.test(digits)) return false;
  let sum = 0;
  for (let i = 0; i < digits.length; i++) {
    let d = digits.charCodeAt(digits.length - 1 - i) - 48;
    if (i % 2 === 1) { d *= 2; if (d > 9) d -= 9; }
    sum += d;
  }
  return sum % 10 === 0;
}

/** IBAN mod-97 test (ISO 13616): move the first 4 characters to the end, letters to numbers, remainder must be 1. */
export function ibanValid(raw: string): boolean {
  const s = raw.replace(/\s+/g, "").toUpperCase();
  if (!/^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$/.test(s)) return false;
  const moved = s.slice(4) + s.slice(0, 4);
  let rem = 0;
  for (const ch of moved) {
    const v = ch >= "A" && ch <= "Z" ? ch.charCodeAt(0) - 55 : ch.charCodeAt(0) - 48;
    rem = Number(`${rem}${v}`) % 97;
  }
  return rem === 1;
}

// Common secret formats (prefixes published by each provider). Longest prefixes first so sk-ant- is not read as sk-.
const B = "(?<![A-Za-z0-9_-])";
const E = "(?![A-Za-z0-9_-])";
const KEY_RES = [
  `sk-ant-[A-Za-z0-9_-]{20,}`,                 // Anthropic
  `sk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{20,}`, // OpenAI
  `[sr]k_(?:live|test)_[A-Za-z0-9]{16,}`,     // Stripe
  `github_pat_[A-Za-z0-9_]{22,}`,              // GitHub fine-grained token
  `gh[pousr]_[A-Za-z0-9]{30,}`,                // GitHub classic tokens
  `(?:AKIA|ASIA)[0-9A-Z]{16}`,                 // AWS access key id
  `xox[abposr]-[A-Za-z0-9-]{10,}`,             // Slack
  `AIza[0-9A-Za-z_-]{35}`,                     // Google API key
].map((s) => `${B}${s}${E}`);
const KEY_RE = new RegExp(KEY_RES.join("|"), "g");
const EMAIL_RE = /(?<![\w.%+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*\.[A-Za-z]{2,24}(?![\w-])/g;
const IBAN_RE = /(?<![A-Za-z0-9])[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?(?![A-Za-z0-9])/g;
const CARD_RE = /(?<![\d.,-])[2-6]\d{3}(?:[ -]?\d){9,15}(?![\d,-]|\.\d)/g;
const OCT = "(?:25[0-5]|2[0-4]\\d|1\\d\\d|[1-9]?\\d)";
const IP_RE = new RegExp(`(?<![\\w.])${OCT}\\.${OCT}\\.${OCT}\\.${OCT}(?![\\w]|\\.\\d)`, "g");
const PHONE_RE = /(?<![\w+.,/-])(?:\+|00)?\(?\d[\d ().-]{5,22}\d(?![\w-]|[.,]\d)/g;
const PHONE_WORDS = /(?:phone|mobile|cell|call|tel|whatsapp|contact|ph|ring|text me|number)\W{0,4}(?:\w+\W{0,3}){0,2}$/i;

/** Should this run of digits be read as a phone number? Dates, ranges, times, prices and versions are not. */
function looksLikePhone(m: string, before: string): boolean {
  const digits = m.replace(/\D/g, "");
  if (digits.length < 8 || digits.length > 15) return false;
  const t = m.trim();
  if (/^\d{4}[-./]\d{1,2}[-./]\d{1,2}$/.test(t) || /^\d{1,2}[-./]\d{1,2}[-./]\d{2,4}$/.test(t)) return false;   // dates
  if (/^\d{4}\s?[-–]\s?\d{4}$/.test(t)) return false;                                                              // year ranges
  if (/^[\d.]+$/.test(t) && !/^(\+|00)/.test(t)) return false;                                                     // 1.2.3.4.5, versions
  if (/(?:\$|€|£|₹|¥|rs\.?|inr|usd|eur)\s*$/i.test(before)) return false;                                          // prices
  if (/\b(?:v|version|ver\.?)\s*$/i.test(before)) return false;
  const intl = /^(\+|00)/.test(t);
  const separated = /[ ().-]/.test(t);
  if (intl) return true;
  if (separated) {
    const groups = t.split(/[ ().-]+/).filter(Boolean);
    return groups.length >= 2 && groups.length <= 5 && groups.every((g) => g.length <= 5) || PHONE_WORDS.test(before);
  }
  return PHONE_WORDS.test(before) && digits.length >= 10;   // plain digits only next to a word like "phone"
}

/** Hides emails, phone numbers, card numbers (Luhn-valid), IBANs (mod 97), API keys and IPv4 addresses. */
export function maskPII(text: string): { text: string; counts: PiiCounts; total: number } {
  const counts = emptyCounts();
  if (!text) return { text: text ?? "", counts, total: 0 };
  let t = text;
  const sub = (re: RegExp, kind: PiiKind, ok: (m: string, offset: number, whole: string) => boolean = () => true) => {
    t = t.replace(re, (m: string, ...rest: unknown[]) => {
      const whole = rest[rest.length - 1] as string;
      const offset = rest[rest.length - 2] as number;
      if (!ok(m, offset, typeof whole === "string" ? whole : t)) return m;
      counts[kind]++;
      return MASK[kind];
    });
  };
  sub(KEY_RE, "key");
  sub(EMAIL_RE, "email");
  sub(IBAN_RE, "iban", (m) => ibanValid(m));
  sub(CARD_RE, "card", (m) => { const d = m.replace(/\D/g, ""); return d.length >= 13 && d.length <= 19 && luhn(d); });
  sub(IP_RE, "ip", (_m, off, whole) => !/\b(?:v|version|ver\.?|release|build|update to|upgrade to)\s*$/i.test(whole.slice(Math.max(0, off - 16), off)));
  sub(PHONE_RE, "phone", (m, off, whole) => looksLikePhone(m, whole.slice(Math.max(0, off - 30), off)));
  const total = PII_KINDS.reduce((n, k) => n + counts[k], 0);
  return { text: t, counts, total };
}

export const addCounts = (a: PiiCounts, b: PiiCounts): PiiCounts => {
  const out = emptyCounts();
  for (const k of PII_KINDS) out[k] = a[k] + b[k];
  return out;
};

/** "Hid 2 emails and 1 key" (or a plain "Nothing personal found"). */
export function maskSummary(c: PiiCounts): string {
  const bits = PII_KINDS.filter((k) => c[k] > 0).map((k) => `${c[k]} ${PII_LABEL[k][c[k] === 1 ? 0 : 1]}`);
  if (!bits.length) return "Nothing personal found";
  const list = bits.length === 1 ? bits[0] : `${bits.slice(0, -1).join(", ")} and ${bits.at(-1)}`;
  return `Hid ${list}`;
}

const maskPart = (p: Part, add: (s: string | undefined) => string | undefined): Part => {
  const out: Part = { ...p };
  if (p.title !== undefined) out.title = add(p.title);
  if (p.text !== undefined) out.text = add(p.text);
  if (p.url !== undefined) {
    const u = add(p.url);
    if (u !== p.url) { delete out.url; out.text = out.text ?? "(link hidden)"; } else out.url = p.url;
  }
  return out;
};

/** A copy of the chat with personal details hidden in its title, messages and saved parts. The vault itself is untouched. */
export function maskChat(c: Chat): { chat: Chat; counts: PiiCounts; total: number } {
  let counts = emptyCounts();
  const add = (s: string | undefined) => {
    if (s === undefined) return s;
    const r = maskPII(s);
    counts = addCounts(counts, r.counts);
    return r.text;
  };
  const chat: Chat = {
    ...c,
    title: add(c.title) ?? "",
    messages: c.messages.map((m) => {
      const text = add(m.text) ?? "";
      return { ...m, text, code: codeFrom(text), ...(m.parts ? { parts: m.parts.map((p) => maskPart(p, add)) } : {}), ...(m.versions ? { versions: m.versions.map((v) => ({ ...v, text: add(v.text) ?? "" })) } : {}) };
    }),
    ...(c.summary ? { summary: add(c.summary) } : {}),
  };
  return { chat, counts, total: PII_KINDS.reduce((n, k) => n + counts[k], 0) };
}
