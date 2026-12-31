# One-time setup only Akhil can do (accounts and keys are his, CLAUDE.md rule 1)

Each step makes one more brand channel start posting on its own. Do them in this order; skip any. Use the **business email
aakhiil51458@gmail.com** for brand accounts. Never paste a token or password in chat: it goes only into GitHub secrets
(laptop: github.com/Akhilkanigicharla/kalpa-labs → Settings → Secrets and variables → Actions → New repository secret).

| # | What | Where | Minutes | Unlocks |
|---|---|---|---|---|
| 1 | Telegram brand channel | Telegram app on the phone | 5 | Daily study-tip posts; first channel to go (channel @Kalplabs made 13 Dec) |
| 1b | ~~Second bot for approval cards~~ | not needed | 0 | Old webhook removed 13 Dec (your yes), so @Kalplabsbot's taps work |
| 2 | GitHub secret writer | Laptop, GitHub | 5 | Instagram and Threads keep working past 60 days |
| 3 | Meta: Facebook Page + Threads now, Instagram after PR 287 | Laptop | 60–90 | The 12:30 post on three channels |
| 4 | Bluesky | Laptop | 10 | The Mon/Wed/Fri evening tip |
| 5 | Netlify sign-up reader | Laptop | 5 | Every website sign-up reaches you as a card |
| 6 | WhatsApp Business number | Laptop + a spare SIM | 60 + Meta review | Agents reply to sign-ups after your tap (paid per message) |
| 7 | YouTube @KalpaLabs upload key | Laptop | 30–45 | Shorts, once videos are made automatically |
| 8 | LinkedIn page API request (optional) | Laptop | 20 + weeks of review | LinkedIn page posts, if LinkedIn approves |
| 9 | Mastodon (A544) | Laptop | 10 | The 12:30 post and the Mon/Wed/Fri tip on Mastodon |
| 10 | Discord server (A544) | Laptop or phone + laptop for the secret | 10 | The 12:30 post in the Kalpa Labs Discord |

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
Corrected 24 Dec 2026 against Meta's own pages (sources and the long version: `guides/channel-setup-2026-12-24.md` in
the project folder). Two things changed since 13 Dec: new apps can't use "Instagram API (Instagram Login)" any more, and
Threads has no "generate token" button. Instagram needs the code change in PR 287 merged first; Facebook Page and Threads
can be done now. Steps marked 👁 put something on a public page: type only what is written there, never a home address or a
personal phone number.

**Before you start:** secret writer (§2) set, so the Threads token keeps itself alive.

Facebook Page (about 20 min)
1. 👁 facebook.com → **Pages** → **Create** → name **Kalpa Labs**, category Education. Leave the address, phone and
   hours empty. Facebook's "Page transparency" box may show the country of the people who run the Page (India); it does not
   show your name.
2. developers.facebook.com → **My Apps** → **Create app** → name `Kalpa Marketing` → use case **Manage everything on your
   Page** → add `pages_manage_posts`, `pages_read_engagement`, `pages_show_list`.
3. developers.facebook.com/tools/explorer → pick the app → **Get Page Access Token** → tick the three permissions → choose
   the Kalpa Labs Page.
4. Access Token Debugger → **Extend Access Token** → back in the Explorer call `GET /me/accounts` with the extended token →
   copy the Kalpa Labs `access_token` (a Page token made this way has no expiry date) → secret **FB_PAGE_TOKEN**; its `id` →
   secret **FB_PAGE_ID**.
5. 👁 App settings → **Basic**: Display Name `Kalpa Marketing`, Contact Email **aakhiil51458@gmail.com** (shown to people who
   use the app, so never a personal email), Privacy Policy URL `https://kalpalabs.dpdns.org/privacy`, Terms of Service URL
   `https://kalpalabs.dpdns.org/terms`, Category, App Icon (1024×1024, the Kalpa leaf), App Purpose → Save → switch **App
   Mode** to **Live**. Meta lists all of these as required for Live; in Development mode posts are seen only by app roles.
6. Check the first post from a phone that is not signed in.

Threads (about 30 min)
7. 👁 Threads app → sign in with the **Kalpa Labs Instagram** account → create the profile (brand name and logo only).
8. Same Meta app → add use case **Access the Threads API** (if it is greyed out next to the Page use case, make a second app
   `Kalpa Threads` with only this use case) → add `threads_content_publish`.
9. Threads use case → Settings: redirect URI `https://kalpalabs.dpdns.org/`, Deauthorize and Data Deletion URLs
   `https://kalpalabs.dpdns.org/privacy` → Save → copy the **Threads app ID** and **Threads app secret**.
10. App roles → **Add People** → **Threads Tester** → the Kalpa Labs Threads profile. On threads.com (signed in as Kalpa Labs)
    → Settings → Account → Website permissions → Invites → **Accept**.
11. Browser, signed in as Kalpa Labs, open (put the app ID in):
    `https://threads.com/oauth/authorize?client_id=THREADS_APP_ID&redirect_uri=https://kalpalabs.dpdns.org/&scope=threads_basic,threads_content_publish&response_type=code`
    → Allow → the site opens with `?code=...` in the address bar → copy the code (drop a trailing `#_`). It works once, for an hour.
12. Laptop terminal (the secret stays on the laptop):
    `curl -X POST https://graph.threads.com/oauth/access_token -F client_id=THREADS_APP_ID -F client_secret=THREADS_APP_SECRET -F grant_type=authorization_code -F redirect_uri=https://kalpalabs.dpdns.org/ -F code=CODE`
    then
    `curl "https://graph.threads.com/access_token?grant_type=th_exchange_token&client_secret=THREADS_APP_SECRET&access_token=SHORT_TOKEN"`
13. Secrets **THREADS_ACCESS_TOKEN** (the second, long-lived token) and **THREADS_USER_ID** (`user_id` from the first answer).
    The Monday job refreshes it, so it never reaches its 60 days.

Instagram (about 30 min, after PR 287 is merged)
14. 👁 Instagram: create the **Kalpa Labs** account with the business email → Settings → Account type → **Professional**.
    Leave contact options and address off the profile.
15. business.facebook.com → create a free **business portfolio** "Kalpa Labs" (not public; no verification needed for
    posting to our own account) → make it the owner of the `Kalpa Marketing` app.
16. App → add use case **Manage messaging & content on Instagram** → Customize → **API setup with Unified login** → Create
    new configuration → keep the default permissions → redirect URL `https://kalpalabs.dpdns.org/` → Save. Write down the
    token expiry the configuration preview shows and tell Claude.
17. Same page → **Generate access tokens** → add the Kalpa Labs Instagram account → on instagram.com (signed in as Kalpa
    Labs) → Settings → Website permissions → Apps and websites → **Tester Invites** → Accept.
18. **Generate token** → copy it at once (shown only once) → secret **IG_ACCESS_TOKEN**. The account number in the table →
    secret **IG_USER_ID** (or run `python3 00-hq/marketing/autopilot/ig_login.py --whoami` with the token set).
19. Check the first post from a phone that is not signed in.

No App Review is needed to post to our own Page, Threads and Instagram (Standard Access, checked 24 Dec 2026). Meta's
screens change often: if a button has another name, tell Claude what you see.

## 4. Bluesky (laptop, 10 min)
1. 👁 bsky.app → **Create account** with the business email (the email is not shown; the handle and profile are) → handle e.g. `kalpalabs.bsky.social`.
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
1. 👁 youtube.com, signed in with the **business Google account** → create the channel **@KalpaLabs** as a brand channel
   (not under your own name). In the channel's About page add only the site link; leave location and the "business
   enquiries" email empty, or use the business email.
2. console.cloud.google.com (same account) → new project `kalpa-youtube` → enable **YouTube Data API v3**.
3. OAuth consent screen → **External** → app name, support email **aakhiil51458@gmail.com** → scope
   `https://www.googleapis.com/auth/youtube.upload` → **Publish app** ("In production"; left in Testing, the key dies every 7 days).
4. Credentials → OAuth client → **Web application** → Authorised redirect URI `https://developers.google.com/oauthplayground`.
5. developers.google.com/oauthplayground → gear → tick **Use your own OAuth credentials** → paste the client ID and secret →
   scope `https://www.googleapis.com/auth/youtube.upload` → Authorize → sign in, pick @KalpaLabs → Advanced → continue →
   **Exchange authorization code for tokens** → copy the refresh token.
6. Secret **YT_OAUTH_JSON** = `{"client_id": "...", "client_secret": "...", "refresh_token": "..."}`.
Nothing posts until the Shorts maker is merged (sample made 24 Dec, `marketing/shorts/` in the project folder). Custom
thumbnails need a phone check on the channel; that number is not shown publicly.

## 8. LinkedIn company page (optional)
linkedin.com/developers → Create app for the Kalpa Labs page → request **Community Management API**. LinkedIn gives it only to
registered organisations (Udyam may count; unverified) and review takes weeks. Until it is approved, LinkedIn stays off.

## 9. Mastodon (laptop, 10 min, free, no review)
0. Pick the server first: mastodon.social's rule 6 says "Accounts may not solely post AI-generated content", and our
   posts are drafted by the agents. Use a server whose rules allow AI-assisted posts, or decide that your tap makes each
   post reviewed by a person. Without that choice the account can be suspended.
1. 👁 The chosen server → **Create account** with the business email (handle e.g. `@kalpalabs`) → confirm the email.
2. Preferences → **Development** → **New application** → name `kalpa-agents` → tick only **write:statuses** (untick the rest) → Submit.
3. Open the new application → copy **Your access token**.
4. Secrets **MASTODON_BASE_URL** = the server's address with nothing after it, e.g. `https://mastodon.social` and **MASTODON_TOKEN** = the token.
Posts are public, 500 characters; longer posts get a cut that you see on the approval card first.

## 10. Discord server (10 min, free, no review)
1. 👁 Use a **Kalpa Labs** Discord account made with the business email, not your own: the server owner's name is shown to
   every member. Discord → **+** (Add a Server) → **Create My Own** → **For a club or community** → name **Kalpa Labs**.
2. Make a text channel `announcements` → ⚙ Edit Channel → **Integrations** → **Webhooks** → **New Webhook** → name `Kalpa agents` → **Copy Webhook URL**.
3. Laptop: secret **DISCORD_WEBHOOK_URL** = that address (it is a password: never paste it in chat).
The agents switch mentions off, so a post can never ping @everyone.
