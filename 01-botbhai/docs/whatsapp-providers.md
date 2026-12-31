# WhatsApp without Meta's developer page: the provider layer

Written 25 Dec 2026. Code: `botbhai/core/waprovider.js`, setup check `botbhai/core/functions/wasetup.js`,
test deploy job `.github/workflows/botbhai-test-deploy.yml`. Tests: `botbhai/core/functions/waprovider.test.js`.
Nothing here is live. No account was opened, no database was made and nothing was deployed when this was written.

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
| How we know the call is real | `X-Hub-Signature-256` with `WA_APP_SECRET` | our own long key, sent back by 360dialog. It is worked out from `D360_API_KEY`, so there is nothing extra to set (`D360_WEBHOOK_KEY` overrides it) | `X-Twilio-Signature` with `TWILIO_AUTH_TOKEN` over `TWILIO_WEBHOOK_URL` |
| Tap buttons and lists | yes | yes on a real number (passed through unchanged); on the free test line choices are listed as lines to type | no: choices are listed as lines the customer types |
| Templates (reminders, owner alerts outside 24 h) | yes | passed through; needs approved templates on that account; off on the test line | sent by Content SID once `TWILIO_CONTENT_SIDS` lists them; until then they are off and the setup check says so |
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

- The 360dialog test line counts every request to its API against the 25, has no tap lists of our own (only its
  sample template), and cannot fetch media. Source: docs.360dialog.com/docs/get-started/sandbox (read again 25 Dec).
  So on the test line the bot sends one request per reply: no read receipt, choices as lines to type.
- Twilio sends an approved template by `ContentSid` with numbered `ContentVariables`; `ContentSid` replaces `Body`
  and `MediaUrl`. Source: twilio.com/docs/messaging/api/message-resource and twilio.com/docs/content.

Not checked yet (needs a real account): one live message through each of 360dialog and Twilio; whether the test
line's incoming messages arrive wrapped like Meta's or unwrapped (both are handled and tested); whether its test
line honours custom webhook headers (the key on the webhook address is used there); one Twilio template send.

## Twilio templates

`TWILIO_CONTENT_SIDS` is a JSON map from our template name to the Content SID Twilio shows for it, for example
`{"booking_reminder:en":"HX...","booking_reminder":"HX..."}` (`name:language` wins over `name`). Values are numbered
in the order the template lists them: body texts first, then a header picture link, then button payloads, so the
Twilio template must use `{{1}}`, `{{2}}`… in that order. With no SID for a template the send fails with a clear
error and the caller treats the reminder as not sent, the same as a rejected template on Meta.

## Free proof on real WhatsApp (360dialog test line): what it needs

Checked on 25 Dec 2026, before asking Akhil for anything:

- The live BotBhai site is the 13 Nov upload with no functions (Netlify deploy record: "No functions deployed").
- BotBhai has no database yet: the Supabase organisation has no project. The webhook needs one (shops, sessions,
  the once-only message list, the rate limiter), so a free Supabase project with `botbhai/supabase/schema.sql`
  comes first. Making it is Akhil's yes.
- Netlify credits are shared by every site in the team: 300 a month on the free plan, 15 per successful production
  deploy, 0 for previews, and every site pauses when they run out (docs.netlify.com "How credits work" and the
  billing FAQ). Our own cap is 240 and `deploy_budget.py` showed 225 used on 25 Dec, so one production deploy is
  left inside the cap this month. The proof therefore runs on a TEST deploy (the job above), which is not a
  production deploy. Netlify's page names previews and branch deploys as free and does not name a CLI test deploy
  in so many words; the main site's own daily job makes the same kind of deploy before each release. The team's
  Usage page in Netlify shows the real balance.
- Settings must be in Netlify before the deploy: a function sees the settings its deploy was made with.

Order:

1. Database (on Akhil's yes): a free Supabase project, `schema.sql` applied, and one test shop:
   `insert into clients (name, niche, phone_number_id, config) values ('BotBhai test salon', 'salon', 'd360-test-line', '{"capacity":1}');`
   On the test line every message is filed under the fixed id `d360-test-line`, so the number's real id is not needed.
   No `owner_whatsapp` on this row: owner alerts would use up the 25 requests.
2. Akhil sends START (capitals) from his own WhatsApp to 360dialog's test number and gets a key back by WhatsApp.
3. Settings in Netlify for the BotBhai site, same value for all deploy contexts. Two are secrets and only Akhil
   pastes them, straight into Netlify: `D360_API_KEY` (the key from step 2) and `SUPABASE_SERVICE_ROLE_KEY`.
   Three are not secret: `WA_PROVIDER=d360`, `D360_BASE=https://waba-sandbox.360dialog.io/v1`, `SUPABASE_URL`.
4. On his go: run "BotBhai test deploy" for the branch. It deploys to a test address, then opens that deploy's
   setup check, which registers the deploy's own webhook address with 360dialog using the key in Netlify and
   answers without showing any key. `"ok": true` and `"webhook": "registered for …"` mean it is ready.
5. He writes "hi" to the test number. 25 requests is the whole allowance, so this proves the pipe, not a demo.

The setup check (`/.netlify/functions/wasetup`): GET only, 4 calls a day, registers only this site's own address
(the live one, or a test deploy of this same site), does nothing until the database is set, never returns a key.

## A live number later

The choice costs money and is Akhil's. Cheapest found: Twilio (no monthly fee). Closest to our code: 360dialog
(Meta's shape, taps kept, monthly fee). Either way: one Facebook log-in pop-up, a number that can take a code by
SMS or call, Meta business verification before full use, and Meta's per-message fees.
For Twilio the client row's `phone_number_id` holds the business number in digits (for example `14155238886`).
