// Prices and plan state (market study option D: one app, two prices). Pure functions.
// Shown in full BEFORE any sign-up or trial (the top complaint about Cal AI and Healthify was the hidden paywall).
// No payment is taken in this build: real billing (Razorpay for India, Stripe or Play Billing abroad) is
// Akhil's account to open (CLAUDE.md rule 1); until then "Start free trial" only starts the local 7-day trial.

export const PRICES = {
  IN: { currency: 'INR', symbol: '₹', monthly: 149, yearly: 799 },
  INTL: { currency: 'USD', symbol: '$', monthly: 5.99, yearly: 34.99 },
};
export const TRIAL_DAYS = 7;
const DAY = 86400000;

// What Pro adds. Free stays useful forever: search, manual logging, targets, 7 days of history.
export const PRO_FEATURES = ['pro_voice_ai', 'pro_photo', 'pro_glp1', 'pro_history', 'pro_fasting', 'pro_export'];
export const FREE_HISTORY_DAYS = 7;

/** India pricing when the phone's time zone or region is India; everyone else pays the international price. */
export function region({ timeZone = '', locale = '' } = {}) {
  if (/^Asia\/(Kolkata|Calcutta)$/.test(timeZone)) return 'IN';
  if (/[-_]IN\b/i.test(locale)) return 'IN';
  return 'INTL';
}

export function priceTable(reg) {
  const p = PRICES[reg] || PRICES.INTL;
  const yearlyPerMonth = p.yearly / 12;
  const save = Math.round((1 - p.yearly / (p.monthly * 12)) * 100);
  return { ...p, region: reg, yearlyPerMonth: Math.round(yearlyPerMonth * 100) / 100, save };
}

export function formatMoney(amount, reg) {
  const p = PRICES[reg] || PRICES.INTL;
  const n = Number.isInteger(amount) ? String(amount) : amount.toFixed(2);
  return `${p.symbol}${n}`;
}

/** Plan state from what we stored: { plan: 'free'|'trial'|'pro', trialStart, proUntil }. */
export function planStatus(state = {}, now = Date.now()) {
  if (state.proUntil && now < Date.parse(state.proUntil)) return { tier: 'pro', daysLeft: Math.ceil((Date.parse(state.proUntil) - now) / DAY) };
  if (state.trialStart) {
    const end = Date.parse(state.trialStart) + TRIAL_DAYS * DAY;
    if (now < end) return { tier: 'trial', daysLeft: Math.ceil((end - now) / DAY) };
    return { tier: 'free', trialUsed: true, daysLeft: 0 };
  }
  return { tier: 'free', trialUsed: false, daysLeft: 0 };
}

export const isPro = (status) => status.tier === 'pro' || status.tier === 'trial';

/** Start the one free trial. Returns the new state, or the same state if a trial was already used. */
export function startTrial(state = {}, now = new Date()) {
  if (state.trialStart) return state;
  return { ...state, trialStart: now.toISOString() };
}
