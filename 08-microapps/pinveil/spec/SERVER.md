# PinVeil v2 server: data model, limits, atomicity, env

The server behind `08-microapps/pinveil/spec/API.md`. It runs on **Netlify Functions (v2) + Netlify Blobs only**: no
database, no paid queue, no other service.

- Entry: `00-hq/site/netlify/functions/pv-api.mjs` (`config.path = "/pinveil/api/v1/*"`). The older Phone Veil relay
  (`pv-relay.mjs`, `/pinveil/api/relay`) is separate and unchanged.
- Code: `00-hq/site/netlify/functions/_pinveil/`: `v2.mjs` (router, business + browser routes, `/health`), `common.mjs`
  (HTTP replies, body cap, hashes, compare-and-swap, limiters), `pin.mjs` (layouts, pad SVG, weak PINs, lockout),
  `projects.mjs` (keys, origins, CORS, webhook-secret sealing), `usage.mjs` (plans, monthly counts), `webhooks.mjs`
  (events, signing, delivery, retry queue, cleanup), `dash.mjs` + `passkeys.mjs` (owner dashboard).
- Dependencies (exact versions in `00-hq/site/package.json`): `@netlify/blobs` 11.1.12 (MIT), `@simplewebauthn/server`
  14.2.1 (MIT). Their lockfile tree is MIT / Apache-2.0 / ISC / BSD / 0BSD only.

## Environment: one variable

| Name | Who sets it | What |
|---|---|---|
| `PINVEIL_SECRET` | The owner, in Netlify (site settings, environment variables, marked secret). Never committed, never invented by a builder. | A random string of at least 32 characters. |

Every other key is derived from it with HMAC-SHA256 under its own label (`pinveil/v2/<label>`), so one derived key never
reveals another: `pepper` (PIN hashes), `ids` (account record names), `dash-cookie` (cookie MACs), `whsec-enc`
(AES-256-GCM key for stored webhook secrets), `ip` (rate-limit buckets, so IPs aren't stored in the clear).

- Missing or shorter than 32 characters: every route answers `503 not_configured`, except `GET /health`, which says
  `checks.secret: "missing"`. Health never prints the value, its length or any error text.
- **Changing it is a reset**, not a rotation: every stored PIN stops matching (new pepper), account records get new
  names, every dashboard sign-in ends and stored webhook secrets can no longer be opened. Only change it if it leaked,
  then ask businesses to re-enrol PINs and set webhooks again.

## Blob keys (store `pinveil-v2`, `consistency: "strong"`)

`env` = `<project id>.t` (test keys) or `<project id>.l` (live keys); test and live data never mix.

| Key | Value | Lifetime |
|---|---|---|
| `proj/<pid>` | `{id, owner, name, created, origins[], keys:{test,live:{sk, pk, sk_hint, pk_hint, created}}, webhooks:{test,live:{url, sec}}, demo?, exp?}`. `sk`/`pk` are SHA-256 (base64url) of the keys; `sec` is the webhook secret sealed with AES-256-GCM. | Until deleted (demo: 1 h) |
| `key/<sha256(key)>` | `{pid, mode, kind:"sk"\|"pk", at, exp?}`: lookup from a presented key to its project. A key works only if this record AND the project's current hash agree. | Until rolled / revoked |
| `orig/<sha256(origin)>` | `{p:[pid…]}`: which projects allow an origin; used only to answer CORS preflights. | While listed |
| `owner/<oid>` | `{id, name, uid, plan, created, projects[], creds:[{id, publicKey, counter, transports, created, last_used}]}` | Until deleted |
| `cred/<sha256(credential id)>` | `{oid}`: passkey to owner. Written with `onlyIfNew`, so one passkey can't join two accounts. | Until deleted |
| `dses/<sid>` | `{oid, exp, at}`: dashboard session; the cookie only points here. Sign-out deletes it. `at` (sign-in time) gates adding a passkey to 10 minutes. | 12 h |
| `aud/<oid>/<aud_id>` | `{id, at, action, project?, mode?, count?}`: the owner's audit trail (`GET /dash/audit`). No keys, secrets, URLs or IPs. | 90 days (gc index) |
| `chal/<cid>` | `{kind:"reg"\|"auth", challenge, …, exp, used?}`: WebAuthn challenge, used at most once. | 5 min |
| `acct/<env>/<HMAC(ids, env:user)>` | `{salt, hash, len, fails, until, at}`; `hash` = HMAC-SHA256(pepper, salt + ":" + pin). The user id isn't in the key. | Until deleted |
| `ses/<sid>` | `{pid, km, env, demo, org[], merchant, user, mode, meta, len, lays[], taps[], exp, th, shifts?, pair?, done?, dead?}`. `th` = SHA-256 of the session token. | Deleted when the entry ends; at most 3 min |
| `res/<sid>` | `{session, user, result, attempts_left, retry_after_s, mode, completed_at, pid, km, exp}` | Deleted on first read; at most 10 min |
| `evt/<env>/<yyyymmdd>/<evt_id>` | The event exactly as sent: `{id, type, created, data:{session, user, mode, attempts_left}}`. | 30 days |
| `whq/<due ms, 15 digits>_<evt_id>` | `{pid, mode, raw, attempt, lease?}`: a webhook waiting for a retry. | Until sent or 3 retries |
| `use/<pid>/<yyyy-mm>` | `{live, test}`: finished sessions this UTC month. | Kept |
| `rl/<bucket>/<window>` | `{w, n, exp}`: shared fixed-window counter (sessions per project, demo pads and sign-ups per keyed IP hash), one blob per window. | Deleted by the gc sweep one window after it ends |
| `gc/<exp ms, 15 digits>/<key>` | `{}`: "delete `<key>` after `exp`" index for cleanup. | Until swept |

Never stored: a PIN, a secret or publishable key, a session or phone token, a pair code, a webhook secret in the
clear, `PINVEIL_SECRET`, or an IP address. Layouts and taps exist only inside `ses/<sid>` while the entry is open.
`tests/pinveil-v2-api.test.mjs` scans the whole fake store for each of these after full runs.

## Limits (all enforced by the server)

| What | Limit | Where |
|---|---|---|
| Body | 2 KB (passkey answers 16 KB); JSON only (`415` otherwise); `413` above | `readBody` |
| URL | 1,000 characters (`414`) | router |
| Requests per IP | 240 a minute, per warm function copy (in memory) | `limited` |
| Sessions per project | 60 a minute, shared through Blobs | `sharedLimited` |
| Demo pads per IP | 20 an hour, shared | `sharedLimited` |
| Dashboard sign-ups per IP | 10 an hour, shared | `sharedLimited` |
| Session | 3 min; pair code single use, 60 s; result readable once, 10 min | `pin.mjs LIMITS` |
| Last tap | answers no sooner than 700 ms, right PIN or wrong | `POST /tap` |
| Lockout | 5 free tries; the 6th, 7th and 8th-9th failures start 30 s, 5 min and 1 h waits; the 10th is a hard lock until the business unlocks | `afterFail` |
| Plans | Free 1,000 live sessions/month, 1 project, shuffle + shift; Starter 50,000, veil, webhooks; Pro 250,000, 5 projects. Live counts add up across an owner's projects. Test keys: 10,000/month per project, every mode, never billed. Over: `402 plan_limit`; missing feature: `402 plan_feature` | `usage.mjs` |
| Dashboard | 12 h session, 10 passkeys per account, 20 origins per project | `dash.mjs` |

Billing is off. An owner's plan (`owner/<oid>.plan`) is changed only by the operator; no route can change it.

## What is and isn't atomic on Netlify Blobs

Netlify Blobs has **no transactions across blobs**. Since `@netlify/blobs` 11 it does have **conditional writes on one
blob**: `setJSON(key, value, {onlyIfMatch: etag})` and `{onlyIfNew: true}` answer `modified: false` instead of
overwriting (checked in the 11.1.12 type definitions). `cas()` in `common.mjs` builds compare-and-swap on that: read
with its ETag, compute, write only if the ETag still matches, otherwise re-read and retry (6 tries, then `503 busy`).
Every value written through `cas()` carries a bumped `v`, so its ETag always changes. This relies on the store's strong
consistency; `list()` is used only for events, the retry queue and cleanup, where a late entry does no harm.

**Single-blob changes that are atomic:** a tap (append + "done" in `ses/`), pair claim / confirm (a second claim kills
the session), lockout counting (`acct/`), verify read-once (`res/`), challenge use-once (`chal/`), usage counts
(`use/`), shared rate limits (`rl/`), project and owner edits, retry-queue leases (60 s).

**The lockout race window and how it is closed.** Starting a session reads the lock state without a lock (a plain
`get`), so a person can open several pads before a lock lands, and work on them in parallel. The decision itself is in
one compare-and-swap on `acct/`: when an entry finishes, the server re-reads the account, re-checks the lock, compares
the PIN and writes the new failure count in the same write. Two entries finishing together can't both read "4 failures":
one write wins and the other re-reads and sees 5. So pads opened before a lock answer `locked` without checking their
PIN (test: "a lock reached in another session while this pad is open"), and the total number of PINs checked can't
pass 10 before the hard lock. What remains open: the start check can let a person *see* a fresh pad while locked
(harmless; it ends in `locked`), and a function copy that dies between the tap write and the account write leaves a
finished pad with no result: the business gets `404` from verify and must treat it as not verified (fails closed).

**Multi-blob sequences (not atomic) and why each is safe:**
- New key pair: `key/` records first, then the project write. A crash leaves an orphan lookup that never works (the
  project's hash doesn't match).
- Roll / revoke: the project write cuts the old key off at once; the old `key/` record is deleted after.
- Origins: project first, then the preflight index. A removed origin may still pass a preflight for a moment, but the
  real request is checked against the session's own list. Note: a session copies the project's origin list when it
  starts, so removing an origin affects pads opened after the change (open ones end within 3 minutes).
- New project: the owner's project slot is reserved first (so two clicks can't pass the plan), then the project is
  written. A crash leaves an empty slot that lists nothing.
- Plan check, then session: a project can pass its monthly limit by the sessions started in the same moment (at most
  60 a minute per project). Usage is counted after the result is written, so a crash can only under-count.
- Finish: result written, session deleted, usage counted, event logged and sent, in that order and none of it retried.
  The result is written first, so a crash later loses at most a usage count or an event, never the answer.
- The per-IP limit lives in each warm function copy's memory, so the real ceiling is 240 a minute times the number of
  copies. The limits that must hold everywhere (sessions per project, demo pads, sign-ups) are shared through Blobs and
  fail closed when Blobs is too busy.

## Webhooks

Signed `PinVeil-Signature: t=<unix>,v1=<hex HMAC-SHA256(whsec, t + "." + raw body)>`; receivers reject `t` older than
300 s (`verifySignature` in `webhooks.mjs` does it). One try right away (3 s timeout, after the reply through
`context.waitUntil`), then up to 3 retries at 1 min, 10 min and 1 h from the `whq/` queue. There is no scheduler: busy
requests run `maintain()` at most every 30 s per function copy (5 retries and 50 deletions a run), so with no traffic a
retry waits for the next request. Delivery is at least once; receivers dedupe on `id`.

SSRF guard: https only, no user/password, no `localhost`/`.internal`-style names, every resolved address must be public,
redirects are never followed. Known gap: the host is resolved once for the check and again by `fetch` (DNS rebinding
could switch it in between); closing it needs pinning the checked address, which plain `fetch` can't do with TLS.

## Dashboard sign-in

Passkeys only (WebAuthn, discoverable, user verification required, no attestation). The cookie `__Host-pv_dash` =
`<sid>.<exp>.<HMAC>`; HttpOnly, Secure, SameSite=Strict, Path=/, 12 h. A valid MAC is not enough: `dses/<sid>` must
still exist, so sign-out ends it everywhere. State-changing routes need `X-PinVeil-CSRF: 1` and, if the browser sends
`Origin`, our own origin. Every project route checks that the signed-in owner owns the project; anything else is `404`.
Credential counters must rise on each sign-in (a cloned passkey with an old counter is refused).

## Tests

```
cd 00-hq/site && npm ci --ignore-scripts
node --test tests/pinveil-v2-api.test.mjs tests/pinveil-v2-dash.test.mjs tests/pinveil-v2-fuzz.test.mjs tests/pinveil-v2-security.test.mjs tests/pinveil-relay.test.mjs
```

In-memory Blobs fake with ETags and conditional writes (`tests/pinveil-v2-helpers.mjs`), a fake clock, fake webhook
`fetch` and DNS: no network. **Stubbed:** only the four `@simplewebauthn/server` functions, through `deps.webauthn`;
the stub checks challenge, origin, RP ID, user verification, the credential and a rising counter. The real library's
option generators are called offline in one test. `.github/workflows/pinveil.yml` runs the same command.

## Not done here

Deploy (needs the owner's "go" and `PINVEIL_SECRET` set), events export (Pro), a scheduled cleanup function. Paid plans
(24 Dec 2026): the Kalpa app checkout sells them, `billing.mjs` redeems the signed unlock; offers stay off until Akhil's go.
Owner admin (`admin.mjs`, `PINVEIL_ADMIN_TOKEN`), account deletion and backups: spec/API.md and spec/PRODUCT.md.
