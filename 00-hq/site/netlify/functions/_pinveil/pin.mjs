// PinVeil v2 PIN engine: secret keypad layouts, the pad picture, weak-PIN refusal, lockout steps and decoding taps.
// Rules: NIST SP 800-63B-4 (salted + peppered PIN hash, no more than 10 failures, refuse common values), OWASP
// Authentication Cheat Sheet (lock per account, same reply time), PCI PTS POI (clear on timeout, same feedback per key).
import { createHmac, randomInt } from "node:crypto";

export const LIMITS = {
  SESSION_MS: 3 * 60_000,        // a whole PIN entry must finish in 3 minutes
  PAIR_MS: 60_000,               // the phone QR code works once, for 60 seconds
  DEMO_MS: 60 * 60_000,          // demo projects vanish after an hour
  RESULT_MS: 10 * 60_000,        // the business has 10 minutes to read a finished result
  FREE_TRIES: 5, HARD_LOCK: 10,  // NIST 800-63B-4 allows up to 100; we stop at 10
  WAITS_S: [30, 300, 3600],      // pauses after the 6th, 7th and every later failure until the hard lock
  MIN_REPLY_MS: 700,             // the last tap answers no faster than this, right PIN or wrong
  BODY: 2048,
  IP_PER_MIN: 240, SESSIONS_PER_MIN: 60, ENROL_PER_HOUR: 20, SIGNUP_PER_HOUR: 10,
};
export const MODES = new Set(["shuffle", "shift", "veil"]);

export const pinHash = (pepper, salt, pin) => createHmac("sha256", pepper).update(salt + ":" + pin).digest("base64url");

// Unbiased Fisher-Yates from node:crypto; never repeats the previous layout.
export function layout(prev) {
  for (;;) {
    const a = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];
    for (let i = 9; i > 0; i--) { const j = randomInt(i + 1); [a[i], a[j]] = [a[j], a[i]]; }
    if (!prev || a.join("") !== prev.join("")) return a;
  }
}

// The pad as a picture: 3 x 4 grid, slots 0-8 in rows of 3, slot 9 in the bottom middle (left and right cells are the
// page's own Clear and OK keys). Digits are drawn inside the SVG, so the page's DOM and accessibility tree never hold them.
export function padSvg(lay) {
  const cells = lay.map((d, slot) => {
    const col = slot < 9 ? slot % 3 : 1, row = slot < 9 ? Math.floor(slot / 3) : 3;
    return `<text x="${col * 100 + 50}" y="${row * 100 + 64}">${d}</text>`;
  }).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 400" width="300" height="400"><style>text{font:600 46px ui-monospace,Menlo,Consolas,monospace;text-anchor:middle;fill:#1b2240}</style>${cells}</svg>`;
}

// Most-used PINs (DataGenetics PIN analysis, 2012, 3.4 million leaked 4-digit PINs; plus the usual 6/8-digit ones).
// Runs, repeats and repeated blocks are caught by the rules below, so the list only adds what the rules miss.
const COMMON = new Set(["1004", "2000", "6969", "1122", "1313", "2001", "1010", "4545", "1001", "2580", "0852", "1984", "1999",
  "112233", "789456", "159753", "123321", "696969", "147258", "520520", "11223344", "12344321", "147258369"]);
// Dates and years: the biggest family of human-chosen PINs after runs and repeats (Bonneau, Preibusch and Anderson, "A
// birthday present every eleven wallets?", FC 2012). Markert et al. (IEEE S&P 2020) found the 274-entry iOS blocklist gave
// little protection and that a blocklist of about 10% of the PIN space was the best trade-off; with dates and years added,
// 7.8% of 4-digit and 8.5% of 6-digit PINs are refused (see test "blocklist covers about a tenth").
const realDate = (dd, mm) => mm >= 1 && mm <= 12 && dd >= 1 && dd <= [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mm - 1];
export function datePin(pin) {
  const n = (a, b) => Number(pin.slice(a, b));
  if (pin.length === 4) return realDate(n(0, 2), n(2, 4)) || realDate(n(2, 4), n(0, 2)) || (n(0, 4) >= 1940 && n(0, 4) <= 2039);
  if (pin.length === 6) return realDate(n(0, 2), n(2, 4)) || realDate(n(2, 4), n(0, 2)) || realDate(n(4, 6), n(2, 4));   // DDMMYY, MMDDYY, YYMMDD
  if (pin.length === 8) return realDate(n(0, 2), n(2, 4)) || realDate(n(2, 4), n(0, 2)) || realDate(n(6, 8), n(4, 6));   // DDMMYYYY, MMDDYYYY, YYYYMMDD
  return false;
}
export function weakPin(pin) {
  const d = [...pin].map(Number);
  const run = (s) => d.every((x, i) => i === 0 || x === (d[i - 1] + s + 10) % 10);
  if (run(0) || run(1) || run(-1)) return true;                        // 0000, 1234, 4321, 7890 (wraps)
  for (let n = 1; n <= pin.length / 2; n++)                            // 1212, 123123, 12341234
    if (pin.length % n === 0 && pin === pin.slice(0, n).repeat(pin.length / n)) return true;
  return COMMON.has(pin) || datePin(pin);
}

export function lockState(acct, now) {
  if (acct.fails >= LIMITS.HARD_LOCK) return { locked: true, retry_after_s: null };
  if (acct.until && now < acct.until) return { locked: true, retry_after_s: Math.ceil((acct.until - now) / 1000) };
  return { locked: false, retry_after_s: 0 };
}
export function lockText(lock) {
  return lock.retry_after_s == null ? "This PIN is locked after too many wrong tries. The business has to unlock it."
    : "Too many wrong tries. Try again in " + (lock.retry_after_s >= 120 ? Math.ceil(lock.retry_after_s / 60) + " minutes." : lock.retry_after_s + " seconds.");
}
// After a failure: the 6th, 7th and 8th+ failures start a 30 s, 5 min, 1 h pause; the 10th is a hard lock.
export function afterFail(acct, now) {
  const fails = acct.fails + 1, over = fails - LIMITS.FREE_TRIES;
  const until = over > 0 && fails < LIMITS.HARD_LOCK ? now + 1000 * LIMITS.WAITS_S[Math.min(over - 1, LIMITS.WAITS_S.length - 1)] : 0;
  return { ...acct, fails, until };
}

// Turns tapped key positions back into digits through the session's secret layouts (and Earphone Shift offsets).
export function decode(ses) {
  return ses.taps.map((slot, i) => {
    const shown = Number(ses.lays[i][slot]);
    return String(ses.shifts ? (shown - ses.shifts[i] + 10) % 10 : shown);
  }).join("");
}
