# Research B: free official posting channels for brand accounts (Kalpa Labs)

Researched 13 Dec 2026. Read-only web research. Nothing was signed up for, logged in to or posted.
"Fetched" means fetched in this session. Some fetch results were served from a cache dated 26 Oct to 13 Dec 2026, as noted.
Facts marked **unverified** come from only one source, or the official page did not show them.

## Summary table

| # | Channel | Free official API post for a brand account? | Token / auth | Key limits (numbers) | Owner setup (honest estimate) | Verdict |
|---|---|---|---|---|---|---|
| 1 | Telegram channel (bot as admin) | **Yes, free** | Bot token from @BotFather. It doesn't expire unless revoked | About 20 msgs/min to one group, 1 msg/s per chat, about 30 msgs/s overall. Updates are kept 24 h. callback_data 1-64 bytes | 10-15 min | **Best channel and approval loop. Use first** |
| 2 | X (Twitter) | **No free tier for new developers.** Pay per use | OAuth 1.0a user context or OAuth 2.0 | $0.015 per post, $0.20 per post with a URL. Reads $0.005 | 20 min plus a payment card | Skip (not free). Human-post drafts only |
| 3 | LinkedIn company page | **Limited.** Needs Community Management API approval | Access token 60 days. Programmatic refresh token 365 days, approved partners only | Development tier: 500 calls per app per 24 h, 100 per member | 60-90 min of forms, plus 1-4 weeks of review. Rejection is possible | Apply only once the company is registered with a verified Page. Draft-only until then |
| 4 | Threads | **Yes, free** for your own account (tester role, no App Review) | Short-lived token 1 h, long-lived 60 days. Refresh when the token is 24 h or older, before it expires | 250 API posts and 1,000 replies per rolling 24 h. 500-character text | 30-45 min (Meta app plus tester invite) | Good. Needs a token-refresh job at least every ~50 days |
| 5 | Bluesky | **Yes, free** | Handle plus app password, then createSession, which returns a JWT | 5,000 points/h and 35,000/day (create = 3 points). createSession 30 per 5 min and 300/day. 3,000 requests per 5 min per IP. 300 graphemes | 5-10 min | Easy. Use it, but the audience fit for India is small |
| 6 | Email newsletter | **Brevo free: yes** | API key (needs a verified sending domain) | 300 emails/day, 100,000 contacts, "Sent with Brevo" footer | 30-60 min (account plus DNS records for the domain) | **Pick Brevo** |
| 7 | Reddit / Quora / ShareChat / Moj | Reddit: API needs approval and an app label. Quora, ShareChat and Moj: no public posting API | n/a | Reddit bans repetitive automated or cross-posted content | n/a | **Human-posted drafts only** |
| 8 | Self-hosted schedulers | Postiz (AGPL-3.0, about 43.6k stars), Mixpost Lite (MIT, about 3.9k stars), n8n nodes | Each still needs every platform's own developer app | Same limits as each platform | 1-3 h to self-host | Optional. Not needed if the GitHub Actions scripts call the APIs directly |

---

## 1. Telegram Bot API (channel posting plus Approve buttons)
1. **Free official API:** yes. The bot must be added as an admin of the channel with the post-messages right.
2. **Requirements and tokens:** a bot token from @BotFather that doesn't expire unless revoked (token lifetime is from common knowledge; the official text was not quoted, so **unverified**). Bot API latest version: **10.3, dated 24 Aug 2026** (Recent changes section).
3. **Limits:**
   - getUpdates: incoming updates "will not be kept longer than 24 hours". So the scheduled poller must run at least once a day, ideally every 5-15 min.
   - getUpdates: "This method will not work if an outgoing webhook is set up". The error is 409 Conflict. Fix it with `deleteWebhook`.
   - FAQ: avoid more than 1 msg/s in a single chat. In a group, no more than **20 messages per minute**. About **30 messages/s** overall unless paid broadcasts are on (1,000/s, at 0.1 Stars each beyond 30/s, and only with 100,000 Stars and 100,000 MAU).
   - `callback_data` is "1-64 bytes", so put a short post ID in the button, not the text.
4. **Setup:** create the brand bot in @BotFather (3 min). Create the brand channel (3 min). Add the bot as admin (2 min). Message the bot once from the founder's own Telegram so it can DM him the Approve/Reject card (1 min). Store the token as a GitHub secret (3 min). **About 10-15 min.**
5. **Gotchas:**
   - Send the approval card to the founder's private chat with the bot, not into the public channel.
   - If any n8n Telegram Trigger node is set on the same bot, n8n registers a webhook and getUpdates breaks. Use separate bots for n8n and GitHub Actions.
   - The GitHub Actions cron is best effort (it can be delayed), so expect a few minutes' lag after tapping Approve.
   - Call answerCallbackQuery so the button stops spinning. That method's text was not in the fetched part of the page, so the exact wording is **unverified**.
- Official: https://core.telegram.org/bots/api (getUpdates, setWebhook, Recent changes) · https://core.telegram.org/bots/faq (limits) · https://core.telegram.org/bots/api/types/inlinekeyboardbutton.md (64 bytes)
- Second source (webhook conflict and deleteWebhook): https://community.latenode.com/t/switching-from-webhook-to-getupdates-in-telegram-bot-api/9806 · python-telegram-bot docs also list 1-64 bytes: https://docs.python-telegram-bot.org/en/v22.2/telegram.inlinekeyboardbutton.html (listed in search, not fetched)

## 2. X (Twitter) API
1. **Free:** **no** for new developers. The official pricing page describes only "pay-per-usage pricing with no subscriptions" and does not mention a Free tier.
2. **Prices (official page, Dec 2026):**

   | Item | Price |
   |---|---|
   | Create post (POST /2/tweets) | **$0.015** per request |
   | Post containing a URL | **$0.200** per request |
   | "Summoned" post | $0.010 |
   | Post read | $0.005 |
   | Owned reads | $0.001 |

   Pay-per-use plans are capped at 3M post reads per month. Prices are "subject to change". New users can earn $20 in credits after saving a card and making a first purchase. A spending cap can be set.
3. **Limits:** there are no monthly post caps in pay-per-use (TechCrunch). Per-endpoint rate limits still apply.
4. **Setup:** developer account, project and app, OAuth keys, then add a card and buy credits. About 20-30 min, and it **needs a payment card**, which breaks the "free only" rule.
5. **Gotchas:**
   - Each post with a link costs about 13 times a plain post, so put links in a reply or the bio.
   - Postproxy (12 Mar 2026) says the free tier is closed to new developers, except approved "public utility" apps case by case. The old free tier allowed about 500 posts/month.
   - Legacy Basic was $200/mo and Pro $5,000/mo (TechCrunch, 21 Oct 2025).
   - **Recommendation:** write X drafts for the founder to paste, or skip X.
- Official: https://docs.x.com/x-api/getting-started/pricing
- Second sources: https://postproxy.dev/blog/x-api-pricing-2026 · https://techcrunch.com/2025/10/21/x-is-testing-a-pay-per-use-pricing-model-for-its-api

## 3. LinkedIn company page
1. **Free:** the API is free, but posting as a Page needs `w_organization_social` through the **Community Management API**. That API is "only available to registered legal organizations for commercial use cases only".
   - "Share on LinkedIn" (`w_member_social`) posts as a person, so it is not wanted here.
   - n8n's docs confirm that posting as an organization needs the Community Management App Review.
2. **Requirements:**
   - business email (personal emails "will not pass the vetting process")
   - legal name, registered address, website and privacy policy
   - a super admin of the company Page must verify the app
   - no "Linked"/"In" in the app name
   - If rejected, you cannot re-apply with the same app; you need a new app.
   - Tokens: access token 60 days. Programmatic refresh token 365 days, only "for all approved Marketing Developer Platform (MDP) partners" (doc updated 2025-05-31). Once the refresh token expires, the admin must re-authorize.
3. **Limits:**
   - Development tier: **500 API calls per app per 24 h, and 100 per member per 24 h**. No BATCH_GET.
   - The integration must be completed and upgraded within 12 months.
   - Standard tier needs a screencast, test credentials and a review, and LinkedIn "might not upgrade" an applicant who meets the minimum requirements.
4. **Setup:**
   - Register the legal entity first.
   - Company Page (15 min), developer app (10 min), access form (20-30 min).
   - Page admin verification (5 min).
   - Review commonly takes **1-4 weeks** (Singh, Oct 2026; **unverified** by LinkedIn).
   - Development tier alone is enough for a few posts a day.
5. **Gotchas:**
   - Realistic only if Kalpa Labs is a registered legal entity with a business-domain email.
   - A sole proprietor posting only to its own Page is not explicitly addressed. **Unverified** whether it gets approved.
   - Keep LinkedIn as human-posted drafts until approved.
- Official: https://learn.microsoft.com/en-us/linkedin/marketing/community-management-app-review · https://learn.microsoft.com/linkedin/marketing/increasing-access · https://learn.microsoft.com/en-us/linkedin/shared/authentication/programmatic-refresh-tokens · https://developer.linkedin.com/product-catalog/marketing/community-management-api
- Second sources: https://singhamandeep.com/linkedin-community-management-api-access/ (modified 23 Oct 2026) · https://docs.n8n.io/integrations/builtin/credentials/linkedin

## 4. Threads API
1. **Free:** yes.
2. **Requirements:**
   - A Meta app created with the Threads use case. It uses the Threads app ID and secret, not the Facebook ones.
   - The brand Threads profile is invited as a Threads Tester and accepts the invite in its settings.
   - Permissions: `threads_basic` plus `threads_content_publish`.
   - App Review is needed only when users without a role on the app grant permissions, so not for our own brand account (Socialync confirms).
   - Media must be at a public URL when publishing.
   - Tokens: short-lived 1 h, long-lived **60 days**. Refresh when the token is at least 24 h old and not expired. An expired long-lived token "can no longer be refreshed".
   - Grants from public profiles last 90 days and are extended by refresh. Grants from private profiles can't be extended.
3. **Limits:** **250 API-published posts per 24 h moving window** (a carousel counts as 1). **1,000 replies per 24 h.** Text up to 500 characters.
4. **Setup:**
   - Brand Instagram/Threads profile (10 min).
   - Meta developer app (15 min).
   - Tester invite and accept (5 min).
   - Generate the token once and exchange it for a long-lived one (10 min).
   - **About 30-45 min.**
5. **Gotchas:**
   - Add a monthly GitHub Actions job that refreshes the token and stores it. Writing a GitHub secret from Actions needs a PAT, so an alternative is a reminder to the founder every 50 days.
   - Keep the profile public.
- Official: https://developers.facebook.com/docs/threads/overview · https://developers.facebook.com/docs/threads/get-started/long-lived-tokens/ · https://developers.facebook.com/documentation/threads/get-started (no last-updated date shown)
- Second source: https://www.socialync.io/blog/threads-api-posting-guide-2026 (27 Nov 2026)

## 5. Bluesky (AT Protocol)
1. **Free:** yes.
2. **Requirements:**
   - Brand handle plus an **app password**, from Settings > Advanced > App Passwords (Bluesky's own FAQ).
   - `com.atproto.server.createSession` returns an access JWT.
   - `com.atproto.repo.createRecord` with collection `app.bsky.feed.post` and the fields `text` and `createdAt`.
   - Links need "facets" (byte ranges). Bare URLs are not auto-linked.
3. **Limits:**

   | Limit | Number |
   |---|---|
   | Writes | **5,000 points/h and 35,000/day** per account |
   | Cost per write | CREATE 3, UPDATE 2, DELETE 1 points |
   | createSession | 30 per 5 min and 300/day |
   | All requests | 3,000 per 5 min per IP |
   | Post length | 300 graphemes (Socialync; the official lexicon fetch failed, so the official figure is **unverified**) |

4. **Setup:** create the account (5 min) and the app password (2 min), then save both as GitHub secrets. **About 5-10 min.**
5. **Gotchas:**
   - Reuse the session rather than logging in every run.
   - Python's stdlib `len()` counts code points, not graphemes, so keep posts under about 280 characters to be safe.
   - Small Indian audience.
- Official: https://bsky.network/docs/rate-limits (docs.bsky.app redirects there; no date shown) · https://bsky.network/docs/bluesky-api/creating-a-post · https://bsky.social/about/blog/5-19-2023-user-faq
- Second source: https://www.socialync.io/blog/bluesky-api-posting-guide-2026 (27 Nov 2026)

## 6. Free email newsletter with an HTTP API

| Provider | Free subscribers / contacts | Free sends | API on free | Branding on free |
|---|---|---|---|---|
| **Brevo** | 100,000 contacts | **300/day** (campaign plus transactional). Up to 1,000 more are held in a retry queue | **Yes.** "APIs are available on all plans". Full API, webhooks. 1,000 requests/s | "Sent with Brevo" footer, which can't be removed on free |
| MailerLite | **250** active subscribers (cut from 500 on 16 Jun 2026) | 2,500/month | "On Free, API and MCP access is limited and doesn't include sending" | MailerLite logo stays |
| Buttondown | 100 subscribers | Assumes ≤1 email/day | **Unverified** whether the API is included on free | Branding removal ("white-labeling") starts at $79/mo |

- **Pick: Brevo.** It is the only one of the three that sends through its API on the free plan, and it has the biggest free volume.
- Setup: account, verify the sending domain with DNS records (SPF/DKIM), then create an API key. About 30-60 min, mostly DNS.
- Gotchas:
  - 300/day means a list over 300 needs batching across days.
  - Marketing automation is capped at 2,000 contacts on free.
  - The dev.to review says "unlimited contacts", but the official help and pricing pages say 100,000. Trust the official pages.
- **India rules:**
  - No standalone Indian anti-spam email law (requiring an unsubscribe link) was found. TRAI rules cover calls and SMS, not email (Khaitan & Co).
  - The **DPDP Act 2023 plus the DPDP Rules 2025** (notified Nov 2025, with an 18-month phased rollout per the PIB backgrounder) require:
    - clear opt-in consent with a separate notice that states the purpose
    - withdrawal of consent at any time
    - erasing the data after withdrawal
  - The exact phase dates are **unverified**.
  - So: double opt-in signup, an unsubscribe link in every mail (Brevo adds one), a privacy notice, and deletion on unsubscribe. Gmail and Yahoo bulk-sender rules also expect one-click unsubscribe (common knowledge, **unverified** here).
- Official: https://help.brevo.com/hc/en-us/articles/208580669 (no date) · https://www.brevo.com/pricing/see-all-features/ · https://www.brevo.com/features/email-api/ · https://www.mailerlite.com/help/free-plan-update-faq (edited 2 Jul 2026) · https://www.mailerlite.com/pricing.md · https://buttondown.com/pricing?plan=free · https://buttondown.com/llms.txt · https://pib.gov.in/PressReleasePage.aspx?PRID=2190655
- Second sources: https://dev.to/techsifted/brevo-pricing-2026-every-plan-explained-with-the-hidden-costs-4oe3 (table labelled Aug 2026) · https://compass.khaitanco.com/impact-of-the-digital-personal-data-protection-act-on-marketing-communications (25 Jan 2024)

## 7. Reddit, Quora, ShareChat, Moj
- **Reddit:**
  - Responsible Builder Policy (updated **05 Oct 2026**): "You must request access and get explicit approval before accessing any Reddit data through our API". Self-service keys closed on 11 Nov 2025.
  - Bots must register for an **App profile label**, in place since 31 Mar 2026 (third-party summary).
  - "Apps must not engage in spamming activity through automated posts... including posting identical or substantially similar content across subreddits."
  - The well-known "10% / 90-10" self-promotion guideline appears in old reddiquette and third-party guides. Reddit's current official help page on it was **not found or fetched, so it is unverified as current official policy**.
  - Each subreddit's own rules apply.
  - **Decision:** human-posted drafts only, from a brand-labelled account, with real participation.
- **Quora:** no official public posting API found. Only scrapers and unofficial libraries show up in results. **Unverified (no official statement found)**. Human-posted drafts only.
- **ShareChat / Moj:** API Evangelist says ShareChat "publishes no public developer program, API documentation, or programmatic API surface". Nothing was found for Moj. No ShareChat source was found to confirm this. Human-posted only.
- Sources: https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy · https://www.redditapis.com/blogs/reddit-bot-rules-2026 (third party) · https://providers.apievangelist.com/providers/sharechat/ · https://www.apitracker.io/a/quora/developers

## 8. Open-source schedulers, self-hosted and free
- **Postiz** (gitroomhq/postiz-app):
  - **AGPL-3.0**, about **43.6k stars** (GitHub page, cache 11 Dec 2026).
  - Channels: Instagram, YouTube, Dribbble, LinkedIn, Reddit, TikTok, Facebook, Pinterest, Threads, X, Slack, Discord, Mastodon, Bluesky.
  - Self-hosted means you create your own developer app on each platform and pass its approvals (the X and LinkedIn problems above remain).
  - It also needs a server running all the time (Docker plus Postgres plus Redis). That does **not** fit GitHub Actions; it would need a free VM.
- **Mixpost Lite** (inovector/mixpost):
  - **MIT**, about **3.9k stars**.
  - The list of Lite networks was not shown on the GitHub page (**unverified**; docs at docs.mixpost.app/lite/).
  - It is a Laravel/PHP app that needs a server.
- **n8n built-in nodes:**
  - Telegram (send, and "Send and Wait for Response" with Approve buttons)
  - LinkedIn (Post > Create as Person or Organization; Organization needs the Community Management review)
  - X (Twitter, needs paid X API credits)
  - Facebook Graph API node
  - n8n's own licence is the Sustainable Use License (from memory; **unverified** this session because `gh` access was blocked).
- **Licence rule:** AGPL tools like Postiz are fine to run unchanged as a separate internal tool. Don't copy their code into anything sold. MIT (Mixpost Lite) can be reused with attribution.
- **Recommendation:** for 3-4 channels, plain Python stdlib scripts in GitHub Actions calling the official APIs are simpler than hosting Postiz.
- Sources: https://github.com/gitroomhq/postiz-app · https://raw.githubusercontent.com/gitroomhq/postiz-app/HEAD/README.md · https://github.com/inovector/mixpost · https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.linkedin · https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.telegram/message-operations/ · https://docs.n8n.io/integrations/builtin/credentials/twitter

## What this means for the auto-publish plan
- **Auto-post after Approve (free today):** Telegram channel, Threads, Bluesky, Brevo newsletter.
- **Pending approval:** LinkedIn Page (Community Management API, registered entity needed).
- **Paid, so skip:** X.
- **Human-posted drafts only:** Reddit, Quora, ShareChat, Moj.
- Not covered here: Facebook Page and Instagram via the Graph API (likely in research file A).
