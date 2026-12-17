# The 17 Dec 2026 reels applied to every Kalpa world

Akhil sent 16 screenshots on 17 Dec 2026: "Use all the information in the images and enhance the whole kalpalabs with all
the features and add this a standard for going forward." What each screenshot became:

| Screenshot | Became |
|---|---|
| 10 ways a normal user breaks your app | rows 114-119 in `00-hq/design/ENGINEERING-CHECKS.md` (+ 4 mapped to existing rows), audit below |
| 19 security holes on a vibe-coded SaaS app | rows 120-123 (+ 15 mapped to existing rows), audit below |
| What a hacker tries (14) | already applied 12 Dec 2026: `hacker-checklist-2026-12-12.md` (PRs 43-46); nothing new in this copy |
| 17 design polish tips | `00-hq/design/DESIGN-POLISH.md` + `node 00-hq/design/polishcheck.mjs` (FAIL rows in CI) |
| 15 project .md files | `00-hq/PROJECT-DOCS.md` (map) + 5 new files: DECISIONS, FLOW, BUGS, DEPENDENCIES, MODELS, MENTAL-MODEL |
| What to put in CLAUDE.md (8 sections) | root `CLAUDE.md` already had all 8 (10 Dec); world files now checked by `test_project_docs.py`; b2 had none, added |
| 14 candlestick patterns, order-block strength | backtested as gold-bot filters: `07-trading/research/reel-patterns-ob-2026-12-17.md` (neither helps; bot unchanged) |
| Repos and tools (OpenJarvis, ego-lite, gstack, pstack, Karpathy, mattpocock, 20 Claude repos, Order Block Terminal, solo-startup tools, MT5 build 6380) | checked: `00-hq/research/reel-repos-2026-12-17.md` (nothing new to adopt) |
| Razorpay "verify your bank account with UPI" | Akhil's own account step, not a feature; left with him |

P = passes, F = failed and fixed on 17 Dec, O = open (needs Akhil or later work), – = not relevant (why in the note).

## Normal-user breaks (rows 20, 114-119, 92, 67, 36/64)

| Break | HQ site + chat | Kit checkout | App unlock checkout | Tracker | Jyotish / Photo / Bhasha / QR | BotBhai | Deals | Ledger Peaks | Tab Lifeboat |
|---|---|---|---|---|---|---|---|---|---|
| 1 Double-tapped pay (20) | – | P button locks on the first tap (`busy`) | P same | – | – | P admin marks paid, no buyer button | P Razorpay page, webhook event id used once | – | – not sold yet |
| 2 Capital-letter email (114) | P no email stored | P lowercased before the order | – no email | – | – | P owner email lowercased (`onboard.js`) | P Razorpay holds it | P lowercased (`intake.js`) | – |
| 3 Apostrophe in a name (115) | P length checks only | – no name asked | – | P | P | P | – | P | – |
| 4 iPhone photo (116) | – | – | – | – | F Photo Studio: HEIC now named in a clear message, 40 MB size message (iPhone already sends JPG through `accept="image/*"`) | – | – | – CSV/JSON only | – |
| 5 Password reset mail (92) | – no logins | – | – | – | – | – no passwords: owners open their dashboard with a private key | – | – | – |
| 6 Another time zone (67) | P IST shown | – | – | P dates are the phone's own | P | P stored UTC, shown IST | – | P | P |
| 7 Lost signal after paying (117) | – | F "Check again" button + "your kit still comes to <email>"; Razorpay keeps the order notes | P had "Check again" | – | – | – | P delivery by signed webhook; bookmarkable thanks page | – | O Pro not sold yet; payment provider to be chosen |
| 8 No delete button (118) | P "DELETE" by one message (`privacy.html`) | P same page covers kit buyers | – unlock is on the phone | P "Clear all my progress" | P Jyotish clear button, Bhasha reset, Photo never stores, QR keeps only language/theme | P processor agreement + retention page | P via support email | P files deleted after 14 days | P snapshots deletable; uninstall removes |
| 9 Hide-my-email (119) | P | P (any domain, no TLD cap) | – | – | – | P | P | P (relay domain not on the free-mail list) | P |
| 10 10,000 at once (36, 14, 64) | O live load test p95 8.1 s (20 Nov); shared limiter built (A303), goes live with C101 | P Razorpay carries the load; 20 tries/min/IP brake | P same | P static | P static | P Supabase pooled REST | P static + Cloudflare | P | P local |

## SaaS security holes (new rows 120-123; the other 15 map to rows already checked on 12 Dec)

| Hole | Result across worlds |
|---|---|
| Lock down CORS (120) | P BotBhai: only the public website chat sends `*`; owner, admin, billing, inbox and push routes send none. HQ checkout and chat functions send none. Machine rule in eng_check. |
| Debug mode off in prod (121) | P no `debug=True`, `DEBUG = True`, `"debug": true` or public source maps anywhere (eng_check FAIL rule, all 15 checker worlds). |
| CAPTCHA on public forms (122) | P BotBhai bookings: Cloudflare Turnstile. HQ contact form: honeypot + Netlify Forms. Ledger Peaks intake: honeypot + 5 MB/type check. Chat: per-visitor limit. Tab Lifeboat uninstall note: goes only to PostHog's own limits. |
| Private storage buckets (123) | P no Supabase/R2 bucket is created public (eng_check database row). |

## Design polish (17 tips), first run on 13 customer UIs

FAIL fixed: BotBhai embed and Tab Lifeboat options page used only `100vh` (now `100svh` too). WARN fixed: slashed zeros on
BotBhai and Tab Lifeboat code text; a preview card (description + og:image) on Bhasha Kids (Jyotish's offline page bans remote URLs by its own test, so its card waits for its landing page); the Cluster 1
visit sheet marked `noindex`. Manual rows (alignment lines, eased gradients, group fades, one highlight, tinted shadows,
urgency in words, buttons on one line) are looked at in each world's next 390 px tap test.

## Not done here and why
- **Phone tap test (390 px, light + dark):** this session has no browser (downloads are blocked), so the changed pages
  (kit pay page, Photo Studio, BotBhai embed, Bhasha Kids) still need `test_tap_sweep.py` / `phone_tap.py`;
  the quality workflow runs them, and GitHub Actions has been paused since 13 Dec 2026.
- **Live:** nothing here is deployed. The kit "Check again" fix reaches buyers with the next HQ site deploy.
