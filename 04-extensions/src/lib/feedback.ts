// Feedback from real users (Akhil, 27 Nov 2026: "i want feedback from real humans what they need").
// v0.5 (4 Dec 2026): feedback is the extension's own page (feedback.html), sent only when the person presses Send;
// the uninstall page is on our site. The Google Form links below stay as an optional extra (empty = off).

export const FEEDBACK_FORM_URL = "";   // "Tell us what you need" form, e.g. https://forms.gle/xxxx
export const UNINSTALL_FORM_URL = "";  // "Why did you remove Tab Lifeboat?" form
export const STORE_REVIEW_URL = "https://chromewebstore.google.com/detail/kkdmhgljkdoclnifiegbiaklgjmnbfcc/reviews";

export const RATE_AFTER_RESTORES = 1;      // v2.7 (reach plan 3): ask once it has really helped, i.e. after the first restore
export const RATE_SNOOZE_DAYS = 30;        // "Not now" hides it for a month
export const RATE_MAX_ASKS = 2;            // never more than twice in total

/** Only Google Forms links are allowed, so a typo can never send users somewhere else. */
export function isFormUrl(u: string): boolean {
  try {
    const x = new URL(u);
    return x.protocol === "https:" && (x.hostname === "forms.gle" || (x.hostname === "docs.google.com" && x.pathname.startsWith("/forms/")));
  } catch { return false; }
}

/** Form link to show, or null when Akhil has not set one yet. */
export function formLink(u: string): string | null { return u && isFormUrl(u) ? u : null; }

export type RateState = { restores: number; rated: boolean; asks: number; snoozedAt: number | null };
export const RATE_DEFAULT: RateState = { restores: 0, rated: false, asks: 0, snoozedAt: null };

/** Show "Rate Tab Lifeboat" only after a few real restores, never after rating, at most twice, a month apart. */
export function shouldAskRating(s: RateState, now = Date.now()): boolean {
  if (s.rated || s.asks >= RATE_MAX_ASKS || s.restores < RATE_AFTER_RESTORES) return false;
  return s.snoozedAt === null || now - s.snoozedAt >= RATE_SNOOZE_DAYS * 864e5;
}

/** State after the user clicks: "rate" (opens the store) or "later" (snooze a month). */
export function answerRating(s: RateState, a: "rate" | "later", now = Date.now()): RateState {
  return a === "rate" ? { ...s, rated: true, asks: s.asks + 1 } : { ...s, asks: s.asks + 1, snoozedAt: now };
}

// ---- v0.5: 14-day Pro trial (Akhil, 4 Dec 2026: "this is test trial, we will make it payable next week").
export const TRIAL_DAYS = 14;
export const trialActive = (ends: number | null, now = Date.now()) => ends !== null && now < ends;
/** Whole days left (rounded up), 0 when over or never started. */
export const daysLeft = (ends: number | null, now = Date.now()) => (ends !== null && ends > now ? Math.ceil((ends - now) / 864e5) : 0);
/** "Why did you leave?" page, shown by the browser after an uninstall. Sends only if the person presses Send there. */
export const UNINSTALL_PAGE = "https://kalpalabs.dpdns.org/tab-lifeboat/uninstall.html";
/** v2.0 prices (Akhil 12 Dec 2026: weekly "like 2 or 1", monthly and lifetime). Approved by Akhil 12 Dec 2026 19:28 IST; month and lifetime
 *  lowered on his pick 12 Dec 2026 23:24 IST ("Keep week at $1.99": $2.99 a month, $12 lifetime, after the wide rival search); research
 *  in /mnt/project-files/tab-lifeboat-2/research/. INR for India, EUR across Europe, USD elsewhere. Order = the cards. */
// Prices of 22 Dec 2026 (Akhil said yes to the USD prices in 00-hq/worldwide-readiness.md §3: $4 a month, $36 a year,
// $19 lifetime, weekly plan dropped). Euro prices use the same numbers, as before. Rupee monthly and lifetime stay as
// approved on 12 Dec (₹149, ₹599); the rupee yearly price ₹1,299 is a proposal waiting on his word.
export const PRICES = {
  month: { usd: "$4", eur: "€4", inr: "₹149", per: "/month" },
  year: { usd: "$36", eur: "€36", inr: "₹1,299", per: "/year" },
  lifetime: { usd: "$19", eur: "€19", inr: "₹599", per: " once" },
} as const;
/** "Save N%" for the yearly card: one yearly payment against twelve monthly ones, from the shown currency's numbers. */
export function yearlySaving(month: string, year: string): number {
  const n = (t: string) => Number(t.replace(/[^0-9.]/g, ""));
  const m = n(month), y = n(year);
  return m > 0 && y > 0 ? Math.max(0, Math.round((1 - y / (m * 12)) * 100)) : 0;
}

/** v2.7 review: nobody had told us why they stopped (no uninstall answers, no feedback). So once, after the first 3 quiet
 *  days, the popup asks one question: "Is Tab Lifeboat doing what you need?" "Not really" opens the feedback form.
 *  Never while another question is on screen, never twice. */
export const CHECKIN_AFTER_DAYS = 3;
export function shouldCheckIn(s: { installedAt: number | null; done: boolean; otherAsk: boolean }, now = Date.now()): boolean {
  return !s.done && !s.otherAsk && s.installedAt !== null && now - s.installedAt >= CHECKIN_AFTER_DAYS * 864e5;
}
