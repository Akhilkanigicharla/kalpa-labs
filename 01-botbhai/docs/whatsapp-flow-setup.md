# WhatsApp booking form (Flows) · setup (A285)

What it is: when a customer starts a booking on WhatsApp, BotBhai asks the first question in chat **and** sends one "Book now" button. The button opens a native form: service → day → time → name. Every list in the form comes from the same BotBhai engine as the chat, so closed days and full times never show. The chat question stays, so the customer can still type.

Works for: salon, gym (one choice → day → time → name). Real estate and exam kits stay in chat.

Code: `botbhai/core/flow.json` (Flow JSON 7.3), `core/flowform.js`, `core/functions/flow.js` (endpoint), `core/functions/whatsapp.js` (offer + booking). Test: `NO_DELAY=1 node core/functions/flow.test.js` (22 checks, in `test-all.sh`).

## Akhil's steps (about 25 min, only after you say "go" for the form; rule 9)
1. In a GitHub Codespace terminal (not your PC): `openssl genrsa -des3 -out flow_private.pem 2048` then `openssl rsa -in flow_private.pem -outform PEM -pubout -out flow_public.pem` (Meta's own commands, Flows "Implement endpoints" page).
2. Netlify → BotBhai site → Environment variables: `FLOW_PRIVATE_KEY` = the private key text, `FLOW_KEY_PASSPHRASE` = the passphrase you chose. Never paste either into a chat.
3. Upload `flow_public.pem` to Meta for the business number (WhatsApp Manager → Flows, or the Cloud API `whatsapp_business_encryption` call).
4. WhatsApp Manager → Flows → Create → paste `core/flow.json`, set the endpoint URL to `https://<botbhai site>/.netlify/functions/flow`, connect the Meta app (same app as the webhook), run Meta's health check, Publish.
5. Put the Flow ID in the client's config in Supabase: `"flow_id": "<id>"` (optional `"flow_cta"`, max 20 letters, no emoji; `"flow_text"`). Remove `flow_id` to switch the form off.

Facts checked 4 Dec 2026 on developers.facebook.com (Flows endpoint guide, error codes, changelog, sending a flow) + AWS End User Messaging "Dynamic Flows" + 360dialog docs.
