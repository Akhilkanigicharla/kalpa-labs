# Sample incoming WhatsApp messages, one per provider

Used by `core/functions/waprovider.test.js`.

These are shaped after each provider's own documented webhook payload. They are not captures from live traffic:
on 25 Dec 2026 Kalpa Labs had no live WhatsApp number with any provider. Replace each with a real capture after
the first live message, with the customer's number and name changed, and keep the tests green.

| File | Provider | Source of the shape |
|---|---|---|
| `meta-text.json` | Meta Cloud API, direct | Meta's webhook reference: `entry[].changes[].value.messages[]` |
| `d360-text.json` | 360dialog | 360dialog's test-line guide: the same Meta shape |
| `twilio-text.form` | Twilio | Twilio's incoming-message request: form fields `MessageSid`, `From`, `To`, `Body`, `ProfileName`, `WaId` |
| `twilio-status.form` | Twilio | A delivery report (`MessageStatus`), which must never get a bot reply |

Numbers and names here are made up.
