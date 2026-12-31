/* Kalpa QR Pro dashboard settings. One place to change at launch (short domain, payments switch). */
(function (root) {
  "use strict";
  var C = {
    // The Worker that holds the codes (08-microapps/qr/worker, wrangler.toml SHORT_ORIGIN). Placeholder until Akhil picks
    // the short domain; the page's CSP connect-src must name the same origin.
    API: "https://kalpa-qr.workers.dev",
    // "Get Pro" stays hidden while this is false: no payment is offered until Akhil says go (CLAUDE.md rule 9).
    PAYMENTS: false,
    PAY_IN: "/apps/pay/qr-pro-month-in/",      // the shared Kalpa checkout (Razorpay in India)
    PAY_INTL: "/apps/pay/qr-pro-month-intl/",  // the same checkout, PayPal outside India
    RESTORE: "/apps/api/restore",              // payment ID -> the signed unlock again (tab closed, new phone)
    UNLOCK: "kalpa-unlock:qr-pro",             // where the checkout leaves the signed unlock in this browser
    STORE: "kq-acct",                          // this browser's saved account key (only when the owner ticks "keep me signed in")
    TIMEOUT: 10000,
    PAGE: 20,
    BULK_MAX: 500
  };
  if (typeof module === "object" && module.exports) module.exports = C; else root.KQConfig = C;
})(this);
