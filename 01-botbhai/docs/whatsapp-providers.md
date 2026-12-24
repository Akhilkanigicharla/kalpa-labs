# WhatsApp without Meta's developer page: the provider layer

Written 25 Dec 2026. Code: `botbhai/core/waprovider.js`. Tests: `botbhai/core/functions/waprovider.test.js`.
Nothing here is live. No account was opened and nothing was deployed when this was written.

## Why

Akhil's Meta developer app could not get a WhatsApp test number (C02: the claim failed on Meta's side on
24 and 29 Oct 2026, on two apps; on 24 Dec he said Meta's developer page is not working for him). WhatsApp stays
important for BotBhai, so the bot now reaches WhatsApp through one small layer with three official routes behind it.
Unofficial libraries that log in like a phone stay out (rule 4): they break WhatsApp's terms and can get a
customer's number banned.

## The three routes

| | Meta direct (default) | 360dialog | Twilio |
|---|---|---|---|
| Switch | `WA_PROVIDER` unset or `meta` | `WA_PROVIDER=d360` | `WA_PROVIDER=twilio` |
| Incoming format | Meta's | Meta's (same shape) | Twilio's form fields, translated to Meta's shape |
| How we know the call is real | `X-Hub-Signature-256` with `WA_APP_SECRET` | our own long key, sent back by 360dialog (`D360_WEBHOOK_KEY`) | `X-Twilio-Signature` with `TWILIO_AUTH_TOKEN` over `TWILIO_WEBHOOK_URL` |
| Tap buttons and lists | yes | yes (passed through unchanged) | no: choices are listed as lines the customer types |
| Templates (reminders, owner alerts outside 24 h) | yes | passed through; needs approved templates on that account | not wired yet (Twilio uses Content SIDs) |
| Voice notes to text | yes | not yet (media download differs) | not yet |
| Free test | Meta's test number (failing for this account) | test line: 25 messages, to your own number only | none for a new sign-up (see below) |
| To go live | Meta business portfolio, a number, per-message fees | EUR 49 / USD 59 per number per month + Meta's fees | no monthly fee; USD 0.005 per message + Meta's fees; number from USD 1.15 a month |

Every route fails closed: no key, a short key or a wrong signature is a 401 and nothing is sent.
Repeats are ignored on every route (the message id is stored once in `processed`).
Free text is only sent inside WhatsApp's 24-hour window: `windowOpen()` checks it and `send()` refuses before any
provider is called when the caller passes `lastInboundAt` and the window is shut.

## What was checked, and where

- Twilio's free trial cannot test BotBhai. All new trial sign-ups use the new Console, where "You won't be able to
  write your own message" and only Twilio's ready-made templates can be sent; custom messages and TwiML come with
  an upgraded (paid) account. The older Sandbox is only in the legacy Console.
  Sources: twilio.com/docs/usage/trials/try-out-whatsapp (20 Oct 2026), twilio.com/docs/usage/trials (3 Dec 2026),
  twilio.com/docs/usage/trials/legacy-console-trial-transition, twilio.com/docs/whatsapp/sandbox.
- 360dialog's test line: send START from your own WhatsApp to its test number and a key comes back by WhatsApp;
  free text is allowed; 25 messages at most (every request counts); only to your own number; the webhook is set
  with one API call. Source: docs.360dialog.com/docs/get-started/sandbox.
- 360dialog documents no payload signature, and lets custom headers be set on the webhook.
  Source: docs.360dialog.com/docs/messaging-api/api-reference/webhooks. So we make it send our own key back.
- The Twilio signature code was checked against Twilio's own Node library (version 6.4.1) in a scratch folder:
  the library accepts our signature and rejects a changed body.
- Meta has charged for free-text replies too since 1 Oct 2026 and stops delivering them without a payment method.
  Source: developers.facebook.com/documentation/business-messaging/whatsapp/pricing/non-template-messages (28 Sep 2026).
  So no official route to a live WhatsApp number is fully free.
- Going live with any partner still makes a WhatsApp account inside a Meta business portfolio through one Facebook
  log-in pop-up in the partner's sign-up; a new portfolio can be created there.
  Source: twilio.com/docs/whatsapp/self-sign-up. Whether October's fault follows the same Facebook account is unknown.

Not checked yet (needs a real account): one live message through each of 360dialog and Twilio; whether the
360dialog test line accepts tap lists; whether its test line honours custom webhook headers (the key on the
webhook address works either way).

## Free proof on real WhatsApp (360dialog test line): what it needs

Only after BotBhai's functions are deployed (today the live site is the 13 Nov upload with no functions).

1. Akhil sends START to 360dialog's test number from his own WhatsApp and gets the key (steps in the source above).
2. Akhil adds three settings in Netlify for the BotBhai site, himself (keys never go in chat or the repo):
   `WA_PROVIDER=d360`, `D360_API_KEY=<the key>`, `D360_BASE=https://waba-sandbox.360dialog.io/v1`,
   and `D360_WEBHOOK_KEY=<a long random word, 24+ characters>`.
3. The webhook is registered once with the key (Akhil runs it, or a GitHub job reads the key from a secret):
   `POST https://waba-sandbox.360dialog.io/v1/configs/webhook` with header `D360-API-KEY` and body
   `{"url": "https://<botbhai site>/.netlify/functions/whatsapp?k=<D360_WEBHOOK_KEY>"}`.
4. A `clients` row whose `phone_number_id` equals the `metadata.phone_number_id` the test line sends.
5. He writes "hi" to the test number. 25 messages is the whole allowance, so this proves the pipe, not a demo.

## A live number later

The choice costs money and is Akhil's. Cheapest found: Twilio (no monthly fee). Closest to our code: 360dialog
(Meta's shape, taps kept, monthly fee). Either way: one Facebook log-in pop-up, a number that can take a code by
SMS or call, Meta business verification before full use, and Meta's per-message fees.
For Twilio the client row's `phone_number_id` holds the business number in digits (for example `14155238886`).
