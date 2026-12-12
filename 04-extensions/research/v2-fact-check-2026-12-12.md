# Tab Lifeboat: fact-check of 17 claims (12 Dec 2026)

All pages were read on 12 Dec 2026. Where the fetch tool served a cached copy, its date is in brackets. Firecrawl had no credits left, so the third read was done with a second WebFetch of another page or URL, or with WebSearch.

## Corrected or unverifiable (read first)
- **#4 Workona Pro $7/mo: UNVERIFIABLE on Workona's own site.** workona.com/pricing and /plans show no prices. $7/mo comes only from Capterra and utilengine.com. Toolradar says there is "no permanent free plan", but Workona's own page says "free for everyone to use".
- **#6 Tab Session Manager, Google Drive: UNVERIFIABLE.** Cloud sync is confirmed. Google Drive is only implied by an optional permission for www.googleapis.com on the Firefox listing.
- **#2 Session Buddy, "no sync (its own FAQ)": CORRECTED source.** No sync is true. The statement is on its "Understanding and Preventing Data Loss" page, not an FAQ. That page says a cloud option with sync is being built.
- **#10 Arc 72 to 14 tabs: CORRECTED wording, still one source.** It is one reviewer (pickuma) comparing an average of 72 open tabs in Chrome (Oct 2024) with 14 in Arc (Apr 2026). It is not a before-and-after inside Arc. The dev.to copy is by the same author.
- **#11 Chrome Tab Organizer: CORRECTED.** Needing sign-in is confirmed. "Cloud-based" is out of date: Google's help page lists "Organize your tabs" among features that may use on-device AI models. US-only is unsettled. Wisetabs says US, 18+ and a personal account. TabGroupVault says only "a supported region". The 2024 launch was "starting in the U.S."
- **#15 CWS payments: CONFIRMED, with one disagreement.** Google's page and the Chromium group say 1 Feb 2021. 9to5Google says 21 Feb 2021.
- **#3 Toby users: small disagreement.** The CWS listing shows 300K. A stale chrome-stats page shows 400K+ with 2025 data.

## Table
| # | Verdict | Correct value / notes | Sources (3 reads) |
|---|---|---|---|
| 1 | CONFIRMED | OneTab: 2M users, 3.8 (3.77) from 14.6K ratings, free. Its site now mentions "encrypted cross-browser sync", but no price is given | CWS listing; chrome-stats [10 Dec]; toolradar.com/tools/onetab/pricing [29 Nov] |
| 2 | CONFIRMED (source corrected) | 1M users, 3.3 (3.27) from 25.2K ratings, free with no account. No sync: data stays on the device | CWS listing; chrome-stats [12 Dec]; sessionbuddy.com/data-reliability and /known-issues |
| 3 | CONFIRMED | 300K users (rating 3.9). $6/mo, or $4.50/mo billed yearly = $54/yr. Free plan: 60 saved tabs per workspace. Review by "gi", 2 stars, 17 Sep 2025, on **Firefox Add-ons**: "Might be useful for other people, but 60 tabs limit makes this useless for me" | CWS listing; help.gettoby.com FAQ New Plans [11 Dec] and Free plan; gettoby.com/pricing [12 Dec]; AMO Toby reviews [26 Sep]; chrome-stats Firefox reviews |
| 4 | Users and backups CONFIRMED; price UNVERIFIABLE | 200K users (4.3 from 3.8K ratings). Pro includes 90-day session backups | CWS listing; chrome-stats [12 Dec]; workona.com/plans and /pricing [11 Dec]; toolradar; Capterra [17 Nov]; utilengine.com |
| 5 | CONFIRMED | About 100K users (3.2 from 3.3K ratings). Pro is $15 one-time and adds daily Google Drive backups, local backups and shortcuts | CWS listing; chrome-stats [12 Dec]; tabsoutliner.com; online-tech-tips.com; utilengine.com |
| 6 | Mostly CONFIRMED | 100K Chrome users (3.5 from 457 ratings). Free (Patreon donations only). Open source, MPL-2.0. Optional "Cloud sync"; service not named | CWS listing (2nd try); chrome-stats; addons.mozilla.org listing; github.com/sienori/Tab-Session-Manager |
| 7 | CONFIRMED | Firefox Add-ons, "Echdarion", 1 star, 29 Nov 2026: "after the latest update, I've lost ALL my sessions. And there's no way to get them back..." | AMO OneTab reviews ?sort=newest; same page with &page=1 (second fetch); a cached copy without sort was from 24 Nov, before the review |
| 8 | CONFIRMED (file name from third parties) | Stops working 22 Dec 2026. Export Data (on Windows: "Export Spaces and tabs") makes "Arc Data Export.md", one section per Space. arc.net itself only says "a list of links" and names no format | arc.net [12 Dec]; cyberinsider.com (23 Oct 2026); go.tabbit.ai; contextbolt.com; linkinize.com |
| 9 | CONFIRMED | Tab Snooze (MV3), 4.9 (4.93), 143 to 144 ratings, about 4K users | CWS listing (144); chrome-stats (143); CWS search snippet |
| 10 | CORRECTED, one source | See the list above | pickuma.com; dev.to/pickuma (same author); search |
| 11 | CORRECTED | See the list above | support.google.com/chrome/answer/16961953 [29 Nov]; wisetabs.app; tabgroupvault.com; 9to5google (Jan 2024) |
| 12 | CONFIRMED | New users and stores stopped 16 Nov 2026. Processing (including renewals) stops 31 Mar 2027 | docs.lemonsqueezy.com/migration [12 Dec]; licensemanager.dev; bunny.com |
| 13 | CONFIRMED | "Stripe services are invite-only in India." Indian businesses can't sign up on the website | support.stripe.com invite-only page [12 Dec]; support.stripe.com India FAQ [12 Dec]; lilachbullock.com |
| 14 | CONFIRMED | 4% + 40¢ for US cards; +1.5% for cards from outside the US; +0.5% for subscriptions. Indian individuals can join without a company (PAN required). Also: India domestic cards and UPI 4% + 15¢; payout fee $5 under $1,000 (the pricing page contradicts itself) | dodopayments.com/pricing [12 Dec]; checkoutpage.com; docs.dodopayments.com FAQ [26 Oct]; dodopayments.com India blog |
| 15 | CONFIRMED | Existing items could not charge from 1 Feb 2021. Free trials ended 1 Dec 2020 | developer.chrome.com CWS payments deprecation page; Chromium extensions group notice; 9to5google (says 21 Feb) |
| 16 | CONFIRMED | drive.appdata is in the non-sensitive "recommended" table | developers.google.com Drive API scope guide [12 Dec]; nhimg.org scope risk reference; the general OAuth scopes page gives no sensitivity labels |
| 17 | CONFIRMED | Edge: "Not supported: identity.getAccounts, identity.getAuthToken"; use identity.launchWebAuthFlow instead | learn.microsoft.com Edge API support [5 Dec]; dev.to/extensionbooster; WebSearch results (linkedout PR #58) |
