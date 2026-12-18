# The 18 Dec 2026 reels applied to every Kalpa world

Akhil sent 3 screenshots on 18 Dec 2026: "Check all to whole kalpalabs and enhance to that leval".

| Screenshot | Became |
|---|---|
| "20 (pen-test level) ways a stranger hacks your vibecoded app" (Braxton Bruzzy) | rows 124-143 in `00-hq/design/ENGINEERING-CHECKS.md`, machine rules in `eng_check.py` and `00-hq/tools/redos/`, 4 holes fixed (below) |
| "10 Ways a NORMAL User Breaks Your Vibe Coded App" (Ryan Naghibzadeh) | already rows since 17 Dec (`reel-checklists-2026-12-17.md`); checked again on today's code, still passing |
| icm-architect (GitHub, MIT) | judged against our agent teams: not adopted, reasons with numbers in `00-hq/research/icm-architect-2026-12-18.md` |

P = passes, F = failed and fixed on 18 Dec, – = not relevant (why in the note), plat = handled by the host (source given).
Tested on the code (`main` at a1a393d), offline: static rules on every file of every world, recheck on every regex,
timed attack strings, and unit tests that send the attacker's input to the real functions. No attack was sent to any
live site, third party or real payment.

## The 20 attacks, per world

| # | Attack | HQ site + kits + app pay + Tab Lifeboat server | BotBhai | Deals | Ledger Peaks | Tab Lifeboat (extension) | Static apps (Jyotish, Photo, Bhasha, QR, tracker) | n8n / Oracle / agents |
|---|---|---|---|---|---|---|---|---|
| 124 | HTTP/2 Rapid Reset | plat Netlify | plat Netlify + Cloudflare (door) | plat Cloudflare | plat Netlify | – no server | plat Netlify | P only SSH open; n8n on 127.0.0.1. Render n8n: Render's status unverified |
| 125 | bcrypt 72 bytes | – no bcrypt | P keys are SHA-256 of a random key | – | – | – | – | – |
| 126 | SAML bypass | – no SAML anywhere | – | – | – | – | – | – |
| 127 | nOAuth email spoof | – no sign-in | P admin = Supabase user id (`/auth/v1/user`), never email | – | – | – Google sign-in only for Drive storage, no account | – | – |
| 128 | GraphQL aliases | – no GraphQL anywhere | – | – | – | – | – | – |
| 129 | Code replay | P unlock codes are HMAC of payment id, bound to one item; restore needs the payment id | **F** `/owner <code>` could move a business's lead alerts to any chat again later; now one chat per key, owner warned on a replay | – | – | P licence keys are signed and checked against the server record | – | – |
| 130 | ReDoS | **F** `client_error` reports ran 3 regexes on unlimited text (55,000 letters = 2.7 s per request); now cut first. All other server regexes timed under 120 ms at 10,000 characters behind 500-4,096 character caps | P (web chat 500, Telegram 500, WhatsApp 4,096 caps) | P | P email length checked before the regex | **F** import check took **156 s on a 516-byte file** (exponential); rewritten as a loop | P | P (trusted feeds only) |
| 131 | JWT alg confusion | – no JWT | P tokens checked by Supabase Auth, not by our code | – | – | P licence uses ECDSA P-256 with a fixed algorithm | – | – |
| 132 | Request smuggling | plat Netlify | plat | plat | plat | – | plat | P no proxy chain of ours |
| 133 | Cache poisoning | P no publicly cached function response; no link built from Host / X-Forwarded-Host | P | P | P | – | P | – |
| 134 | Spoofed IP header | P `context.ip` everywhere | **F** 9 functions fell back to the caller's own `X-Forwarded-For` for rate limits; now only Netlify's address | P `cf-connecting-ip` (Cloudflare sets it) | P `context.ip`, test proves XFF is ignored | – | – | – |
| 135 | Views bypass RLS | – no database | P no view in any migration; RLS on every table (eng_check) | – | P same | – | – | – |
| 136 | Math.random tokens | P order ids, keys and codes use `randomBytes` / HMAC. The chat's `sid` uses Math.random but the server never reads it | **F** website chat visitor id (keys that visitor's session and bookings) came from Math.random; now `crypto.randomUUID()` | P | P | P ids for local lists only | P parental gate / shuffles only | P |
| 137 | Timing attack | P every signature and key compare uses `timingSafeEqual` | P | P constant-time compare | P | – | – | – |
| 138 | Padding oracle | – no decryption | P WhatsApp Flows use AES-128-GCM | – | – | P backup vault uses AES-GCM | – | – |
| 139 | Prototype pollution | P no deep merge of outside JSON | P | P | P | P imports read named fields only | P tracker backup keeps only known topic ids | – |
| 140 | Template injection | P fixed templates; text is escaped values | P WhatsApp templates are Meta-approved names | P | P | – | – | P agent prompts are fixed files |
| 141 | XXE | – no XML | – | – | – | P bookmarks HTML parsed as `text/html` (no entities) | – | P `worldcheck.py` reads two fixed government RSS feeds with ElementTree (no external entities by default) |
| 142 | WebSocket hijack | – no WebSocket server | – | – | – | – | – | P n8n editor only through the SSH tunnel |
| 143 | Unicode usernames | P no usernames; buyer emails come from the payment page and are compared lowercased; recovery answers only with the stored record | P business identity = owner's WhatsApp digits | – | P | – | – | – |

Live database check: the Supabase connector in this session sees no projects, so the views/RLS row rests on the
migrations (eng_check database row) and the SQL tests, not on the live advisor.

## The 10 normal-user breaks, checked again (rows from 17 Dec)

All 10 still pass on today's code: eng_check's rows 114-121 show no FAIL in any of the 15 worlds, and the flows built
since 17 Dec (app unlock with PayPal, Kalpa QR stand order) were read for each break: pay buttons lock on the first
tap and the server checks the order (1); emails are lowercased before use (2); names are length-checked only, so
O'Brien and రవి pass (3); photo inputs take `image/*` (4); no product has passwords (5); dates are stored UTC and shown
IST (6); every paid flow has a "Check again" path and a signed webhook (7); delete-my-data is one message on the privacy
page (8); relay emails pass every email check (9); load: static pages, Razorpay/PayPal carry checkout load, and the HQ
live load test (p95 8.1 s on 20 Nov) still waits for the shared limiter to go live (O, unchanged since 17 Dec).

## What was fixed (with a test that fails on the old code)

1. Tab Lifeboat bookmarks import (row 130): `04-extensions/src/lib/html-import.ts`, test `tests/pentest-18dec.test.ts`
   (old code: still running after 60 s; new: under 200 ms on 1 MB).
2. HQ chat error reports (row 130): `00-hq/site/netlify/functions/chat.mjs`, test at the end of `tests/chat.test.mjs`.
3. BotBhai rate-limit address (row 134): `L.clientIp()` in `_lib.js`, used by 9 functions; eng_check IP-SPOOF now fails
   any `X-Forwarded-For` read in server code, and `test_eng_check.py` checks every world stays clean.
4. BotBhai owner code (row 129): `telegram.js`, test in `telegram.test.js`.
5. BotBhai website chat visitor id (row 136): `web/page.js`.

## Sources (checked 18 Dec 2026; [F] = page read, the rest seen in search results)
- Rapid Reset: Netlify blog "Netlify successfully mitigates CVE-2023-44487" [F]; Cloudflare blog, Oct 2023 [F]; F5/NGINX advisory [F]; Caddy forum (Go 1.21.3) [F].
- bcrypt 72 bytes: Okta advisory, 1 Nov 2024 [F]; josephscott.org write-up [F].
- SAML: GitLab advisory CVE-2024-45409 [F]; GitHub Security Lab, parser differentials (CVE-2025-25291/25292) [F].
- nOAuth: Descope blog, 20 Jun 2023 [F]; Microsoft MSRC blog, Jun 2023.
- GraphQL: OWASP GraphQL Cheat Sheet [F]. Code replay: RFC 6238 §5.2 [F].
- ReDoS: OWASP ReDoS page [F]; recheck docs [F]. JWT: PortSwigger "algorithm confusion" [F].
- Smuggling and cache poisoning: PortSwigger Web Security Academy [F].
- Spoofed IP: MDN X-Forwarded-For [F]; Netlify Functions API (`context.ip`) [F]; Netlify forum on `x-nf-client-connection-ip` [F].
- Views/RLS: Supabase splinter lint 0010 `security_definer_view` [F]. Math.random: V8 blog "There's Math.random(), and then there's Math.random()" [F].
- Timing: Cloudflare Workers "protect against timing attacks" [F]. Padding oracle: Microsoft Learn, CBC vulnerabilities [F].
- Prototype pollution and SSTI: OWASP cheat sheets [F]. XXE: lxml 5.0 changelog [F]; OSV GHSA-vfmq-68hx-4jfw (lxml < 6.1.0) [F]; OWASP XXE cheat sheet [F].
- WebSocket: PortSwigger CSWSH [F]; CWE-1385 [F]. Unicode: Spotify Engineering "Creative usernames and Spotify account hijacking", 18 Jun 2013 [F] (no second source found).
- Normal-user breaks: Stripe idempotent requests [F]; Razorpay webhook best practices [F]; Apple HEIF support page [F]; OWASP Forgot Password cheat sheet [F]; DPDP Act 2023 s.12 [F]; Apple Private Email Relay docs [F]; Supabase connection pooling docs [F].
