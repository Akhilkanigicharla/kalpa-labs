# Cuelinks: one-time setup for Telugu Deals (checked 13 Dec 2026)

Akhil's laptop steps. Nothing here is done by an agent: sign-up, terms and keys are his.

## The catch first
Cuelinks' own developer page (developers.cuelinks.com, pricing section, read 13 Dec 2026) says the free "Starter"
tier gets an API key with `read:campaigns` only. Making links by code needs `write:links`, which that page lists
under "Publisher Plus" ("Revenue-share · no platform fee", button "Talk to us"). The API docs
(developers.cuelinks.com/docs/authentication) say to pick `read:campaigns` + `write:links` and name no tier, and an
older Cuelinks help article says API tokens come by emailing support@cuelinks.com. So step 5 may need an email.
Until the key works, deals use EarnKaro app links, as on Monday 14 Dec.

## Steps
1. Open https://www.cuelinks.com/signup on the laptop. Choose "Continue with Google" (the Kalpa Labs Gmail) or email.
   The form asks: first and last name, mobile number, email, password (8+ characters with upper, lower, number,
   symbol), company name (optional: Kalpa Labs), and **Website or Social Media URL**: the Telugu Deals channel's
   public t.me link. The channel must be public (or at least have a public t.me link) for Cuelinks to review it.
   Pressing Sign Up accepts Cuelinks' terms: that is your decision.
2. Wait for the approval email. Cuelinks publishes no time ("within xx hours" on the page); one review from Dec 2024
   reported 1 to 2 weeks. Cuelinks can reject at its discretion (cuelinks.com/terms).
3. After approval: Account > My Channels > "+". Category **Telegram**, name "Kalpa Telugu Deals", URL the t.me link.
   Submit. The team reviews it and gives it a channel ID. If rejected, edit and resubmit.
4. Payout details (only needed before money is paid): PAN is required, otherwise 20.6% TDS is cut; bank account for
   payouts. Minimum payout ₹500, paid on working Fridays after you raise the invoice in the dashboard.
5. API key: Resource Center > API Key > "Create new key" (direct: https://www.cuelinks.com/api-key). Tick
   `read:campaigns`, `write:links` and `read:channels`. Scopes cannot be changed later; make a new key instead.
   If `write:links` is missing or greyed out, email support@cuelinks.com: "I run a Telugu deals Telegram channel
   (t.me link). Please enable the write:links API scope so I can convert product links for my posts."
   Copy the key once; treat it like a password; never paste it in chat.
6. GitHub (laptop): kalpa-labs > Settings > Secrets and variables > Actions.
   - Secrets tab > New repository secret: name `CUELINKS_API_KEY`, value the key.
   - Optional, same tab: `CUELINKS_CHANNEL_ID`, the number from step 3 (without it Cuelinks uses your default channel).
   - Variables tab > New repository variable: name `DEALS_LIVE`, value `go`. This is the live switch for posting.
7. Tell Claude "Cuelinks key saved". A full-day test run then checks that each link earns (`affiliated: true`) and
   opens the same product, before anything posts.

## If Cuelinks says no
- Channel rejected: edit and resubmit (Cuelinks help article "New feature: channels").
- Account rejected or `write:links` refused: keep using EarnKaro app links (about 2 minutes for 2 links). Cuelinks also
  has a free Telegram bot (CuelinksBot, per its 4 Mar 2026 blog) that converts a pasted link; we have not tested it.
- Store-level rules still apply: Myntra, Ajio and Nykaa forbid Telegram on Cuelinks, so the agent never makes their links.

Sources (read 13 Dec 2026): cuelinks.com/signup, cuelinks.com/terms, developers.cuelinks.com,
developers.cuelinks.com/docs/authentication, developers.cuelinks.com/docs/reference/links/convert,
developers.cuelinks.com/docs/reference/channels, cuelinks.zohodesk.com articles "new-feature-channels",
"how-do-i-get-my-access-tokens", "what-is-the-minimum-payment-criteria", TDS article; ca.trustpilot.com (approval time, third-party).
