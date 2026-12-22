# @kalpalabs/pinveil-node

Server library for PinVeil (Node 18.17+). Zero dependencies. Your secret key stays on your server.
Contract: `../../spec/API.md`.

## Quickstart (5 lines)
```js
import { PinVeil } from "@kalpalabs/pinveil-node";
const pv = new PinVeil(process.env.PINVEIL_SECRET_KEY);
await pv.accounts.set("cust_42", "4821");                           // once, when the customer picks a PIN
const { session, token } = await pv.sessions.create({ user: "cust_42", mode: "shuffle" }); // send both to the browser
const { result } = await pv.verify(session);                       // after the pad says done: "match" | "no_match" | "locked"
```
Trust only `verify()`; the browser's "done" event carries no result. `verify()` answers once per session.

## Install
Not published to npm yet: copy this folder or `npm install ./packages/node`. CommonJS works too:
`const { PinVeil } = require("@kalpalabs/pinveil-node")`.

## API
- `accounts.set(user, pin)` · `accounts.delete(user)` · `accounts.unlock(user)`
- `sessions.create({ user, mode: "shuffle"|"shift"|"veil", metadata })` → `{ session, token, length, mode, expires_at, pair_url? }`
- `verify(session)` → `{ result, attempts_left, retry_after_s, … }` (never retried after a network error: it is read-once)
- `events.list({ limit, startingAfter })`, `for await (const e of pv.events.all())`
- `webhooks.verify(rawBody, signatureHeader, whsec, tolerance = 300)` (also exported as `verifyWebhook`)

## Webhooks (Express)
```js
app.post("/pinveil/webhook", express.raw({ type: "application/json" }), (req, res) => {
  try { const event = verifyWebhook(req.body, req.get("PinVeil-Signature"), process.env.PINVEIL_WEBHOOK_SECRET); /* handle event.type */ res.sendStatus(200); }
  catch { res.sendStatus(400); }
});
```
Pass the raw body, not parsed JSON. The check is constant-time and refuses signatures older than 300 s.

## Errors
Every error is a `PinVeilError` with `code`, `status` and a readable `message`: `InvalidRequestError`
(400/409, e.g. `weak_pin`), `AuthenticationError` (401), `PlanLimitError` (402), `NotFoundError` (404),
`LockedError` (423, `retryAfterS`), `RateLimitError` (429), `ApiError` (5xx), `ConnectionError`,
`SignatureVerificationError`. Calls that are safe to repeat are retried twice with backoff; 429/503 honour
`Retry-After`.

## Develop
`npm test` (node:test against `../testing/fake-api.mjs` over real HTTP). Licence: UNLICENSED (Kalpa Labs).
