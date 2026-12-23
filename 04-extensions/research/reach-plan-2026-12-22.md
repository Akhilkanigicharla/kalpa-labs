# Tab Lifeboat: free reach plan (researched 22 Dec 2026)

Impact ratings are judgement built on the cited mechanisms. No source gave install-lift numbers confirmed twice, so treat every lift as a guess. "UNVERIFIED" = one source only.

| # | Channel | Impact | Effort | New account the owner must create? |
|---|---|---|---|---|
| 1 | Fix the Chrome Web Store (CWS) listing: title, 132-char summary, 5 screenshots, promo tile, video, official URL | High | Low | No (Search Console needed for the official URL) |
| 2 | Translate the listing into all 7 languages | High | Low | No |
| 3 | Keep users and ask for ratings the allowed way (onboarding + prompt after a restore) | High | Medium | No |
| 4 | Publish on Microsoft Edge Add-ons | Medium | Low | Yes: Microsoft Partner Center |
| 5 | Honest comparison and migration pages on the brand site | Medium | Medium | No |
| 6 | AlternativeTo listing under OneTab / Session Buddy | Medium | Low | Yes: AlternativeTo account |
| 7 | Product Hunt launch | Medium (one-day spike) | Medium | Yes: owner's personal PH account, and he must be present |
| 8 | Firefox Add-ons (AMO) | Low–Medium | Medium (porting) | Yes: Firefox account |
| 9 | Short how-to videos (listing video, Shorts) | Low evidence | Medium | Yes: YouTube/TikTok channel |
| 10 | Show HN | Low fit | Low | Yes: owner's HN account, owner must reply |
| 11 | Reddit | Risky | — | Owner only; must not be automated |
| — | Badges | None to do | — | Established Publisher comes on its own; Editors' Choice cannot be requested |

## 1. CWS listing SEO
**Do:** short, unique title (e.g. "Tab Lifeboat – Auto-save Tabs & Tab Groups"). Summary of 132 characters or fewer, naming the features: auto-save every 5 min, one-click restore, no account. Description: one overview paragraph, then a feature list. Add 5 screenshots at 1280x800, a 440x280 small promo tile, a YouTube video, a homepage URL and a support URL. Pick a verified official URL (domain verified in Google Search Console).
**Why:** CWS ranks items using "ratings from users as well as usage statistics, such as the number of downloads vs. uninstalls over time", and search uses "metadata from your item's listing page" (https://developer.chrome.com/docs/webstore/discovery, modified 15 Dec 2026). The same ranking text, the 132-character summary limit, "preferably the maximum allowed five" screenshots and the 440x280 tile are all in https://developer.chrome.com/docs/webstore/best-listing (modified 2 Aug 2024). The official URL shows under the title once the site is verified in Search Console (https://developer.chrome.com/docs/webstore/cws-dashboard-listing).
**Rules:** don't use one keyword more than 5 times, and list at most 5 brands (https://developer.chrome.com/docs/webstore/program-policies/spam-faq). The summary must not "reference similar or competing extensions", so name OneTab, Session Buddy and Toby only in the description's import line (3 brands, within the limit). No "Editor's Choice"/"Number One" claims in images (best-listing).
**Badges:** the Featured badge is gone. It was replaced by **Editors' Choice**, which is "purely editorial… no self-nomination". **Established Publisher** is "granted automatically" to verified publishers with a clean policy record, and "for new developers, it will take at least a few months". Badges do "not boost organic search ranking" (discovery page). Google's help page gives the same two conditions (https://support.google.com/chrome_webstore/answer/1050673). Guides still selling "how to get the Featured badge" (extensionbooster.net, medium.com) are out of date.

## 2. Translate the listing (7 languages)
**Do:** for each `_locales` folder the extension already ships, add a translated description, translated screenshots and a promo video in the dashboard. Keep the feature set the same in every language.
**Why:** the dashboard lets you add a description, screenshots and video per locale, and translated assets display first (cws-dashboard-listing). The dashboard also has a language field "to allow users to search for extensions in their own language" (same page). For comparison, OneTab's listing shows 48 languages (CWS listing, read 22 Dec 2026, primary source).
**Rules:** never publish separate country copies of the extension. Duplicates "that differ only in localization" break the repetitive-content policy (spam-faq).

## 3. Retention and ratings (allowed ways)
**Do:** add a short first-run screen. After the user's first successful restore, show a one-time, dismissible "Rate Tab Lifeboat" link. Answer every review in the Support hub.
**Why:** uninstalls and ratings feed the ranking (discovery + best-listing, above).
**Rules:** no rewards for installing or reviewing. No self-reviews and no reviews from affiliated people (spam-faq; https://developer.chrome.com/docs/webstore/program-policies/spam-and-abuse). A 2026 report that CWS now weights recent reviews more is UNVERIFIED (only https://www.soloop.io/blog/how-to-market-a-chrome-extension).

## 4. Microsoft Edge Add-ons
**Do:** submit the same package through Partner Center.
**Why/cost:** "There is no registration fee" (https://learn.microsoft.com/en-us/microsoft-edge/extensions/publish/create-dev-account). "It's free to register and submit" (https://developer.microsoft.com/en-us/microsoft-edge/extensions).
**Account:** yes, the owner must create a Microsoft Partner Center developer account.

## 5. Comparison and landing pages on the brand site
**Do:** publish "OneTab alternative with auto-save", "Session Buddy alternative" and "How to move from OneTab/Toby" (importer how-to) pages, with schema markup, canonical tags and FAQ. Compare facts only.
**Why:** competitors already rank with this exact format in 2026 (https://supasidebar.com/blog/onetab-alternatives-manage-open-tabs, https://tabgroupvault.com/blog/onetab-alternatives, https://northlabapps.com/blog/session-buddy-alternatives/). Search demand is small: Moz shows "tab manager chrome" about 69/month and "session buddy alternative" about 7/month (US desktop), with no data for "onetab alternative". UNVERIFIED (Moz only). Expect long-tail traffic that converts well, not volume.
**Facts you can state (checked against sources):** OneTab's own page says uninstalling "will cause your browser to delete your stored tabs" (https://www.one-tab.com/) and that cleaner software can corrupt its data (https://www.one-tab.com/troubleshooting). A 2026 review says OneTab has "No automatic saving" (supasidebar, above). Session Buddy's v4 update produced data-loss reports: Session Buddy published a v3-to-v4 recovery tool (https://sessionbuddy.com/v4-migration/), and users reported "lost my saved sessions after the update" (https://www.reddit.com/r/chrome/comments/1c2ubr6/). I found **no news** of a OneTab security breach or ownership change. OneTab still shows 2M users, 3.8★, 14.6K ratings, updated 11 Oct 2026 (CWS listing). Don't claim more than this.

## 6. AlternativeTo (Slant not checked)
**Do:** add Tab Lifeboat and suggest it as an alternative to OneTab, Session Buddy and Tab Session Manager.
**Why:** OneTab and Session Buddy already appear across AlternativeTo's crowd-sourced tab-manager lists (https://alternativeto.net/software/onetab-pro/, https://alternativeto.net/software/mark-tab-manager/).
**Account:** yes. Slant was not researched, so no claim is made about it.

## 7. Product Hunt
**Rules:** "Never ask for upvotes"; paid or bought engagement can get the launch removed (https://help.producthunt.com/en/articles/17734384-5-how-to-promote-your-launch-and-what-to-avoid). Makers are encouraged to post their own product (https://help.producthunt.com/en/articles/17734646-8-launch-faq-and-myths). "Company accounts can't post launches" (growthmatrix.agency guide).
**Expect:** traffic is "almost entirely one-day" (https://nexasphere.io/blog/how-to-get-first-1000-chrome-extension-users-2026). One solo extension finished #10 of 350 with 369 visitors and 31.7% install conversion: UNVERIFIED (one author, cross-posted, https://www.reddit.com/r/chrome_extensions/comments/1uadbax/).
**Account:** yes, a personal one, and the owner must answer comments that day. This clashes with his "won't promote" rule, so it's his call.

## 8. Firefox AMO
**Do:** port the extension (check that the tab-groups API works in Firefox), then submit to AMO (https://extensionworkshop.com/documentation/publish/submitting-an-add-on/).
**Account:** yes, a Firefox account. I found no fee in the docs I read, but that is UNVERIFIED.

## 9. Short videos
**Do:** make a 30–45 s "Chrome crashed, one click and every tab is back" clip in each listing language. Use it as the listing video (officially supported, translatable: cws-dashboard-listing, best-listing) and repost it as a Short.
**Evidence:** no source with install numbers found. A developer thread asks whether short videos help but gives no data (https://www.reddit.com/r/chrome_extensions/comments/1x5u5pd/). Low priority beyond the listing video.

## 10. Show HN
**Rules:** it must be something you made "and which you're around to discuss". No landing pages. "Don't post quickly-generated one-offs". "Please don't ask friends to upvote" (https://news.ycombinator.com/showhn.html; the Show HN guidelines were announced at https://www.ycombinator.com/blog/make-things-and-show-them). An agent can't stand in for the maker, so only do this if the owner posts and replies himself.

## 11. Reddit (do not automate)
Reddit's spam policy names "programming a bot that continuously promotes specific products" and using "generative AI tools" that spread spam as violations, and says moderators decide what counts as spam (https://support.reddithelp.com/hc/en-us/articles/360043504051-Spam). Reddit also says promotion "is not inherently considered to be spam" but that communities set their own rules (https://support.reddithelp.com/hc/en-us/articles/28012014962580). r/chrome is not accepting extension promotion (Rule 6; https://www.reddit.com/r/chrome/comments/1xkuwht/). r/chrome_extensions removed its self-promotion restrictions (mod post, https://www.reddit.com/r/chrome_extensions/comments/1flwyvh/). r/SideProject is commonly used for "I built this" posts (UNVERIFIED, https://xoru.app/blog/subreddits-that-allow-self-promotion). Agents posting here would breach Reddit policy, so only the owner can do this, by hand.

## Brand Telegram channel
This is the only channel connected today. It reaches only existing followers, so use it for release notes, not acquisition.
