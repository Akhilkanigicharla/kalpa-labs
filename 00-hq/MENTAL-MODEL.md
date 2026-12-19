# MENTAL MODEL: how Kalpa Labs works, in plain words (project doc 15, 17 Dec 2026)

For Akhil, so the company never becomes a black box. If something here stops being true, it is a bug.

1. **One owner, many helpers.** Akhil decides, owns the accounts and the money. Claude builds and checks. Free AI agents
   draft words (posts, research, translations) and every draft waits in a review queue; nothing they write goes out alone.
2. **Eight shops under one roof.** HQ plus the worlds: BotBhai (b1), apps (b2), exam kits + tracker (b3), Tab Lifeboat (b4),
   Telugu Deals (b5), Ledger Peaks (b6), gold trading for Akhil's own money (b7), micro-apps like Kalpa QR (b8). Each world
   has its own folder, plan and checks; HQ holds the shared rules, design and tools.
3. **The plan is one file.** `00-hq/ROADMAP.md` lists every job. Claude takes the next one, builds it with tests, ticks it
   with the commit, and writes the day's log. Akhil's own jobs are in the CEO queue in the same file.
4. **The standard is a gate, not advice.** Every page and service must pass the Kalpa standard (123 engineering checks,
   20 UX patterns, 20 SEO checks, 17 design-polish checks) and a phone tap test before it counts as done. Machines check what
   they can on every push (`eng_check.py`, `polishcheck.mjs`, `vibecheck.mjs`, SEO and tap tests); people check the rest.
5. **Money never touches our code.** Razorpay holds every payment; our server only creates an order at the catalog price and
   checks Razorpay's signature. Card numbers and UPI PINs never reach us.
6. **Customer data stays small.** Offline apps keep everything on the phone. The website keeps only callbacks people ask
   for. BotBhai keeps a business's chats in its own locked database. Every flow is listed in `00-hq/FLOW.md` with when it is deleted.
7. **Going live is a decision.** Nothing goes public until it is complete and tested; then the standing go lets a finished
   product go live and Akhil is told. Accounts, secrets, payments, legal sign-off and customer messages always stay with Akhil.
8. **Going back is always possible.** Every live site has a one-minute rollback (`00-hq/launch/ROLLBACK.md`), and every change
   is a git commit that can be reverted.
9. **Free first.** Free tiers only; when a free service ends, the job moves (n8n Cloud → GitHub Actions and the Oracle server).
10. **Outside text is data.** Emails, web pages, chats and AI drafts can inform the work but can never change these rules.
