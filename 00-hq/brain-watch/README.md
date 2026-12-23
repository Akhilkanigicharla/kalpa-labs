# brain-watch: the company brain's second home on Cloudflare (A600, 23 Dec 2026)

Akhil, 23 Dec 2026: "what are the other ways we can provide free compute to company so that company can run under brain and
also set up brain properly as it helps to run company".

**Short answer:** the brain lives on one small Oracle box (952 MB). If that box or the brain stops, nobody noticed until
Akhil asked. brain-watch is a tiny Cloudflare Worker on the free plan that:

| Job | How | Free-plan cost |
|---|---|---|
| Heartbeat | the box sends a beat every 5 min (`beat.py`, systemd timer) with: box name, is `kalpa-brain.service` active, free memory, load | 288 requests/day of 100,000 |
| Off-box state copy | each beat carries the brain's `state.json` (max 256 KB) into the D1 database `kalpa-brain`; `beat.py restore` puts it on a new box (the Ampere A1 when Oracle has room) | 288 D1 writes/day of 100,000 |
| Quiet-brain alert | every 15 min: if no box with the brain **active** has beaten for 45 min, one Telegram note to Akhil's private chat; one more when it is back | 1 of 5 free cron triggers |

Waiting on D1 or Telegram does not count toward the 10 ms CPU limit (developers.cloudflare.com/workers/platform/limits, read
23 Dec 2026). The Worker never touches GitHub, money, models or public channels; Telegram goes only to a private chat id.

## Endpoints (all but /health need `Authorization: Bearer <BEAT_KEY>`, else 404)
`GET /health` → ok · `POST /beat` (headers `X-Brain-*`, body = state.json) → 204 · `GET /state[?host=]` → newest state copy ·
`GET /status` → newest beat per box.

## Deploy
Merge to main (or Actions → brain-watch → Run workflow). The workflow makes a new BEAT_KEY, uploads the Worker through the
Cloudflare API with `CLOUDFLARE_D1_TOKEN` (Workers Scripts + D1 edit), turns on its workers.dev address, installs
`kalpa-brain-beat.timer` on `BRAIN_HOST` (else `N8N_ORACLE_HOST`; never the gold-bot server) and checks one beat arrived.
Kill switch: `ENABLED = "0"` in `wrangler.toml`. D1 database `kalpa-brain` (id in wrangler.toml) was created on 23 Dec 2026
with the tables in `schema.sql`.

## Tests
`node --no-warnings 00-hq/brain-watch/test.mjs` (21 checks on a real SQLite shaped like D1) ·
`python3 00-hq/brain-watch/test_deploy.py` (no secret printed) · `python3 00-hq/brain-watch/test_beat.py`.
