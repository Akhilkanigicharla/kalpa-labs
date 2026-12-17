# Auto-posting to brand-owned accounts: what is free and official (research A)

Researched 13 Dec 2026. Read-only. Pages were read with WebFetch. Many came back as the tool's stored copy, so each one shows the date it was read where the tool gave one. Firecrawl had no credits today and was not used.
"Unverified" means I could not confirm it on the provider's own page.

## Summary table

| # | Channel | Free official API post to own brand account? | Main gate | Token life | Posting limit | Owner's one-time setup (honest estimate) |
|---|---|---|---|---|---|---|
| 1 | YouTube (Data API v3) | **Yes** | OAuth consent screen. Move it to "In production" or tokens die in 7 days. Since 2 Nov 2026, unverified projects can upload **public** videos | Access token 1 h. Refresh token: 7 days if the app is in "Testing"; otherwise lasts until unused for 6 months or revoked | 100 `videos.insert` calls a day per project (own bucket, 1 unit each); 10,000 units a day for everything else; `thumbnails.set` costs 50 units | 30-45 min |
| 2 | Instagram (Instagram Login) | **Yes** (Standard Access, no App Review for own account) | Professional (Business/Creator) account. **No Facebook Page needed** with Instagram Login | Long-lived token 60 days. Refresh it with `refresh_access_token` once it is 24 h old | Meta pages say 100 posts / 24 h, but the same page also says 50 (conflict). Plan for 25-50 | 30-60 min |
| 3 | Facebook Page (Graph API) | **Yes** (Standard Access, own Page) | App role plus CREATE_CONTENT task on the Page. **The app must be in Live mode**, or posts are seen only by app-role users | Long-lived Page token: **no expiry date** (until password change or role removal) | No posting cap is published | 30-45 min |
| 4 | WhatsApp Channel | **No official API** | None exists. Only unofficial "linked device" gateways (against ToS, risk of a ban) | n/a | n/a | Post by hand in the app |
| 4b | WhatsApp Business Platform (messages, not Channels) | Not free for marketing | Business verification and templates | n/a | India marketing ≈ ₹0.8631 per message from 1 Jan 2026 (third-party figure; Meta confirms the increase but I could not read its rate card) | 1-3 days |
| 5 | Google Business Profile | **No, not eligible** | Online-only businesses are explicitly ineligible. The API also needs a profile verified for 60+ days plus an access application | n/a | 0 QPM until approved | Not possible for an online-only brand |
| 6 | Pinterest API v5 | **Limited**. Trial pins are sandboxed and visible only to you | Business account, then Trial approval, then Standard upgrade with a video demo of the OAuth flow | Access token 30 days. Refresh token 60 days, rotates on every refresh | Trial: 300 writes a day and 1,000 calls a day per app. Standard: 100 writes per minute per user | 45-60 min plus 1-2+ weeks of waiting (unverified timeline) |

---

## 1. YouTube Data API v3

**Can it post free?** Yes.

**Quota**
- `videos.insert` costs **1 unit** and is charged to its **own bucket**. The default is **100 uploads a day** per project. The Bengali copy of the page also states 100 per minute.
- All other methods share **10,000 units a day**. `thumbnails.set` costs 50 units.
- History:
  - 4 Dec 2025: an upload cost about 1,600 units before and about 100 units after.
  - 1 Jun 2026: `videos.insert` and `search.list` each moved to their own quota bucket.
- Sources:
  - https://developers.google.com/youtube/v3/determine_quota_cost (updated 2026-12-03; read 12 Dec 2026)
  - https://developers.google.com/youtube/data/guides/quota_and_compliance_audits (updated 2026-11-23; read 13 Dec 2026): "default quota allocation of 100 search.list calls, 100 videos.insert calls, and 10,000 units per day combined for all other endpoints"
  - https://developers.google.com/youtube/v3/docs/videos/insert (updated 2026-12-03)

**July 2020 "private-only" rule: no longer applies**
- Official revision history entry for **2 Nov 2026**: "Videos uploaded through the videos.insert method from unverified API projects are no longer restricted to private viewing mode. This change reverses the policy announced on July 28, 2020…"
- If `status.privacyStatus` is not set, the video defaults to **public**. Creator account settings can still force some uploads to private.
- Sources: https://developers.google.com/youtube/v3/revision_history (read 12 Dec 2026); second: https://singhamandeep.com/youtube-api-key-vs-oauth-2-verification/

**Audit / more quota**
- Use the "YouTube API Services - Audit and Quota Extension Form": https://support.google.com/youtube/contact/yt_api_form
- An audit is needed only for quota above the default. 100 uploads a day is plenty for one brand, so no audit is needed.
- Google gives no timeline ("as soon as possible"). Third-party reports say weeks to months: https://adaptlypost.com/blog/youtube-api-quota-extension (updated 20 Oct 2026).
- Whether the audit is free: **unverified**. No fee is mentioned anywhere.

**Shorts**
- There is no separate endpoint. Upload with `videos.insert`.
- A square or vertical video **up to 3 minutes** is classified as a Short: https://support.google.com/youtube/answer/15424877 (read 13 Dec 2026)
- Second source: https://singhamandeep.com/youtube-shorts-api/ (modified 1 Dec 2026)
- The revision history (3 Nov 2026) says `thumbnails.set` now supports custom thumbnails for Shorts.

**OAuth token lifetime**
- If the consent screen is External and set to **"Testing"**, Google "is issued a refresh token expiring in 7 days". This does not apply to basic profile, email or openid scopes only, and YouTube upload is not one of those.
- Also: a token dies after 6 months unused; max 100 refresh tokens per Google account per client ID (oldest silently revoked).
- Sources: https://developers.google.com/identity/protocols/oauth2 (updated 2026-11-19); second: https://discuss.google.dev/t/oauth2-refresh-token-expiration-and-youtube-api-v3/160874
- **"In production" without verification**
  - What I confirmed: the refresh token does not get the 7-day expiry.
  - What I could not confirm today (**unverified**): the user sees an "unverified app" warning (click Advanced, then continue) and there is a cap of 100 users. That cap is fine for a single brand login. The singhamandeep page mentions the 100-user cap. Google's help page is https://support.google.com/cloud/answer/7454865, but I did not fetch it.

**Owner's one-time setup (about 30-45 min)**
1. Create a Brand Account channel (not the personal channel).
2. Create a Google Cloud project and enable the YouTube Data API v3.
3. Set up the OAuth consent screen as External and add the brand Google account as a user.
4. Click **"Publish app" to move it to "In production"**.
5. Create an OAuth client and sign in once with the brand account, granting the `youtube.upload` scope.
6. Store the refresh token as a GitHub secret.

**Gotchas**
- Leaving the app in Testing breaks posting every 7 days.
- The `youtube.upload` scope is "sensitive". Full Google verification is optional for your own use, but the warning screen appears.
- Uploads are resumable and multi-MB. This is doable with urllib, but test chunking.

## 2. Instagram content publishing

**Can it post free to your own account?** Yes.

**Account type and Page**
- Instagram API with Instagram Login "serves Instagram professional accounts **without requiring a linked Facebook Page**". This covers Business or Creator accounts.
- With Facebook Login, a Page token and a linked Page are required.
- Sources:
  - https://developers.secure.facebook.com/docs/instagram/platform/instagram-api/overview
  - https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login (updated 21 Jan 2025): "does not require a Facebook Page to be linked"

**App Review**
- Official table: "My app is only for a business I own or manage" means App Review is "Not required" (Standard Access).
- Advanced Access, which is needed for accounts you do not own, requires App Review. Business Verification is required for Advanced only.
- Sources:
  - https://developers.facebook.com/docs/instagram-platform/app-review
  - https://developers.facebook.com/docs/graph-api/overview/access-levels/ (read 26 Oct 2026)
- Standard Access works only for people who have a **role on the app**, so add the brand IG account as an Instagram tester or role.

**Permissions**
- Instagram Login: `instagram_business_basic` and `instagram_business_content_publish`.
- Facebook Login: `instagram_basic`, `instagram_content_publish` and `pages_read_engagement`.

**Posting limit: conflicting on Meta's own pages**
- The content-publishing guide says "Instagram accounts are limited to **100** API-published posts within a 24-hour moving period". It also says "Carousels count as a single post".
- The same page's carousel section says "**50** published posts within a 24-hour period".
- The `content_publishing_limit` reference says "currently 50".
- Ayrshare (third party) says 25.
- **Use the `GET /{ig-id}/content_publishing_limit` call at runtime**, and plan for ≤25 a day.
- Sources:
  - https://developers.facebook.com/docs/instagram-platform/content-publishing/
  - https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/content_publishing_limit
  - https://www.ayrshare.com/solutions/instagram-graph-api-error-9-the-25-post-daily-limit-how-to-fix-it/

**Tokens**
- Short-lived token 1 h, long-lived **60 days**. Refresh with `GET https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token`. The token must be at least 24 h old and not yet expired.
- "Tokens that have not been refreshed in 60 days will expire and can no longer be refreshed."
- Source: https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/business-login
- A weekly GitHub Actions cron that refreshes the token is enough.

**Media and formats**
- Reels are supported (`media_type=REELS`). So are Stories (`STORIES`) and carousels.
- Media "must be hosted on a publicly accessible server at the time of the attempt", because Meta fetches it. Images must be **JPEG only**.
- Not supported: shopping tags, filters, branded-content tags.
- If the account is linked to a Page that needs Page Publishing Authorization, that authorization must be finished first.

**Owner's one-time setup (about 30-60 min)**
1. Switch the brand IG account to Professional.
2. Create a Meta developer account and a Business-type app.
3. Add the Instagram product ("API setup with Instagram login").
4. Add the brand IG account as a tester and accept the invite in IG settings.
5. Generate a token once in the dashboard.
6. Put the token in a GitHub secret.

**Gotcha**
- I did **not** confirm whether IG posts made by an app in Development mode are publicly visible. On Facebook (below), Dev-mode posts are hidden from everyone without a role, so test with a logged-out phone. **Unverified for IG.**

## 3. Facebook Page posting (Graph API)

**Can it post free to your own Page?** Yes.

**Requirements**
- Page access token plus `pages_manage_posts`, `pages_read_engagement` and `pages_show_list`.
- The user must be able to do the **CREATE_CONTENT** task on the Page.
- Posts appear "in the voice of the Page".
- Scheduling: `scheduled_publish_time` must be 10 minutes to 75 days ahead.
- Sources:
  - https://developers.facebook.com/docs/graph-api/reference/page/feed (read 27 Oct 2026)
  - https://developers.facebook.com/docs/pages-api/getting-started (Graph v25.0)

**Access**
- Standard Access is auto-approved: "All Business, Consumer, and Gaming apps are automatically approved for Standard Access", but only for app users who have a **role on the app**. No App Review or Business Verification is needed: https://developers.facebook.com/docs/graph-api/overview/access-levels/

**Key gotcha: Development mode**
- "Any data generated while an app is in Development mode, such as test posts, can only be seen by role users… visible to non-role users once the app is switched to Live mode." So the app must be switched to **Live**.
- Source: https://developers.facebook.com/docs/development/build-and-test/app-modes
- Related symptom from a third party (no answer given): https://developers.secure.facebook.com/community/threads/1263690861487897
- Live mode needs at least a privacy-policy URL in the app settings. **Unverified**: the app-modes page does not list the requirements.

**Token lifetime**
- Long-lived user token: about 60 days.
- Long-lived **Page** token from `/{user-id}/accounts`: "do not have an expiration date". It can still be invalidated by a password change, role removal and so on.
- Source: https://developers.facebook.com/docs/facebook-login/guides/access-tokens/get-long-lived

**Limits**
- No posts-per-day cap is published for Page posting; general Graph rate limits apply. **Unverified** number.

**Setup (about 30-45 min)**
1. Create the brand Page.
2. Use the same Meta app as for Instagram and add the Pages use case.
3. Get a long-lived Page token with Graph API Explorer.
4. Add a privacy policy URL and switch the app to Live.
5. Save the token as a secret.

## 4. WhatsApp Channels and the WhatsApp Business Platform

**Channels**
- **No official Meta API exists to post to a WhatsApp Channel.**
- On the Meta developer forum, the question "WhatsApp Channel API" has no Meta answer: https://developers.secure.facebook.com/community/threads/839137344932813
- Whapi (a vendor that sells a workaround, updated 5 Aug 2026) says "Meta's official WABA completely lacks broadcast channel endpoints". It uses a **QR-linked-device web session**, which is unofficial: https://whapi.cloud/how-to-automate-whatsapp-channels-api
- Such gateways carry a ban risk. Treat a Channel as **post by hand** in the WhatsApp Business app.
- WhatsApp's own FAQ (https://faq.whatsapp.com/809740894165112) could not be fetched (robots).

**Business Platform pricing**
- Billing is per message (since 1 Jul 2025).
- Official page (updated 30 Sep 2026): https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing
- What is free:
  - Messages inside the **free entry point window** (up to 7 days after a click-to-WhatsApp ad or a Page CTA).
  - **1,000 free service messages a month per number** (from 1 Oct 2026).
- From 1 Oct 2026, utility messages sent inside the 24-hour window are **charged**.
- India marketing rate went **up on 1 Jan 2026**; India authentication-international went up on 1 Apr 2026.
- India must migrate to INR billing by 31 Dec 2026.
- **India rate in rupees** (Meta's rate-card CSV could not be read, so it is only confirmed by two third parties):
  - Marketing: **₹0.8631** a message (MSG91, 16 Dec 2025: https://msg91.com/guide/whatsapp-pricing-update-2026-and-save-with-msg91)
  - MyOperator (updated 8 Dec 2026: https://myoperator.com/blog/whatsapp-business-api-pricing-india-2026) gives marketing ₹0.8631, utility ₹0.115 and authentication ₹0.115.
  - AiSensy gives ₹1.09 and ₹0.145. This likely includes its own markup or GST: **unverified**.
  - GST (18%) is probably extra: **unverified**.
- Conclusion: marketing broadcasts are **never free**. That rules them out under a free-only budget, except for replies inside the free windows.

## 5. Google Business Profile

**Eligibility: no for an online-only business**
- "To qualify for a Business Profile, a business must make in-person contact with customers during its stated hours."
- The ineligible list includes "Brands, organizations, artists, and other **online-only businesses**".
- Sources: https://support.google.com/business/answer/13763036 (read 13 Dec 2026); second: https://www.brightlocal.com/blog/google-business-profile-new-guidelines-and-policies/ (18 Nov 2025)

**API**
- `accounts.locations.localPosts.create` exists (v4, not marked as deprecated; page updated 2026-04-15). It needs the `business.manage` scope: https://developers.google.com/my-business/reference/rest/v4/accounts.locations.localPosts/create
- Access requires all of the following:
  - a profile "verified and active for 60+ days"
  - a website listed on the profile
  - an application through the GBP API contact form ("Application for Basic API Access")
- "If your quota is 0 QPM… your project has not yet been approved."
- The FAQ says requests are reviewed within 14 days.
- Sources (both updated 2026-12-09): https://developers.google.cn/my-business/content/prereqs?hl=en ; https://developers.google.com/my-business/content/faq
- **Verdict:** not usable for an online-only Kalpa Labs brand. Creating a profile anyway would breach Google's guidelines.

## 6. Pinterest API v5

**Can it post free?** Limited until Standard access is granted.

**Trial access**
- "all Pins and Boards created with Trial access are **only visible to their creator** as Sandbox entities."
- Source: https://developers.pinterest.com/docs/key-concepts/access-tiers/ (read 13 Dec 2026); second: community thread https://community.pinterest.biz/t/stuck-in-trial-mode-pins-not-showing-publicly/44410 (Apr 2026)

**Standard access**
- Upgrade from My apps, then Upgrade, then upload a **video demo**: "If you are the only intended user… we will still require a video recording of the OAuth flow."
- There is no official timeline. Community reports say 5-10 business days to 2+ weeks: **unverified**.

**Setup requirements**
- A **business account** is required to create the app.
- Verify the email and accept the Developer Terms.
- Request Trial access, which is reviewed by Pinterest.
- Source: https://developers.pinterest.com/docs/getting-started/

**Rate limits** (https://developers.pinterest.com/docs/reference/rate-limits.md, read 12 Dec 2026)
- `org_write`, which covers creating pins:
  - Trial: 300 requests a day per app, and 1,000 requests a day overall.
  - Standard: 100 requests per minute per user per app.

**Tokens** (https://developers.pinterest.com/docs/getting-started/scopes/)
- Access token 30 days; "continuous refresh token (60-day expiration, refreshable indefinitely)".
- n8n community (19 Sep 2026) says each refresh **returns a new refresh token**. You must save it, or posting fails silently after about 2 months: https://community.n8n.io/t/heads-up-pinterest-v5-rotates-the-refresh-token-on-every-refresh-the-silent-2-month-failure/314974
- The scopes page also notes that the client-credentials grant needs 2FA on the app owner's account.

**Owner's setup (about 45-60 min of work, then 1-3 weeks of waiting)**
1. Create a Pinterest business account for the brand and turn on 2FA.
2. Create the developer app and request Trial access.
3. Do the OAuth flow once.
4. Screen-record the OAuth flow and a pin being created.
5. Submit the Standard upgrade.

## Cross-cutting notes
- Every token above can live in GitHub Actions secrets. Refresh jobs: IG weekly; Pinterest within 30 days (write back the new refresh token); YouTube none if "In production" and used every 6 months; FB Page none.
- Writing a rotated token back needs a GitHub token with `secrets:write`, or an external store. Plan for this.
- Instagram and Facebook (and Pinterest image URLs) need the media at a **public HTTPS URL** at post time. GitHub Pages or raw release assets work.
- Things I could not verify: the Google unverified-app 100-user cap; whether IG Dev-mode posts are publicly visible; the FB Live-mode checklist; Meta's own India rate card numbers; the YouTube audit timeline and fee; Pinterest review time.
