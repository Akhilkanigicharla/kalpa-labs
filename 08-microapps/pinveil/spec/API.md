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

## Webhooks
`POST` to the project's endpoint, header `PinVeil-Signature: t=<unix>,v1=<hex HMAC-SHA256(whsec, t + "." + raw body)>`; reject if older than 300 s.
Events: `pin.verified`, `pin.failed`, `pin.locked`, `pairing.rejected`, `account.unlocked`. Body `{"id":"evt_..","type":..,"created":..,"data":{"session","user","mode","attempts_left"}}`. Retries 3 times with backoff. Never contains PINs, taps or layouts.

## Limits and security rules (server enforces)
- Session lives 3 min; pair code single use, 60 s; PIN hashed HMAC-SHA256(pepper, salt:pin), pepper derived from env `PINVEIL_SECRET` (≥32 chars). Missing secret -> 503.
- Lockout per user: 5 free tries, then waits 30 s, 5 min, 1 h; hard lock at 10 (business unlocks).
- Rate limits: 240 requests/min per IP; 60 sessions/min per project; demo enrol 20/hour per IP.
- Never log or store PIN, tap slots together with layouts after the session ends, or keys in clear.

## Usage and plans (counted per project per calendar month, UTC)
`completed_sessions`. Free: 1,000/month, 1 project, shuffle+shift. Starter $19: 50,000, veil, webhooks, no badge. Pro $49: 250,000, 5 projects, events export, priority email. Over the limit -> `402 plan_limit`. Billing is switched off: plans are set by the owner only.
