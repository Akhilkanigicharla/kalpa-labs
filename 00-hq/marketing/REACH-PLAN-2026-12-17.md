# Reach plan, 17 Dec 2026: get Kalpa in front of people without Akhil promoting

Akhil, 17 Dec 2026: "if we build a greater products and don't able to reach audiance means no use so focus that too".
Rule kept: Akhil never writes or promotes; the agents do it on Kalpa's own accounts; a public post goes out only after
his one Post tap (or one "Approve all" a day) in his private Telegram chat.

## Where we stand (seen 17 Dec 2026 ~13:30 UTC)
| Channel | Members | Posts | Source |
|---|---|---|---|
| Kalpa Labs Telegram (t.me/kalpalabs) | 2 | 0 | t.me/s/kalpalabs |
| Kalpa Deals Telugu (t.me/Telugudeals2027) | 3 | 9 (2 are test posts), ~2 views each | t.me/s/Telugudeals2027 |
| Instagram, Facebook, Threads, Bluesky, YouTube brand accounts | none set up | 0 | autopilot channels.json (no secrets) |
| Google Search | site not in Search Console | – | no verification tag or file in 00-hq/site |

## What the data says
| Finding | Number | Sources |
|---|---|---|
| Big exam channels grow on free notes/PDFs, daily MCQs, alerts | 2-10 lakh members each (approximate) | taiyarho.in "best telegram channels govt exams 2026"; bankersadda.com Telegram list |
| A Telegram post reaches about 1 in 6 members | median 17.5% views/members | ppc.world study of 88,888 channels + telegramadsanalytics (in `05-deals/research/growth-and-bonus-2026-12-13.md`) |
| Channel catalogues want a grown channel | telega.io: at least 1,000 members and 3 months old | telega.io "how to add a Telegram channel to the catalog" (TGStat's own rules unverified) |
| WhatsApp channels are found in the Updates tab directory; paid "promoted channels" exist | – | blog.whatsapp.com, 16 Jun 2025 |
| WhatsApp Channels have no posting API | – | `autopilot/channels.json` (checked 13 Dec 2026) |
| Google does not take IndexNow; Bing, Yandex, Seznam, Naver do (Bing also feeds DuckDuckGo) | – | indexnow.org/documentation |
| Search Console keeps a site verified only while the tag or file stays | – | support.google.com/webmasters/answer/9008080 |

Honest read: at 2-3 members, catalogues and swaps are closed to us. The first members have to come from Google and Bing
(people searching for notes), from our own website, and from posts worth forwarding. Big channels show that checked,
useful study material is what people join for.

## What is built (PR 77, tests green locally)
1. **Free notes pages that can rank:** `/kits/notes/` + TGPSC Group 2, Group 3, SSC CGL and GATE CS: 373 checked notes
   (Telugu and English for Telangana exams; the 17 Dec kit audit's corrections from PR 71 included), each page linking to its kit and to the Telegram channel. SEO test passes.
2. **Two study posts a day on Telegram (08:30 and 19:30 IST), no model needed:** each post is 3 of those checked notes,
   numbered, Telugu first. 373 notes give about 2 months of posts before any repeat.
3. **Model drafts can no longer reach Akhil as refusals** (the 17 and 19 Dec cards), and need a hook + 3 steps.
4. **Bing/IndexNow:** key file on the site + `00-hq/tools/indexnow.py`, run after each deploy.
5. **Deals posts:** an "Open the offer" button with a store preview instead of 200-character links; sale pages rank above
   home and search pages.

## Next, in order (no step needs Akhil to post)
| # | Step | Needs |
|---|---|---|
| 1 | Merge PR 77, deploy the site, run indexnow.py | Akhil's yes to merge (asked); deploy via the kalpa-labs session |
| 2 | Google Search Console for kalpalabs.dpdns.org + submit sitemap | Akhil, laptop, once (below) |
| 3 | Rename the Telegram channels so people searching in Telegram find them, e.g. "TGPSC Group 2 & 3 Notes Telugu · Kalpa Labs" and "Telugu Deals · Kalpa"; pinned welcome post | Akhil's yes (public change; the bot can do it) |
| 4 | Brand accounts on Instagram, Facebook, Threads (autopilot posts the same checked notes as picture cards) | Akhil makes the accounts (accounts are his), then saves the tokens as secrets |
| 5 | YouTube Shorts from the 3 finished explainer clips (`03-kits/explainers`) | a Kalpa YouTube channel + YT_OAUTH_JSON secret |
| 6 | Catalogues (telega.io, TGStat) and swaps with Telugu study channels | 1,000 members first |

## Akhil's one-time laptop steps
1. **Google Search Console** (about 5 minutes): search.google.com/search-console, add a URL-prefix property for
   https://kalpalabs.dpdns.org/, pick "HTML tag", and send the tag's content value in chat (it is not a secret). Claude adds
   it to the home page; after the next deploy he presses Verify, then submits sitemap.xml.
2. **Brand social accounts** (later): one Instagram Business, one Facebook Page, one Threads, all named Kalpa Labs.
