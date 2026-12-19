# Kalpa payment standard (every product that takes money)

Akhil, 17 Dec 2026: "Did you check every use case thrice … after payment time it should throw notification payment
completed … how everyone is playing with your psychology and comfort, consider that also."
This page is the checklist every Kalpa checkout must pass before it takes real money: Tab Lifeboat Pro, the exam kits,
BotBhai, the agent template, Photo Studio and anything later. First used for Tab Lifeboat 2.4 (`04-extensions/src/lib/pay.ts`,
`tests/e2e/pay.e2e.mjs`). Legal pages and the refund rule come from the legal team's read; this page never overrides them.

## How "checked thrice" works
1. **Written case** below, with what the buyer sees and what the product does.
2. **Automatic test** that plays the case in test mode (no real money, a throwaway key or the provider's test mode).
3. **Phone check by a person** of the success page and the receipt email in test mode, before the first real sale.
A case is done only when all three exist. Each provider fact is read on the provider's own docs page, and the date is
written next to it, because providers change.

## Every case, at and after payment

| # | Case | What the buyer sees | What the product does |
|---|---|---|---|
| 1 | Paid, first time | Within seconds: a "Payment complete" screen in the product, plus the provider's receipt email | Unlock, show the plan and the renew or end date, name what is unlocked, say where the receipt is |
| 2 | Paid, but the tab or browser closed before the redirect | Receipt email holds the key or login link; pasting it gives the same success screen | Webhook (server) issues the access; never rely on the redirect alone |
| 3 | Payment pending (UPI collect, bank delay) | "Payment received, confirming with your bank" | Unlock only on the provider's success event; never on the button press |
| 4 | Payment failed or cancelled | Plain reason from the provider and "Nothing was charged" when true | Nothing unlocks; the cart is kept so they can try again |
| 5 | Renewal succeeded | Nothing (no nagging); receipt email from the provider | New end date |
| 6 | Renewal late (India: Dodo debits card and UPI renewals 48–51 h after the renewal date, docs read 17 Dec 2026) | "Your renewal is being processed. Pro stays on until {date}" | 3 grace days on every plan (weekly was 2 before 2.6, too short for India) |
| 7 | Renewal failed after grace | "Your Pro ended on {date}. Everything you saved is still here" | Paid features stop; no data is deleted or held back |
| 8 | Last days of a timed plan | One calm line with the date, no countdown or red | Shown in the product; the provider's own reminder email covers the rest |
| 9 | Cancel | Cancel from the receipt email or the provider's customer portal, as easy as buying | Access runs to the end of the period already paid |
| 10 | Refund (inside the refund window in the Terms) | Money back to the same method; a short confirmation | Access ends; data stays |
| 11 | Dispute or chargeback | Nothing in the product | Access ends when the provider reports it lost; data stays |
| 12 | Upgrade (week → month → lifetime) | Price shown first; the old plan stops renewing | The new key or plan replaces the old one |
| 13 | New computer, browser or reinstall | Paste the same key, or sign in | Same access; data comes from the backup, never held back |
| 14 | Two browsers on one key | Works (personal use) | Activation limit only if abuse is seen, stated in the Terms first |
| 15 | Offline | Everything already unlocked keeps working | Keys are checked on the device (signed), no server call needed |
| 16 | Tampered or made-up key | "This key isn't valid" in plain words | Signature check; a hand-set flag never unlocks |
| 17 | Lost receipt or key | Provider's customer portal re-sends it; support email answers | Never ask for card numbers or passwords in support |
| 18 | Price change | Existing buyers keep their price until they cancel | Shown before any new charge |
| 19 | Tax and invoice (India: GST) | Invoice in the receipt email | Merchant of Record provider handles tax, or Kalpa files it |

## The comfort side, done honestly
People pay calmly when nothing is hidden. Every Kalpa checkout does these, and never the 13 dark patterns India's
Central Consumer Protection Authority banned (Guidelines for Prevention and Regulation of Dark Patterns, 2023, issued
30 Nov 2023 under section 18 of the Consumer Protection Act 2019; they cover online platforms, advertisers and sellers in
India). Checked in 3 sources on 17 Dec 2026: pib.gov.in (press release 1983994), vikaspedia (names), Bar & Bench (names and meanings).

| Do | Because it avoids |
|---|---|
| Show the full price with taxes on the first screen; the same number at checkout | Drip pricing |
| Say "renews every week/month until you cancel" next to the button, and how to cancel | Subscription trap, SaaS billing |
| Cancel as easily as buying (receipt email or portal link, no call, no maze) | Subscription trap |
| A trial never asks for a card; it ends by itself with no charge | Subscription trap, forced action |
| No countdowns, "only 2 left" or fake demand | False urgency |
| A plain "No thanks" or "Not now", never "No, I like losing my tabs" | Confirm shaming |
| Nothing added to the cart or plan that the buyer didn't pick | Basket sneaking |
| One reminder of a renewal or end date, in calm words; no repeated pop-ups | Nagging |
| Buttons say exactly what they do ("Pay ₹149", "Turn on Pro") | Trick question, interface interference |
| The plan delivered is the plan advertised; no paid feature shown as free | Bait and switch, drip pricing |
| Security cues are real: name the payment company, "we never see your card" only when true | Interface interference |
| After paying: thank them, say what is unlocked now, and give one first step that makes it worth the money | (comfort, not a pattern) |
| Data is never held hostage: when a plan ends, everything saved stays and can be exported or restored | Forced action |

**Success moment (all products):** the success screen appears in the product the moment access is granted, shows a
tick, "Payment complete", the plan and date, what is unlocked, where the receipt is, the refund rule and one first step.
A system pop-up notification is used only where the product already has that permission; Tab Lifeboat does not ask
for a new permission just for this, so its success page opens by itself instead, with a tick on the toolbar icon.

## Tab Lifeboat Pro: what unlocks and what stops

| Feature | Free | Pro (trial or paid) | When Pro ends (expiry, refund, failed renewal) |
|---|---|---|---|
| Save, restore, imports, exports, backup file, search, notes and tags | Yes | Yes | Still yes |
| Automatic snapshots | Last 3 | 90 days of history | Snapshots made during Pro are kept for their 90 days |
| Spaces | 3 | Up to 12 | Every existing space stays and works; new ones wait |
| Google Drive backup every hour, checked restore | No | Yes | Uploads stop; **restoring from Drive keeps working** |
| Lock Drive backups with a passphrase | No | Yes | Locked backups still open with the passphrase |
| Sync between computers | No | Yes | Stops; sessions already synced stay |
| Daily backup file to Downloads | No | Yes | Stops; files already saved stay |
| Auto-archive idle tabs | No | Yes | Stops; archived tabs stay saved |
| Close duplicates / unused for a week | No | Yes | Stops |
| "Where did this tab go?" | No | Yes | Stops |

## Provider events to handle (server side, before the first real sale)
Dodo Payments webhooks (docs.dodopayments.com, read 17 Dec 2026): `payment.succeeded`, `payment.failed`,
`payment.processing`, `payment.cancelled`, `subscription.active`, `subscription.renewed`, `subscription.on_hold`,
`subscription.failed`, `subscription.cancelled`, `subscription.expired`, `refund.succeeded`, `dispute.lost`.
Dodo emails the buyer the licence key with activation steps, and its customer portal lets buyers cancel, see and download
invoices, update the payment method and get their key again (dodopayments.com/distribution/license-keys and
docs.dodopayments.com/features/customer-portal). Whether a receipt email goes out after every payment is set in the
dashboard; check it in test mode before going live.

For Tab Lifeboat (built 17 Dec 2026, `00-hq/site/netlify/functions/tlb-*.mjs`, tests `00-hq/site/tests/tlb.test.mjs`):
the server signs a `TLB1` key on `payment.succeeded` (lifetime) and `subscription.active` / `renewed` (exp = next billing
date). The thank-you page `https://kalpalabs.dpdns.org/tab-lifeboat/thanks/` fetches it (the buyer's email must match)
and hands it to the extension (manifest `externally_connectable`), which opens "Payment complete" by itself. If that page
never opened, the licence key Dodo emails can be pasted into Tab Lifeboat; the server swaps it for our key. The
extension asks the server for the renewed key near each renewal, and checks weekly so a refund or lost dispute ends Pro
(lifetime too). The server never emails anyone itself. One Dodo product per plan and currency (USD, EUR, INR), so the
price shown is the price charged. Buying lifetime asks Dodo to stop the buyer's weekly or monthly plan from renewing.

## Akhil's steps before real money (laptop)
Provider account (Dodo, PAN), products at the approved prices, test-mode purchase on a phone, licence signing key
(`node tools/licence.mjs keygen`), GitHub variable `TLB_LICENCE_PUBLIC_KEY`, the webhook signing secret in the
server's settings, and the receipt email switched on. Claude builds and tests everything else in test mode.
