# brain-watch: the company brain's second home on Cloudflare (A600, 23 Dec 2026)

Akhil, 23 Dec 2026: "what are the other ways we can provide free compute to company so that company can run under brain and
also set up brain properly as it helps to run company".

**Short answer:** the brain lives on one small Oracle box (952 MB). If that box or the brain stops, nobody noticed until
Akhil asked. brain-watch is a tiny Cloudflare Worker on the free plan that:

| Job | How | Free-plan cost |
|---|---|---|
| Heartbeat | the box sends a beat every 5 min (`beat.py`, systemd timer) with: box name, is `kalpa-brain.service` active, free memory, load | 288 requests/day of 100,000 |
| Off-box state copy | each beat carries the brain's `state.json` (max 256 KB) into the D1 database `kalpa-brain`; `beat.py restore` puts it on a new box (the Ampere A1 when Oracle has room) | 288 D1 writes/day of 100,000 |
| Backup model | `POST /v1/chat/completions` (OpenAI shape) answers from Workers AI through the account's own AI binding: GLM-4.7-Flash, then Gemma 4 26B. The deploy points the brain's `local` model slot (`KL_LOCAL_URL`/`KL_LOCAL_KEY` in `/etc/kalpa/brain.env`) at it, unless a real local model on 127.0.0.1 (the A1) holds the slot | Workers AI free 10,000 neurons/day; used only after every hosted free model fails |
| Quiet-brain alert | every 15 min: if no box with the brain **active** has beaten for 45 min, one Telegram note to Akhil's private chat; one more when it is back | 1 of 5 free cron triggers |

Waiting on D1 or Telegram does not count toward the 10 ms CPU limit (developers.cloudflare.com/workers/platform/limits, read
23 Dec 2026). The Worker never touches GitHub, money, models or public channels; Telegram goes only to a private chat id.

## Endpoints (all but /health need `Authorization: Bearer <BEAT_KEY>`, else 404)
`GET /health` → ok · `POST /beat` (headers `X-Brain-*`, body = state.json) → 204 · `GET /state[?host=]` → newest state copy ·
`GET /status` → newest beat per box · `POST /v1/chat/completions` → backup model.

Why this backup and not the others (checked 23 Dec 2026, provider page + two sources each, Akhil: "setup zerogpu or use
telegram serverless bots or any chinese or opensource compute even in india also which best for us"): Hugging Face ZeroGPU
needs a PRO account to host a Space in practice (HF's own Space-creation tool says so; forum reports Jul and Oct 2026; the
docs still say free accounts get 2) and gives free users 5 GPU-minutes a day; Telegram Serverless runs bot code but has no
models; Chinese free models need a Chinese phone or ID (SiliconFlow .cn, ModelScope, Baidu) or are one-time credit
(Alibaba, DeepSeek, Kimi), and Z.ai is already in the chain; India: the IndiaAI compute portal is subsidised, not free, and
needs DPIIT recognition plus revenue or funding thresholds, Bhashini has no LLM and needs written approval for commercial
use, Sarvam gives a one-time ₹100 credit; Pollinations' keyless tier is 100 replies a day per IP with no stated business
terms; AI Horde shows prompts to volunteers. Workers AI is already Kalpa's account, needs no new sign-up or card, and the
binding means no token sits on the box.

## Deploy
Merge to main (or Actions → brain-watch → Run workflow). The workflow makes a new BEAT_KEY, uploads the Worker through the
Cloudflare API with `CLOUDFLARE_D1_TOKEN` (Workers Scripts + D1 edit), turns on its workers.dev address, installs
`kalpa-brain-beat.timer` on `BRAIN_HOST` (else `N8N_ORACLE_HOST`; never the gold-bot server) and checks one beat arrived.
Kill switch: `ENABLED = "0"` in `wrangler.toml`. D1 database `kalpa-brain` (id in wrangler.toml) was created on 23 Dec 2026
with the tables in `schema.sql`.

## Tests
`node --no-warnings 00-hq/brain-watch/test.mjs` (21 checks on a real SQLite shaped like D1) ·
`python3 00-hq/brain-watch/test_deploy.py` (no secret printed) · `python3 00-hq/brain-watch/test_beat.py`.
