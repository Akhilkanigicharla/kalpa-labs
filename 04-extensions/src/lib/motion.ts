// Kalpa motion kit (public/motion.js, the shared 00-hq/design copy) seen from TypeScript. Every helper does nothing
// when the kit is missing or the person asked for reduced motion, so pages never depend on it. (155 rules, 25 Dec 2026)
type Kit = {
  count(el: Element, to: number, opts?: { ms?: number }): void;
  shake(el: Element): void;
  reveal(el: Element): void;
  confetti(at?: Element): void;
};
const kit = (): Kit | null => (globalThis as unknown as { KlMotion?: Kit }).KlMotion ?? null;

/** A number that counts up to its new value (saved sessions, tabs). Empty text for 0 when blankZero is set. */
export function countTo(el: HTMLElement, to: number, blankZero = false): void {
  if (blankZero && !to) { el.textContent = ""; return; }
  const k = kit();
  if (k) k.count(el, to); else el.textContent = to.toLocaleString();
}
/** A short shake on a field that needs fixing; the written message stays the main sign. */
export function shake(el: Element | null): void { if (el) kit()?.shake(el); }
/** The loading shapes in a list give way with a short fade. */
export function reveal(el: Element | null): void { if (el) kit()?.reveal(el); }
/** Once, for a real win only (Pro switched on after paying). */
export function confetti(at?: Element | null): void { kit()?.confetti(at ?? undefined); }
