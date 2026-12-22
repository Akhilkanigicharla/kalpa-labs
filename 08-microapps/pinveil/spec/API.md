# PinVeil API v1 contract (source of truth for server, SDKs, dashboard and docs)

Base URL: `https://kalpalabs.dpdns.org/pinveil/api/v1` (staging and tests use the same paths on any host).
All bodies JSON (`content-type: application/json`, max 2 KB unless stated). All responses `cache-control: no-store`.
Errors: `{"error": {"code": "snake_case", "message": "Plain sentence a person can read."}}` with a fitting HTTP status.
Times are ISO 8601 UTC. IDs are base64url, 22-64 chars.

## Keys (per project, made in the dashboard)
| Key | Prefix | Where it lives | Can call |
|---|---|---|---|
| Secret key | `sk_test_` / `sk_live_` | Business server only | accounts, sessions, verify, events |
| Publishable key | `pk_test_` / `pk_live_` | Browser | nothing alone; identifies the project for CORS |
| Session token | (random) | Browser, one PIN entry | step, pad, tap, confirm |
| Webhook secret | `whsec_` | Business server | verifying our webhooks |
Keys are stored only as SHA-256 hashes and shown once. Test keys use the same server but data is separate and never billed.
Browser routes answer CORS only for the project's allowed origins (exact `https://host[:port]`; `http://localhost:*` allowed for test keys).

## Business server routes (Bearer secret key)
- `POST /accounts` `{"user":"cust_42","pin":"4821"}` -> `200 {"user":"cust_42","length":4}`. Sets or replaces the PIN for one end user. `user`: 1-64 of `[A-Za-z0-9._@-]`. PIN 4-8 digits; refuse 0000, 1234-style runs and repeats (NIST blocklist) with `weak_pin`.
- `DELETE /accounts/{user}` -> `204`. `POST /accounts/{user}/unlock` -> `200 {"user":..,"fails":0}`.
- `POST /sessions` `{"user":"cust_42","mode":"shuffle"|"shift"|"veil","metadata":{..≤10 string pairs}}` -> `200 {"session":"ses_..","token":"..","length":4,"mode":"veil","expires_at":..,"pair_url":"https://…/pinveil/phone#s=..&p=.."(veil only)}`. `423 locked` with `retry_after_s` if the user is locked.
- `POST /verify` `{"session":"ses_.."}` -> `200 {"session":"..","user":"cust_42","result":"match"|"no_match"|"locked","attempts_left":4,"retry_after_s":0,"mode":"veil","completed_at":".."}`; `404 not_found` if not finished, already read, or another project's. Read once.
- `GET /events?limit=50&starting_after=evt_..` -> `200 {"data":[event…],"has_more":bool}`.

## Browser routes (session token; CORS)
- `GET /step?s=&t=` -> `{"i":0,"length":4,"mode":"shift","k":7?,"pairing":"waiting|claimed|confirmed|expired"?,"sas":"0381"?}`
- `GET /pad?s=&t=&i=` -> `image/svg+xml` picture of step i's keys (3x4 grid; slots 0-8 rows of three, slot 9 bottom middle). `409` in veil mode.
- `POST /tap` `{"s","t","slot":0-9}` -> `{"i":1,"done":false}`; last tap -> `{"i":4,"done":true}` after at least 700 ms whatever the result.
- `POST /confirm` `{"s","t","match":true|false}` -> `{"ok":true}` (veil: the person says the 4-digit codes match).
- Phone: `POST /pair` `{"s","p"}` -> `{"phone":"..","sas":"0381","merchant":"Shop name","length":4}`; second use of a pair code kills the session (`409 pair_reused`). `GET /phone?s=&q=` -> `{"confirmed":bool,"i":0,"length":4,"layout":["7","2",…]?,"done":bool}`.

## Site routes (no key)
- `GET /health` -> `200 {"ok":true,"version":"2.0.0","checks":{"store":"ok","secret":"ok"}}`; `503` with the same body (`ok:false`, a check `missing`/`error`) when the API can't run. Answers even without `PINVEIL_SECRET`. The status page reads it and shows "unknown" when it can't be reached.
- `POST /demo/enrol` `{"pin":"4821"}` -> `200 {"secret_key":"sk_test_..","user":"demo","mode":"test","expires_at":..}`. A throwaway project for the landing page sandbox, deleted after 1 hour, every mode allowed, never counted. 20/hour per IP.

## Dashboard routes (`/dash/*`, passkey sign-in, HttpOnly cookie; every non-GET needs header `X-PinVeil-CSRF: 1`)
- `POST /dash/register/options` `{"name":"Business"}` (signed out: new account; signed in: add a passkey, no body) -> WebAuthn creation options JSON. `POST /dash/register/verify` `{"response":RegistrationResponseJSON}` -> `{"owner":..}` and the cookie.
- `POST /dash/login/options` -> request options JSON. `POST /dash/login/verify` `{"response":AuthenticationResponseJSON}` -> `{"owner":..}`. `POST /dash/logout` -> `204`.
- `GET /dash/me` -> `{"id","name","plan","created","projects":n,"passkeys":[{"id"(hint),"created","last_used"}]}`. `GET /dash/plan` -> `{"plan","name","price_usd","monthly","projects","modes","webhooks","badge","billing":"off","plans"}`.
- `GET /dash/projects` -> `{"data":[project]}`; `POST /dash/projects` `{"name"}` -> `201 project` (`402 plan_limit` past the plan's projects); `PATCH /dash/projects/{id}` `{"name"}`.
  project = `{"id","name","created","origins":[..],"keys":{"test":{"secret_key"(hint),"publishable_key"(hint),"created"}|null,"live":..},"webhooks":{"test":{"url"}|null,"live":..}}`.
- Keys per mode (`test`|`live`): `POST /dash/projects/{id}/keys` `{"mode"}` -> `201 {"mode","secret_key","publishable_key","created","note"}` (shown once; `409 keys_exist`); `POST .../keys/{mode}/roll` -> `{"mode","secret_key","note"}`; `DELETE .../keys/{mode}` -> `204`.
- `PUT /dash/projects/{id}/origins` `{"origins":["https://host[:port]",..≤20]}` -> `{"origins"}` (`400 invalid_origins`).
- `PUT /dash/projects/{id}/webhook` `{"mode","url"|null}` -> `{"mode","url","secret"?,"note"?}` (secret only when first set; live needs a plan with webhooks: `402 plan_feature`). `POST .../webhook/{mode}/roll` -> `{"mode","secret","note"}`. `POST .../webhook/{mode}/test` -> `{"delivered","status","event"}` (event type `webhook.test`).
- `GET /dash/projects/{id}/usage` -> `{"months":[{"month":"2026-12","live","test"}..7, newest first],"plan","limit","used_this_month_all_projects"}`.
- `GET /dash/projects/{id}/events?mode=live|test&limit=1-100&starting_after=evt_..` -> `{"data":[event],"has_more"}`.

## Webhooks
`POST` to the project's endpoint, header `PinVeil-Signature: t=<unix>,v1=<hex HMAC-SHA256(whsec, t + "." + raw body)>`; reject if older than 300 s.
Events: `pin.verified`, `pin.failed`, `pin.locked`, `pairing.rejected`, `account.unlocked`. Body `{"id":"evt_..","type":..,"created":..,"data":{"session","user","mode","attempts_left"}}`. Retries 3 times with backoff. Never contains PINs, taps or layouts.

## Limits and security rules (server enforces)
- Session lives 3 min; pair code single use, 60 s; PIN hashed HMAC-SHA256(pepper, salt:pin), pepper derived from env `PINVEIL_SECRET` (≥32 chars). Missing secret -> 503.
- Lockout per user: 5 free tries, then waits 30 s, 5 min, 1 h; hard lock at 10 (business unlocks).
- Rate limits: 240 requests/min per IP; 60 sessions/min per project; demo enrol 20/hour per IP.
- Never log or store PIN, tap slots together with layouts after the session ends, or keys in clear.

## Usage and plans (counted per project per calendar month, UTC)
`completed_sessions`. Free: 1,000/month, 1 project, shuffle+shift. Test keys: every mode and webhooks, never billed, capped at 10,000 finished sessions a month per project. Starter $19: 50,000, veil, webhooks, no badge. Pro $49: 250,000, 5 projects, events export, priority email. Over the limit -> `402 plan_limit`. Billing is switched off: plans are set by the owner only.
