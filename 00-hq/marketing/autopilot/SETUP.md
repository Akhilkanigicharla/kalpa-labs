# One-time setup only Akhil can do (accounts and keys are his, CLAUDE.md rule 1)

Each step makes one more brand channel start posting on its own. Do them in this order; skip any. Use the **business email
aakhiil51458@gmail.com** for brand accounts. Never paste a token or password in chat: it goes only into GitHub secrets
(laptop: github.com/Akhilkanigicharla/kalpa-labs → Settings → Secrets and variables → Actions → New repository secret).

| # | What | Where | Minutes | Unlocks |
|---|---|---|---|---|
| 1 | Telegram brand channel | Telegram app on the phone | 5 | Daily study-tip posts; first channel to go (channel @Kalplabs made 13 Dec) |
| 1b | ~~Second bot for approval cards~~ | not needed | 0 | Old webhook removed 13 Dec (your yes), so @Kalplabsbot's taps work |
| 2 | GitHub secret writer | Laptop, GitHub | 5 | Instagram and Threads keep working past 60 days |
| 3 | Meta: Instagram + Facebook Page + Threads | Laptop | 60–90 | The 12:30 post on three channels |
| 4 | Bluesky | Laptop | 10 | The Mon/Wed/Fri evening tip |
| 5 | Netlify sign-up reader | Laptop | 5 | Every website sign-up reaches you as a card |
| 6 | WhatsApp Business number | Laptop + a spare SIM | 60 + Meta review | Agents reply to sign-ups after your tap (paid per message) |
| 7 | YouTube @KalpaLabs upload key | Laptop | 30–45 | Shorts, once videos are made automatically |
| 8 | LinkedIn page API request (optional) | Laptop | 20 + weeks of review | LinkedIn page posts, if LinkedIn approves |
| 9 | Mastodon (A529) | Laptop | 10 | The 12:30 post and the Mon/Wed/Fri tip on Mastodon |
| 10 | Discord server (A529) | Laptop or phone + laptop for the secret | 10 | The 12:30 post in the Kalpa Labs Discord |

## 1. Telegram brand channel (phone, 5 min)
1. Telegram → pencil icon → **New Channel** → name **Kalpa Labs** → **Public**, link e.g. `t.me/kalpalabs_hq` (any free name).
2. Channel → **Administrators** → **Add Admin** → search **@Kalplabsbot** → keep **Post messages** on → Save.
3. The agents check that @Kalplabsbot is admin there and use it; nothing to tap.
Not the Telugu Deals channel: that one has its own poster.

## 1b. Second bot for approval cards (not needed since 13 Dec 2026)
On Akhil's yes the agents removed @Kalplabsbot's webhook to the dead n8n Cloud (`autopilot.py unhook`), so taps on its cards now reach them. Keep these steps only in case another service ever puts a webhook on @Kalplabsbot again.

@Kalplabsbot already has a webhook on it (Telegram answered "409 Conflict" when GitHub asked for its messages on 13 Dec), so
your taps on its cards would never reach the agents. It keeps posting to the channel; the cards come from a second bot.
1. Telegram → **@BotFather** → `/newbot` → name **Kalpa Marketing** → username e.g. `KalpaMarketingBot` → copy the token.
2. Open the new bot and send `/start` (a bot can only message you after that).
3. Laptop: save the token as secret **MARKETING_BOT_TOKEN**. Don't add this bot to any channel or to n8n.

## 2. GitHub secret writer (laptop, 5 min)
1. github.com → your photo → **Settings** → **Developer settings** → **Fine-grained tokens** → **Generate new token**.
2. Name `kalpa-secrets-writer`, expiry 1 year, **Only select repositories** → `kalpa-labs`.
3. Repository permissions → **Secrets: Read and write** (nothing else) → Generate → copy.
4. Save it as secret **GH_SECRETS_TOKEN**.

## 3. Meta: Instagram, Facebook Page, Threads (laptop, 60–90 min)
1. Instagram app: create the **Kalpa Labs** account (not your personal one) → Settings → **Account type** → switch to **Business** or **Creator**.
2. facebook.com → **Pages** → **Create** → **Kalpa Labs**.
3. developers.facebook.com → **My Apps** → **Create app** → name `Kalpa Marketing` → add the use cases **Instagram API (Instagram Login)**, **Threads API** and **Manage everything on your Page**.
4. In each use case → **Roles / Testers**: add the Kalpa Labs Instagram and Threads accounts; accept the invite from those accounts.
5. Instagram use case → **Generate token** for the Kalpa Labs account → save as **IG_ACCESS_TOKEN**; its user id as **IG_USER_ID**.
6. Threads use case → generate a long-lived token → **THREADS_ACCESS_TOKEN**; its user id → **THREADS_USER_ID**.
7. Graph API Explorer → your app → get a **Page** access token for Kalpa Labs (long-lived) → **FB_PAGE_TOKEN**; Page id → **FB_PAGE_ID**.
8. App settings → Basic → **Privacy policy URL** `https://kalpalabs.dpdns.org/privacy.html` → switch the app to **Live**.
Meta's screens change often; if a button has another name, tell Claude what you see and you'll get the next tap.
(Checked 13 Dec: no App Review is needed for posting to our own accounts. Unverified: whether Live mode asks for more than the privacy URL.)

## 4. Bluesky (laptop, 10 min)
1. bsky.app → **Create account** with the business email → handle e.g. `kalpalabs.bsky.social`.
2. Settings → **Privacy and security** → **App passwords** → **Add** → name `kalpa-agents` → copy.
3. Secrets **BSKY_HANDLE** (the handle) and **BSKY_APP_PASSWORD** (the app password, not your login password).

## 5. Netlify sign-up reader (laptop, 5 min)
1. app.netlify.com → your photo → **User settings** → **Applications** → **Personal access tokens** → **New access token** → name `kalpa-signups`, expiry 1 year → copy.
2. Secret **NETLIFY_AUTH_TOKEN**. If the site's id isn't `kalpa-labs.netlify.app`, add a **variable** NETLIFY_SITE_ID with the Site ID from Site configuration.

## 6. WhatsApp Business number (laptop + a SIM not on WhatsApp, about 60 min, then Meta's review)
The same number BotBhai needs (C02). Meta app → **WhatsApp** use case → add the number → verify by SMS → create a permanent token
for a system user → secrets **WA_ACCESS_TOKEN** and **WA_PHONE_ID**. Then say "submit the sign-up reply template": Claude
submits the template text in `autopilot.py` (`REPLY`) for Meta's approval. Each reply you approve is a paid business message
(about ₹0.86 at India's marketing rate per two third-party sources; Meta's own card unverified).

## 7. YouTube @KalpaLabs upload key (laptop, 30–45 min, later)
Google Cloud → new project → enable **YouTube Data API v3** → OAuth consent screen **External** → **Publish app** (In
production; left in Testing, the key dies every 7 days) → OAuth client (Web) → sign in once as the @KalpaLabs channel with the
`youtube.upload` scope (OAuth Playground) → secret **YT_OAUTH_JSON** = `{"client_id": "...", "client_secret": "...", "refresh_token": "..."}`.

## 8. LinkedIn company page (optional)
linkedin.com/developers → Create app for the Kalpa Labs page → request **Community Management API**. LinkedIn gives it only to
registered organisations (Udyam may count; unverified) and review takes weeks. Until it is approved, LinkedIn stays off.

## 9. Mastodon (laptop, 10 min, free, no review)
1. mastodon.social → **Create account** with the business email (handle e.g. `@kalpalabs`) → confirm the email.
2. Preferences → **Development** → **New application** → name `kalpa-agents` → tick only **write:statuses** (untick the rest) → Submit.
3. Open the new application → copy **Your access token**.
4. Secrets **MASTODON_BASE_URL** = `https://mastodon.social` (the server's address, nothing after it) and **MASTODON_TOKEN** = the token.
Posts are public, 500 characters; longer posts get a cut that you see on the approval card first.

## 10. Discord server (10 min, free, no review)
1. Discord → **+** (Add a Server) → **Create My Own** → **For a club or community** → name **Kalpa Labs**.
2. Make a text channel `announcements` → ⚙ Edit Channel → **Integrations** → **Webhooks** → **New Webhook** → name `Kalpa agents` → **Copy Webhook URL**.
3. Laptop: secret **DISCORD_WEBHOOK_URL** = that address (it is a password: never paste it in chat).
The agents switch mentions off, so a post can never ping @everyone.
