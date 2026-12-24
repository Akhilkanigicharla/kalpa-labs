// Pro is a placeholder: payments are OFF and nothing is locked today. When Akhil says go, the licence check (a signed key
// from the payment webhook, see 00-hq/design/PAYMENTS.md) replaces isPro(). No price is shown until he sets one.
export const PRO = Object.freeze({ enabled: false });

// Features planned for Pro (shown as "coming later", never as something the student has lost).
export const PRO_FEATURES = ['pro_sync', 'pro_mocks', 'pro_fit'];

export const isPro = () => false;
export const locked = (feature) => PRO.enabled && PRO_FEATURES.includes(feature) && !isPro();
