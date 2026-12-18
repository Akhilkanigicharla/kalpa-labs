# BUGS: running ledger of regressions, bad AI output and their fixes (project doc 8, started 17 Dec 2026)

Add a line when a bug reaches `main`, a live page or a customer, or when an AI draft was wrong in a way worth remembering.
Write what broke, how it was found, the fix commit, and the test that now guards it. Outages get a full note in
`00-hq/log/incidents/`; a lesson for later builders also goes in `python3 00-hq/agents/factory.py learn <world> <id> "<lesson>"`.

| Date | World | What broke | Found by | Fix | Guard |
|---|---|---|---|---|---|
| 20 Nov 2026 | HQ site | live chat load test: p95 8.1 s, 4 of 70 replies were 503, the limiter gave no 429 | `tests/load_chat.mjs` (row 64) | shared limit in Netlify Blobs (A303, built; goes live with C101) | `limiter_blobs.test.mjs` |
| 12 Dec 2026 | BotBhai | /owner login code could be guessed without a cap; webhook handshake echoed any text | hacker reel test (`00-hq/audit/hacker-checklist-2026-12-12.md`) | PR 43 | `telegram.test.js` (owner code), `comments.test.js` (handshake) |
| 17 Dec 2026 | Kit checkout | a dropped connection after paying left the buyer with only an email address to write to, and no way to check again | normal-user reel (row 117) | "Check again" button, kit still sent from Razorpay's order notes | `kit-pay.test.mjs` |
| 17 Dec 2026 | Photo Studio | an iPhone HEIC photo opened on Android or a computer said "choose a photo file" | normal-user reel (row 116) | HEIC named in the message, 40 MB size message | `photo-studio/test` |
| 17 Dec 2026 | BotBhai embed, Tab Lifeboat options | full-height screens used only `100vh`, so a phone's address bar could hide the bottom | design-polish reel (tip 15) | `100svh` after `100vh` | `polishcheck.mjs` FAIL rule |
| 18 Dec 2026 | Gold bot demo | the bot wrote no log line from 12 Dec to 17 Dec 14:38 server time (not running after the 12 Dec re-install) and the daily check kept reporting "2 trades" without noticing | Akhil asked "why bot not taking any trades" | daily report now opens with "Bot alive / BOT SILENT" (3 h rule), shows per-day blockers; check extended to 31 Jan. Why the 12 Dec install left it stopped: not known (no server access from this session) | `tests/test_demo_vs_replay.py` |
| 18 Dec 2026 | Kit checkout | first live ₹199 test sale: every webhook call answered 502 because the Telegram alert failed, so the sale was never marked, Razorpay kept retrying and no kit went out (the alert was also the only delivery path) | Akhil's live test, deploy session report | webhook records the sale first, emails the kit (Apps Script mailer), alerts last and answers 200 whatever a side job does; Telegram's reason now logged, token paste slips cleaned. Why Telegram refused: not known (the old code dropped its answer; the next failure is logged) | `kit-delivery.test.mjs`, `03-kits/delivery/kit-mailer.test.mjs` |
