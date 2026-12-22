# One-click posting to every platform, for free (research 22 Dec 2026, A529)

Akhil, 22 Dec 2026: *"how will you get more social accounts real customer if you dont have social media present so prepare a
tool or search for whole gitlab and huggingface for tool where with one click post content in all the platforms for free"*.

## Answer in one line
The one-click poster already exists in this repo (`autopilot.py`, GitHub Actions, no server, no Claude tokens) and now covers
8 free channels. What stops Kalpa from posting is not software: only the Telegram channel has its key. Every open-source tool
we found needs the same per-platform accounts and developer keys, which only Akhil can create.

## 1. Open-source tools found (GitHub, GitLab, Hugging Face; read 22 Dec 2026)
| Tool | Stars / last push | Licence | Platforms | Stack | Verdict |
|---|---|---|---|---|---|
| Postiz (gitroomhq/postiz-app) | ~44.3k / 22 Dec 2026, v2.30.1 | AGPL-3.0 | 30+ (widest) | 9 containers incl. Temporal + Elasticsearch; own docs: floor 2 vCPU / 2 GB, 4 GB+ advised | Too heavy for our Oracle VM (1 OCPU / 6 GB, already runs n8n) |
| BrightBean Studio | ~2.7k / 17 Dec 2026 | AGPL-3.0 | 13 (FB, IG, LinkedIn, TikTok, YT, Pinterest, Threads, Bluesky, Google Business, Mastodon, DEV.to) | Django + Postgres, no Redis, ~200 MB per web worker (single source) | Best dashboard if we ever want one; project only since Mar 2026 |
| crosspost (humanwhocodes) | ~580 / 21 Dec 2026, v1.1.0 | Apache-2.0 | X, LinkedIn, Bluesky, Mastodon, Telegram, Discord, Slack, DEV.to, Nostr | one `npx` command | Good no-server tool, but no Instagram, Facebook, Threads or YouTube |
| TryPost | ~1.7k / 22 Dec 2026 | AGPL-3.0 | 13 | unverified | Backup to BrightBean |
| Mixpost Lite | ~4.1k / 18 Dec 2026, 3.0.1 | AGPL-3.0 (2.x was MIT) | 5 (FB Pages, X, Mastodon, Bluesky, Pixelfed); Instagram, LinkedIn, TikTok, YT, Threads are Pro ($299 one-time) | Docker, arm64 image | No API in Lite; main platforms paid |
| MultiPost Extension | ~4.0k / 13 Dec 2026 | Apache-2.0 (open part) | mostly Chinese sites + TikTok, YT | browser extension driving your logged-in tabs | Manual only; may break platform terms |
| Socioboard 5.0 | ~1.5k / Nov 2026 | GPL-3.0 | unverified | heavy | Not recommended |
| LangChain social-media-agent | ~3.1k | MIT | X, LinkedIn | — | Archived |
| postiz-cheap | ~1.5k | MIT | 8 | — | Posts through MuAPI, a paid aggregator: not free |
| GitLab search | 0–1 stars | — | — | — | Nothing usable |
| Hugging Face Spaces | 0 likes | — | — | Spaces sleep and have no disk unless paid | Nothing usable |

Sources: github.com/gitroomhq/postiz-app (README, release), postiz.com, raw.githubusercontent.com/gitroomhq/postiz-docker-compose,
docs.postiz.com (docker-compose, system-requirements), github.com/brightbeanxyz/brightbean-studio (README, compose, Dockerfile),
github.com/humanwhocodes/crosspost + registry.npmjs.org/@humanwhocodes/crosspost, github.com/inovector/mixpost + mixpost.app/pricing
+ hub.docker.com inovector/mixpost tags, github.com/trypostit/trypost, github.com/leaperone/MultiPost-Extension,
github.com/Socioboard-developers/Socioboard-5.0, github.com/langchain-ai/social-media-agent, github.com/SamurAIGPT/postiz-cheap,
gitlab.com API project search, Hugging Face Hub Spaces search. Star counts come from the GitHub API through one provider
(single source each); a Dec 2026 Blotato article gives ~35.6k for Postiz and ~3.7k for Mixpost (older snapshot, same order).

### What each licence lets Kalpa do
- **AGPL-3.0** (Postiz, BrightBean, TryPost, Mixpost 3.x): self-host for our own posting, yes, no duties while unmodified.
  Modify, yes. Sell it as a hosted service, yes, but every user of that service must be offered our modified source (AGPL §13).
  Copy its code into our closed product, no. CLAUDE.md rule 3 already says: never copied into a sold product.
- **MIT / Apache-2.0** (crosspost, MultiPost open part): all of the above, keeping the licence (and NOTICE for Apache).
- **GPL-3.0** (Socioboard): self-host and modify yes; no network clause; no closed product we distribute.

## 2. Platform rules for posting to our own accounts (read 22 Dec 2026, platforms' own docs + news)
| Platform | Free? | Own account without review? | Key limits | In our poster |
|---|---|---|---|---|
| Telegram channel | Yes | Yes (bot as admin) | 4,096 chars | ✅ live |
| Facebook Page | Yes | Yes, Standard Access for people with a role on the app | Page token from a long-lived user token doesn't expire | ✅ built, needs keys |
| Instagram (Instagram Login) | Yes | Yes, Standard Access: "if your app only serves your Instagram professional account" | 100 posts/24 h (we cap 25), 2,200 caption, 30 hashtags, JPEG at a public URL, 60-day token | ✅ built, needs keys |
| Threads | Yes | Yes (role on the app) | 250 posts/24 h, 500 chars, max 5 links, 60-day token | ✅ built, needs keys |
| Bluesky | Yes | Yes, app password | 300 graphemes, 3,000 bytes | ✅ built, needs keys |
| YouTube Shorts | Yes | Yes; unverified projects may upload public since 2 Nov 2026 | 100 uploads/day; app in "Testing" loses its key every 7 days | ✅ built, needs keys + video |
| Mastodon | Yes | Yes, token with write:statuses | 500 chars on mastodon.social; 300 calls/5 min | ✅ **new** (A529) |
| Discord | Yes | Yes, webhook on our own server | 2,000 chars | ✅ **new** (A529) |
| X | **No**: $0.015/post, $0.20 with a link, prepaid credits, card; free tier ended Feb 2026 | paid | — | ❌ off (Akhil wants free only) |
| LinkedIn company page | Yes | **No**: Community Management API review, registered organisations, screencast | — | ❌ drafts only |
| LinkedIn personal profile | Yes, "Share on LinkedIn" self-serve | Yes, but needs a Company Page to create the app and a new login every 60 days | 150 calls/day | ❌ Akhil's personal account, never used by agents |
| TikTok | Yes | **No**: unaudited apps post private only; audit rejects own-account tools | — | ❌ off |
| Pinterest | Yes | **No**: trial apps can't create public Pins; Standard upgrade needs a demo video | — | ❌ later |
| Reddit | — | **No**: self-serve keys ended Nov 2025, no new requests since 31 Oct 2026, public API ends Mar 2027 | — | ❌ off |
| Google Business Profile | — | Online-only businesses are not eligible | — | ❌ off |
| WhatsApp Channels | — | No official API | — | ❌ off |
| Hashnode | No, Pro plan since Jun 2026 | — | — | ❌ off |
| Tumblr, DEV.to, Nostr, Lemmy | Yes | Yes | small audiences for us | not added (next if wanted) |

Sources: docs.x.com/x-api/getting-started/pricing, gigazine.net (9 Feb 2026), roboin.io (8 Feb 2026), opentermsarchive.org memo;
developers.facebook.com docs for Instagram content-publishing (updated 20 Oct 2026), Instagram overview, Graph API access levels,
Pages posts, long-lived tokens, Threads posts/overview/long-lived tokens; learn.microsoft.com LinkedIn share-on-linkedin,
authorization-code flow, community-management app review; docs.aws.amazon.com Glue LinkedIn setup (Company Page field);
developers.google.com YouTube videos/insert, quota, revision history (2 Nov 2026); support.google.com/cloud/answer/15549945;
developers.tiktok.com content-sharing guidelines and content-posting API (updated 16 Dec 2026); developers.pinterest.com access
tiers; techcrunch.com 30 Sep 2026, ppc.land, cpomagazine.com (Reddit); docs.joinmastodon.org statuses + rate limits;
bsky.network/docs/rate-limits; core.telegram.org/bots/api; docs.discord.com webhook; hashnode.com; tumblr.com/docs/api/v2;
support.google.com/business/answer/13763036. Where only one source was found, the platform's own doc is that source.

## 3. Decision: keep our own poster in GitHub Actions, add the free channels
Measured against Akhil's rules (free only, runs without Claude tokens, nothing on his PC, no AGPL in a sold product):
1. **Every tool still needs each platform's own developer app and keys.** Postiz's README says self-hosters must "create your
   own developer apps on each platform and go through their approval". A dashboard adds no platform we can post to for free.
2. **Our poster already does the hard parts**: Akhil's one-tap approval in Telegram, the legal team's check, the fact guard,
   the production-grade product gate, token refresh, expiry of stale posts. Postiz or BrightBean would need all of that rebuilt
   around them.
3. **No server to keep alive**: GitHub Actions runs it; the Oracle VM keeps its room for n8n and the gold bot.
4. **No AGPL code** enters anything we might sell.

Built in A529 (draft PR): Mastodon and Discord posters, per-platform cuts (`formats.py`) so one approved post fits every
channel, the cuts shown on the approval card, and the new secrets in `promo-autopilot.yml`. 71 offline tests.

If Akhil later wants a calendar dashboard on Oracle: BrightBean Studio (Postgres only, ~200 MB) fits; Postiz does not fit
1 OCPU. Neither is installed now.

## 4. Could Kalpa sell a hosted one-click poster? (data, not a decision; selling waits for Akhil's yes)
Prices read on vendors' own pages 21–22 Dec 2026 and cross-checked with a 2026 review:
| Tool | Lowest paid plan | What you get |
|---|---|---|
| Buffer | $6/mo per channel ($5 yearly) | AI on all plans; free 3 channels |
| Publer | $5/mo per account ($4 yearly) | AI only from $10 Business; free plan has no X |
| Typefully | ~$8.25/mo (yearly only) | X, LinkedIn, Threads, Bluesky, Mastodon; no IG/FB (single source) |
| Zoho Social | $15/mo ($10 yearly) | 1 brand, 13–14 channels; free plan can't schedule |
| Metricool | $25/mo ($20 yearly) | X is a $10/mo add-on per account |
| Later | $25/mo | No X |
| SocialBee / Postiz Cloud / Mixpost Cloud / Ocoya | $29/mo | 5–11 channels |
| Sendible | $35/mo | 6 profiles |
| Hootsuite | $99/mo ($69 yearly) | 5 accounts |
| Ayrshare (API) | $149/mo | 1 profile, 14 networks |

Market: $29.9B (2025) to $36.4B (2026), Grand View Research; $32.5B (2025) to $39.1B (2026), Fortune Business Insights. These
include enterprise suites; the small-business slice is not broken out by anyone we found.

What the data says:
- The gap is a **flat price for one brand with every channel**, AI captions from free models, and **approval by Telegram**
  (no tool reviewed offers Telegram or WhatsApp approval). A fair test price: **$9/mo ($7 yearly)** for one brand, all free
  channels; **$19/mo** for 3 brands; X only as a pass-through add-on (30 link posts on X already cost $6 in X's own fees).
- **The blocker is approvals, not code**: posting to *other people's* Instagram/Facebook needs Meta App Review (Advanced Access)
  plus Tech Provider verification; LinkedIn needs Community Management review; TikTok needs an audit. Postiz sells "app
  approval" as a paid service, a sign it is slow. A customer product can't launch until Meta approves.
- Hosting open-source alone is no moat: hosted Postiz and Mixpost already sell at $23–29.
Pricing sources: buffer.com/pricing, publer.com/plans, typefully.com/pricing, zoho.com/social/pricing.html, metricool.com/pricing,
later.com/pricing, socialbee.com/pricing, postiz.com/pricing, mixpost.app/pricing, ocoya.com/pricing, sendible.com/pricing,
hootsuite.com/plans, ayrshare.com/pricing; cross-checks socialync.io, outstand.so, socialpilot.co, schedpilot.com, blotato.com;
grandviewresearch.com, fortunebusinessinsights.com; developers.facebook.com instagram-platform/app-review and tech-providers;
learn.microsoft.com community-management-app-review.
