# Marketing handover (22 Dec 2026)

For the next session on the marketing team. Read this, then `00-hq/marketing/swarm/README.md`.

## What runs without Claude
- `agents.yml` (about every 15 min): free models work the queue `00-hq/tasks/marketing.json`; Vigil judges each stage;
  `swarm.py advance` hands work on; `team_watch.py` sends packs to legal (4 reviews a day, IST).
- `promo-autopilot.yml`: Post/Skip cards to Akhil on Telegram; posts only after his tap. Live channel: Kalpa Labs
  Telegram only (Instagram, Facebook, Threads, Bluesky have no keys).
- `marketing-ml.yml`: daily trends/timing, weekly hook-model training.

## Numbers on 22 Dec (09:40 UTC)
- Runs since 19 Dec: agents 97 ok / 1 failed; autopilot 31 ok; ML 6 ok.
- Posts ever: 3 on Telegram (t.me/kalpalabs/2, 3, 4 on 18-19 Dec). No clicks or sales data.
- Campaigns: 8, of which 6 stopped; 0 posts cleared to the outbox.
- Tab Lifeboat: Chrome Web Store 2.6.0, 4 users, 0 ratings. Never promoted (product check failed on its site).

## Merged on 22 Dec: PR 163 (Akhil: "Merge and fix the site")
- Side pieces (competitor, SEO, outreach, carousel, reel, image, translations) that fail 3 times are left out;
  only audience/brief/proof/hooks/copy stop a campaign. Old stops of that kind reopen once.
- Legal findings on L1, L2, L24, L26, L29 (site-wide, per PR 145) no longer block a pack; a campaign stopped only by
  them reopens. Dry run: PinVeil and tracker week 52 reopen; Map Story clears legal (posts wait until it is live).
- Legal model order: gpt-oss-120b and qwen before gemini-3.5-flash-lite.
- Product cards say: audience is the whole world, plain English first (Akhil, 22 Dec).
- Tab Lifeboat facts file = `04-extensions/store/listing.md`.

## Open
1. Tab Lifeboat site (Akhil said yes, 22 Dec: "Merge and fix the site"): PR 167 (support email) is merged. The
   publish run 51062457430 failed its phone tap sweep: the 404 page loads CSS from /kalpa-labs/, which the local test
   server did not serve, so nothing was published. PR 171 serves the sweep under /kalpa-labs/. Merge PR 171 when CI is
   green, then run the `extension-site` workflow from main (the github-pages environment refuses other branches).
   PR 147 (Tab Lifeboat 2.7 share pages) is separate and was still open at 13:00 UTC.
2. After the site is live: rerun Tab Lifeboat's production-grade check (products.json `b4-tab-lifeboat` needs
   grade pass, evidence, checked_at, link = the store URL). Then the swarm starts its campaign on its own.
3. Free-reach plan with sources: `04-extensions/research/reach-plan-2026-12-22.md`. Agents can do the store listing,
   the 7-language listing, the in-app rating prompt and comparison pages. Akhil's call (needs his accounts): Edge
   Add-ons (free Partner Center account), AlternativeTo, Product Hunt, Show HN. Reddit: agents must not post.
4. Akhil, 22 Dec: never show the code repository link publicly. The Tab Lifeboat site lives at a github.io address
   under the repo name; moving it to the Kalpa domain is worth raising.
5. Telegram description links to the terms page (done 19 Dec).
6. Working notes: `/mnt/project-files/.task-notes/cmsg_01RnpDjgRqoxNGUMzd4qz4rQURnf5zbC8ijMApkD6Aq5Kq/working-notes.md`.

## 24 Dec 2026: Tab Lifeboat focus (Akhil, 23 Dec: "first focus on tablife ... show me real traffic", "i want whole marketing to work on it", "make it pass and make it promote")
- `products.json` has `"focus": ["b4-tab-lifeboat"]`: the swarm starts only Tab Lifeboat campaigns (tips wait) and its stages
  are P0 in the queue. b4 grade = pass (gate: site 0 FAIL / 0 launch20 warnings; extension 0 FAIL, 26 WARN in popup/options
  links, to fix after the 2.8.0 PR 248 lands). Link = the Kalpa page; autopilot adds `utm_source=<channel>&utm_campaign=<cid>`.
- Own visit counter (no cookie, no ID, no IP stored): `POST /tab-lifeboat/api/hit` from `tab-lifeboat/count.js`, totals at
  `GET /tab-lifeboat/api/stats?days=7`. Store buttons get `utm_source=kalpa-site` so the CWS dashboard shows site installs.
  Privacy pages (EN + RO) say so. The daily scorecard (21:30 IST) adds a Tab Lifeboat visits line and reads store users
  after taking tags out (it had failed on "4<!-- -->users").
- Reach reality on 24 Dec: the only live channel is the Kalpa Labs Telegram channel with 2 members. Real traffic needs brand
  accounts (Mastodon/Bluesky are free with no review; Product Hunt/Show HN need Akhil's own accounts) or search (IndexNow
  already pings Bing/Yandex). Name clash found: nexware s.r.o. (Slovakia) sells another "Tab Lifeboat" (tablifeboat.com,
  Chrome/Edge/Firefox, launched Oct 2026); Akhil chose to keep the name on 23 Dec, so posts link straight to our page, never "search for Tab Lifeboat".
