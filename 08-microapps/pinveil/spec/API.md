# PinVeil API v1 contract (source of truth for server, SDKs, dashboard and docs)

Base URL: `https://kalpalabs.dpdns.org/pinveil/api/v1` (staging and tests use the same paths on any host).
All bodies JSON (`content-type: application/json`, max 2 KB unless stated). All responses `cache-control: no-store`.
Errors: `{"error": {"code": "snake_case", "message": "Plain sentence a person can read."}}` with a fitting HTTP status.
Times are ISO 8601 UTC. IDs are base64url, 22-64 chars.

## Keys (per project, made in the dashboard)
| Key | Prefix | Where it lives | Can call |
|---|---|---|---|
| Secret key | `pv_secret_test_` / `pv_secret_live_` | Business server only | accounts, sessions, verify, events |
| Publishable key | `pv_pub_test_` / `pv_pub_live_` | Browser | nothing alone; identifies the project for CORS |
| Session token | (random) | Browser, one PIN entry | step, pad, tap, confirm |
| Webhook secret | `pv_hook_` | Business server | verifying our webhooks |
Keys are stored only as SHA-256 hashes and shown once. Test keys use the same server but data is separate and never billed.
Browser routes answer CORS only for the project's allowed origins (exact `https://host[:port]`; `http://localhost:*` allowed for test keys).

## Business server routes (Bearer secret key)
- `POST /accounts` `{"user":"cust_42","pin":"4821"}` -> `200 {"user":"cust_42","length":4}`. Sets or replaces the PIN for one end user. `user`: 1-64 of `[A-Za-z0-9._@-]`. PIN 4-8 digits; refuse 0000, 1234-style runs and repeats (NIST blocklist) with `weak_pin`.
- `DELETE /accounts/{user}` -> `204`. `POST /accounts/{user}/unlock` -> `200 {"user":..,"fails":0}`.
- `POST /sessions` `{"user":"cust_42","mode":"shuffle"|"shift"|"veil","metadata":{..≤10 string pairs}}` -> `200 {"session":"ses_..","token":"..","length":4,"mode":"veil","expires_at":..,"pair_url":"https://…/pinveil/phone#s=..&p=.."(veil only)}`. `423 locked` with `retry_after_s` if the user is locked.
- `POST /verify` `{"session":"ses_.."}` -> `200 {"session":"..","user":"cust_42","result":"match"|"no_match"|"locked","attempts_left":4,"retry_after_s":0,"mode":"veil","completed_at":".."}`; `404 not_found` if not finished, already read, or another project's. Read once.
- `GET /events?limit=50&starting_after=evt_..` -> `200 {"data":[event…],"has_more":bool}` (newest first, limit 1-100, kept 30 days).
- `POST /sessions` also answers `402 plan_limit` / `402 plan_feature` (see Usage), `404 not_found` if the user has no PIN, `429 rate_limited`.

## Browser routes (session token; CORS)
- `GET /step?s=&t=` -> `{"i":0,"length":4,"mode":"shift","k":7?,"pairing":"waiting|claimed|confirmed|expired"?,"sas":"0381"?}`
- `GET /pad?s=&t=&i=` -> `image/svg+xml` picture of step i's keys (3x4 grid; slots 0-8 rows of three, slot 9 bottom middle). `409` in veil mode.
- `POST /tap` `{"s","t","slot":0-9,"i":step}` (`i` optional but the kits always send it; a tap for a step already past is refused with `409 wrong_step`) -> `{"i":1,"done":false}`; last tap -> `{"i":4,"done":true}` after at least 700 ms whatever the result.
- `POST /confirm` `{"s","t","match":true|false}` -> `{"ok":true}` (veil: the person says the 4-digit codes match).
- Phone: `POST /pair` `{"s","p"}` -> `{"phone":"..","sas":"0381","merchant":"Shop name","length":4}`; second use of a pair code kills the session (`409 pair_reused`). `GET /phone?s=&q=` -> `{"confirmed":bool,"i":0,"length":4,"layout":["7","2",…]?,"done":bool}`.

Browser route errors: `410 expired` for a gone, finished, expired or wrong-token session (all read the same); `403 origin_not_allowed` for an Origin the project doesn't allow; `409` for out-of-order steps (`wrong_step`, `pair_first`, `already_done`, `veil_mode`). Only these six routes answer CORS (including `OPTIONS` preflight, `Vary: Origin`); the pad picture is never readable cross-origin (show it with `<img>`).

## Public routes
- `GET /health` -> `200 {"ok":true,"version":"2.0.0","checks":{"store":"ok","secret":"ok"}}`, or `503` with `"missing"`/`"error"` in a check. Never shows a secret or error text.
- `POST /demo/enrol` `{"pin":"9731"}` -> `200 {"secret_key":"pv_secret_test_..","user":"demo","mode":"test","expires_at":..}`: a throwaway test project for the public demo page, deleted after 1 hour; 20 per IP per hour. A demo key can set the PIN of the user `demo` only (`403 demo_only` for any other user).

## Dashboard routes (`/dash/*`, owner's browser, same origin)
Passkey (WebAuthn) sign-in only. Session cookie `__Host-pv_dash`: HttpOnly, Secure, SameSite=Strict, 12 h. Every non-GET route needs header `X-PinVeil-CSRF: 1` (else `403 csrf_failed`). Signed out -> `401 signed_out`. A project the owner doesn't own -> `404 not_found`.
- `POST /dash/register/options` `{"name":"Shop"}` (signed out: new account, 10 per IP per hour; signed in: add a passkey, up to 10, only within 10 minutes of signing in, else `403 reauth_required`) -> WebAuthn creation options. `POST /dash/register/verify` `{"response":<attestation JSON>}` -> `{"owner":{..}}` + cookie.
- `POST /dash/login/options` `{}` -> WebAuthn request options. `POST /dash/login/verify` `{"response":<assertion JSON>}` -> `{"owner":{..}}` + cookie. `POST /dash/logout` -> `204`.
- `GET /dash/me`, `GET /dash/plan` -> `{plan, name, monthly, projects, modes, webhooks, badge, plan_until, billing:"app-checkout", offers, plans}`. `offers` names the Kalpa app-checkout offers per plan, region (`in` rupees via Razorpay, `intl` US dollars via PayPal) and period; the dashboard links to `/apps/pay/<offer>/`. A plan whose `plan_until` has passed reads as Free; keys and projects stay.
- `DELETE /dash/account` `{"confirm":"<account name>"}` -> `{deleted:true, projects}` and the cookie cleared. Deletes keys, passkeys, projects, allowed websites, end-user PIN records, events, deliveries, usage and audit lines (bulk rows right after the answer). `400 confirm_name` unless the name matches.
- Owner admin, `/admin/*` (Kalpa admins only, `Authorization: Bearer <PINVEIL_ADMIN_TOKEN>` checked on every call; unset = `404`; 10 wrong tokens per IP per 15 min = `429`): `GET owners?q=`, `GET owners/{oid}` (logged first), `POST owners/{oid}/block {blocked, reason}`, `POST owners/{oid}/plan {plan, until}`, `POST owners/{oid}/recovery` (one-time 30-minute link `/pinveil/dashboard/#recover=pvr_…` that adds a passkey), `GET errors`, `GET log`, `GET|PUT switches {sessions, demo, signups, webhooks}`. Paused features answer `503 paused` with a plain sentence; paused webhooks wait in the queue. A paused account answers `403 account_paused`.
- `POST /dash/billing/redeem` `{"unlock":{"item":"pinveil-starter"|"pinveil-pro","pid","exp","sig"}}` (the signed unlock the checkout stores in the browser) -> `{changed, plan, plan_until, name}`. Checked by the checkout's own `checkUnlock` (signature, end date, refunds/disputes). Errors: `400 invalid_unlock`, `409 unlock_used` (one payment upgrades one account), `410 unlock_refunded` / `unlock_expired`, `429`, `503 billing_off` (nothing charged). Never downgrades or shortens an active plan.
- `GET /dash/audit?limit=50&starting_after=aud_..` -> `{"data":[{"id":"aud_..","at":..,"action":"keys.created","project"?,"mode"?,"count"?}],"has_more":bool}`: the owner's own actions, newest first, kept 90 days. Actions: `account.created`, `signed_in`, `signed_out`, `passkey.added`, `project.created`, `project.renamed`, `keys.created`, `secret_key.rolled`, `keys.revoked`, `origins.changed`, `webhook.set`, `webhook.removed`, `webhook_secret.rolled`. Never holds a key, secret, URL or IP.
- `GET /dash/projects`, `POST /dash/projects` `{"name"}` (`402 plan_limit` past the plan's projects), `GET|PATCH /dash/projects/{pid}` `{"name"}`.
- `POST /dash/projects/{pid}/keys` `{"mode":"test"|"live"}` -> `201 {"secret_key","publishable_key",..}` shown once (`409` if that mode has keys); `POST /dash/projects/{pid}/keys/{mode}/roll` -> new secret key once, the old one stops at once; `DELETE /dash/projects/{pid}/keys/{mode}` -> `204`.
- `PUT /dash/projects/{pid}/origins` `{"origins":["https://shop.example.com"]}` (exact https origins, up to 20).
- `PUT /dash/projects/{pid}/webhook` `{"mode","url"}` (public https URL; `null` removes) -> the `pv_hook_` secret once when first set; `POST /dash/projects/{pid}/webhook/{mode}/roll`; `POST /dash/projects/{pid}/webhook/{mode}/test` -> `{"delivered","status","event"}` (sends a signed `webhook.test` event).
- `GET /dash/projects/{pid}/usage` -> this month + 6 before (`live`, `test`) and the plan limit; `GET /dash/projects/{pid}/events?mode=&limit=&starting_after=`.

## Webhooks
`POST` to the project's endpoint, header `PinVeil-Signature: t=<unix>,v1=<hex HMAC-SHA256(whsec, t + "." + raw body)>`; reject if older than 300 s.
Events: `pin.verified`, `pin.failed`, `pin.locked`, `pairing.rejected`, `account.unlocked` (plus `webhook.test` from the dashboard's test button). Body `{"id":"evt_..","type":..,"created":..,"data":{"session","user","mode","attempts_left"}}`. Retries 3 times (1 min, 10 min, 1 h). At least once: dedupe on `id`. Live webhooks need Starter or Pro. Never contains PINs, taps or layouts.

## Limits and security rules (server enforces)
- Earphone Shift offset `k` is drawn fresh for every step, uniform over 0-9 (0 included), so a seen key says nothing about the digit.
- Webhook URLs must be public https; IPv6 forms that carry an IPv4 address (::ffff:, NAT64, 6to4) are judged by that address, and the address is checked again when the connection is made.
- Session lives 3 min; pair code single use, 60 s; PIN hashed HMAC-SHA256(pepper, salt:pin), pepper derived from env `PINVEIL_SECRET` (≥32 chars). Missing secret -> 503.
- Lockout per user: 5 free tries, then waits 30 s, 5 min, 1 h; hard lock at 10 (business unlocks).
- Rate limits: 240 requests/min per IP; 60 sessions/min per project; demo enrol 20/hour per IP; dashboard sign-ups 10/hour per IP.
- Never log or store PIN, tap slots together with layouts after the session ends, or keys in clear.

## Usage and plans (counted per project per calendar month, UTC)
`completed_sessions`. Free: 1,000/month, 1 project, shuffle+shift. Starter $19: 50,000, veil, webhooks, no badge. Pro $49: 250,000, 5 projects, events export, priority email. Over the limit -> `402 plan_limit`; a mode or webhook the plan lacks -> `402 plan_feature`. Test keys: every mode and webhooks, 10,000 completed sessions/month per project, never billed. Billing is switched off: plans are set by the owner only.
