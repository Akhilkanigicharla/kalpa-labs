# Tab Lifeboat 2.6: release checklist

Akhil, 17 Dec 2026: "Prepare it for production". Two separate releases, because the free version can ship before
anything is sold:

- **Release A: Tab Lifeboat 2.6 on the Chrome Web Store, free + 14-day Pro trial, nothing on sale.**
- **Release B: Pro on sale (Dodo Payments), after A.**

Status words: **done** (built and tested here), **laptop** (only Akhil can do it: sign-in, key, money or a "go").

## Built and tested (no laptop needed)

| Area | Status | Where |
|---|---|---|
| Audit fails fixed (12 of 14) | done | PR 86; 262 unit tests, e2e in CI |
| Weekly grace 3 days (Dodo debits Indian renewals 48–51 h late) | done | src/lib/licence.ts |
| Opt-in error counts (`error` event: part + fixed reason word) | done | src/lib/telemetry.ts |
| Licence server: checkout per currency, signed webhooks (atomic dedupe), keys, refresh, refunds in any order, upgrades stop old renewals, Dodo-key swap, log line per event | done (test mode, Dodo faked) | 00-hq/site/netlify/functions/tlb-*.mjs, 17 tests in 00-hq/site/tests/tlb.test.mjs |
| Thank-you page that hands the key to the extension | done | 00-hq/site/tab-lifeboat/thanks/ |
| Renewals and refunds reach the extension | done | src/entrypoints/background.ts refreshLicence() |
| Listing text, permission justifications (identity added), privacy pages | done for Release A; Release B text drafted (data kept, 3 years, delete on request), legal read before B | store/listing.md, site/privacy*.html |
| Two design directions to pick | done, waiting on Akhil's pick | design/directions/ |

## Cannot be checked until the laptop steps are done
- Anything against Dodo itself: the real checkout page, real webhooks, the email that carries Dodo's licence key, UPI AutoPay, the customer portal, refunds. Dodo's test mode needs an account. The server reads the fields Dodo documents; these are confirmed with the **first test webhook**: where the buyer's email sits, that checkout metadata reaches the subscription, the payment payload's product field, and which event carries Dodo's licence key (`license_key.created` or `entitlement_grant.*`).
- Dodo's payout fee for India (its pages say $0, $5 and $25 SWIFT in different places): ask Dodo support.
- Refund window: our pages say 14 days; Dodo lets customers ask within 7 days and merchants refund up to 30. The legal read decides the wording before Release B.
- The error-spike alert in PostHog: ready to create (below), but it is an outside change that waits on Akhil's yes.

## Akhil's laptop steps, in order

### Release A (free version)
1. Google Cloud: a project, turn on the Chrome Web Store API, make a service account and download its JSON key.
2. Chrome Web Store Developer Dashboard: add the service account's email; copy the Publisher ID.
3. GitHub repo settings: secret `CWS_SERVICE_ACCOUNT_JSON` (the JSON file), variable `CWS_PUBLISHER_ID`.
4. GitHub Actions: run "Tab Lifeboat site" (puts the privacy page up), then "Tab Lifeboat store release" in check mode.
5. Say "go": the workflow uploads 2.6; then in the Dashboard paste the listing text and screenshots from store/ and tick the privacy form as store/listing.md says.

### Release B (Pro on sale), after A
6. Dodo Payments: sign up as an Individual with PAN, finish KYC. Make 9 products, prices tax-inclusive: monthly $4 / €4 / ₹149 (interval Month, subscription period 20 years), yearly $36 / €36 / ₹1,299 (Year, 20 years), lifetime $19 / €19 / ₹599 one-time (prices of 22 Dec 2026; the ₹1,299 yearly is a proposal until Akhil confirms). Turn on licence keys and receipt emails.
7. On the laptop: `node 04-extensions/src/tools/licence.mjs keygen ~/tab-lifeboat-licence.jwk`. The printed public line goes to GitHub variable `TLB_LICENCE_PUBLIC_KEY` and Netlify `TLB_LICENCE_PUBLIC_KEY`; the file's contents go to Netlify secret `TLB_LICENCE_PRIVATE_JWK`.
8. Netlify (kalpalabs site) environment: `DODO_ENV=test`, `DODO_API_KEY` (test key), `DODO_WEBHOOK_SECRET`, and the 9 product ids: `TLB_PRODUCT_WEEK`, `TLB_PRODUCT_MONTH`, `TLB_PRODUCT_LIFETIME` (USD) and the same with `_EUR` and `_INR` on the end.
9. Dodo dashboard: webhook to `https://kalpalabs.dpdns.org/tlb/api/webhook` with these events: payment.succeeded, payment.processing, payment.failed, payment.cancelled, subscription.active, subscription.renewed, subscription.updated, subscription.plan_changed, subscription.on_hold, subscription.past_due, subscription.failed, subscription.cancelled, subscription.expired, refund.succeeded, dispute.lost, license_key.created (and entitlement_grant.created if Dodo shows it instead).
10. Say "deploy": the site goes out with the server; then one test purchase on the phone (card 4576238912771450, or UPI `success@upi`). Claude checks the webhook fields and fixes anything before live.
11. Switch Dodo and Netlify to live keys, and say "go" for the extension build that opens the buy buttons.

## Error-spike alert (ready, waits on Akhil's yes)
PostHog, Kalpa project: a trends insight on event `error`, broken down by `area`, daily; an alert when the daily count
is above 3× the 7-day average and at least 10 events, sent to the support email. Only users who said yes to insights send it.
