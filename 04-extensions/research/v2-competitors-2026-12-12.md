# Tab Lifeboat – Competitor Study (dated 12 Dec 2026)

**Method.** Chrome Web Store (CWS) pages were read through a web fetcher; several came back as cached copies (read dates shown). Where possible, the figures were checked against chrome-stats.com, read 11–12 Dec 2026. "2-src" means the figures match on CWS and chrome-stats. "1-src" means single source. Recent complaints come from CWS review pages, Firefox AMO review pages (same product, dated), chrome-stats review snippets and vendor forums. The CWS review pages served to us stopped in mid-2024 / Jan-2025, so 2025–26 complaints lean on AMO and chrome-stats. Firecrawl was unavailable (out of credits), and direct curl to CWS/AMO is blocked in this sandbox.

## (a) Competitor table

| Product | Users | Rating (n) | Last updated | Backup / sync | Standout | Status |
|---|---|---|---|---|---|---|
| OneTab | 2,000,000 | 3.8 (14.6K) | 11 Oct 2026 | Local; site claims "encrypted cross-browser sync" (details not given, 1-src) | 1-click collapse, share as web page | Active, 2-src |
| Session Buddy | 1,000,000 | 3.3 (25.2K) | 28 Apr 2026 | Local only, no account; no sync (sessionbuddy.com/data-reliability); cloud storage = future premium | Crash recovery, 15+ import/export formats, unified search | Active, 2-src |
| Toby | 300,000 | 3.9 (3.4K) | 26 Nov 2026 | Account + own cloud sync | Spaces/collections, side panel, saves tab groups with colour, notes | Active, 2-src |
| Workona | 200,000 | 4.3 (3.8K) | 9 Oct 2026 | Account + own cloud; Pro = 90-day session backups | Project spaces, tab suspend, cloud-app search | Active, 1-src |
| Tabs Outliner | 100,000 | 3.2 (3.3K / 53.3K, page shows both) | 23 Jul 2026 | Local; Pro = daily Google Drive backup | Tree view, crash recovery, export to Docs | Active but reviews say "abandoned", 1-src |
| Tab Session Manager | 100,000 CWS; 172K Firefox | 3.5 (457) CWS; 4.2 (1,252) AMO | 18 Jul 2026 | Local + optional cloud sync (Google API permission; exact method unconfirmed) | Interval autosave, tags, Session Buddy import, open source | Active, 2-src |
| Tab Manager Plus | 200,000 | 4.5 (1.1K) | 15 Oct 2026 | Local export/import | Duplicate finder, regex search, saved windows | Active, 1-src |
| Tabli | 50,000 | 4.6 (552) | 3 Apr 2025 | Local only | Fast switcher | Stale (20 mo), 1-src |
| Partizion | 2,000 | 3.8 (143) | 18 Jan 2026 | Account + own cloud (encrypted), local cache | Auto-updating collections, Kanban views | Shrinking, 2-src |
| Tab Wrangler | 80,000 | 4.2 (947) | 15 Oct 2026 | Local | Auto-close idle tabs, "Tab Corral" | Active, 1-src |
| Auto Tab Discard | 200,000 | 4.0 (389) | 12 Oct 2026 | n/a (native discard) | Memory saver | Active, 1-src |
| Raindrop.io (adjacent) | 500,000 | 4.2 (787) | 3 Sep 2026 | Own cloud, all devices; Pro daily backups | Bookmarks, full-text search, apps | Active, 1-src |
| Sidebery (Firefox) | 54,138 | 4.7 (1,085) | 29 Nov 2026 | Local; optional 3rd-party sync; snapshots | Tree tabs, containers | Active, 1-src |
| Tab Stash (Firefox) | 40,334 | 4.6 (611) | 15 Nov 2026 | Firefox bookmarks → Firefox Sync | OneTab import, 6-month trash | Active, 1-src |
| Simple Tab Groups (Firefox) | 62,331 | 4.0 (1,870) | 7 Apr 2025 | JSON auto-backup file | Containers | Stale, 1-src |
| Edge Workspaces | built-in | – | V2 rolled out in Edge 145–149 (Feb–Jun 2026) | Edge Sync (moved off OneDrive); **sharing removed** | – | Active, 1-src |
| Chrome saved tab groups + Tab organizer | built-in | – | Group sync since 2024 | Google account sync | Free, native | Active |
| Arc | – | – | **Shuts down 22 Dec 2026**; data deleted within 30 days | Export = Markdown link list per Space | – | Dying (TechCrunch + superchargebrowser) |
| AI tab groupers (TabSmart, AI Tab Grouper, Tab Genius, gTabs, AI Tab Organizer, TidyTabs) | 2–43 each | mostly unrated | 2025–26 | Local / BYO API key | One-click LLM grouping | Tiny, fragmented |

**Dropped as dead or unreachable:** Better OneTab and OneTab Plus (CWS listings no longer load; newest reviews are from 2024), TabSync Pro (132 users, last updated Mar 2024), Heyday (not verified as live).

## (b) Pricing table

| Product | Model | Exact prices & tiers | Source |
|---|---|---|---|
| OneTab, Session Buddy, Tab Session Manager, Tabli, Tab Manager Plus, Tab Wrangler, Auto Tab Discard, Sidebery, Tab Stash | Free (some take donations) | Session Buddy's cloud storage is planned as its only premium feature | CWS / AMO |
| Tabs Outliner | **One-time $15** | Pro: shortcuts, backups every few minutes, daily Google Drive backup; free users get a nag "every few weeks" | tabsoutliner.com (1-src for price) |
| Toby | Monthly / yearly per member | Free: 60 saved tabs. Productivity: $6/mo or $4.50/mo yearly ($54/yr), adds unlimited tabs, history search, dedupe, AI. Team: $10/mo or $8/mo yearly ($96/yr) + SSO | gettoby.com/pricing (12 Dec 2026); limit confirmed in AMO reviews |
| Workona | Monthly / yearly | Free (limited spaces); Pro (unlimited spaces, 90-day backups); Team (min 3 users); Enterprise. Prices hidden on the vendor page. Capterra lists **$7/mo Pro** (1-src); help page example: Team $12/user/mo or $108/yr | workona.com/pricing, Capterra, help page |
| Partizion | Monthly after 14-day trial, no free plan | Vendor page shows Starter $12/mo, Pro $10/mo, a "beta lock-in" at $5/mo, and placeholder tiers (page looks broken). A Sep 2026 review cites a "$60/year" fee | partizion.io/pricing, chrome-stats review (low confidence) |
| Raindrop.io | Yearly / monthly | Pro **$38/yr** (~$3.15/mo), yearly ~20% cheaper; Pro adds full-text search, daily backups, permanent copies | makerstack (1-src), raindrop.io/pro/buy |
| Chrome / Edge built-ins | Free | – | Google, Microsoft |

**Weekly plans:** none found at any tab manager checked.

## (c) Top recurring complaints (ranked by number of products showing them)

1. **Data loss: sessions or tabs vanish after an update, crash or reinstall (7 products).**
   - OneTab: "after the latest update, I've lost ALL my sessions" (AMO, 29 Nov 2026); "Silently converts tabs… you lose all your tabs" (14 Oct 2026).
   - Session Buddy: "This update completely destroyed all my old sessions" (Google Group, 28 Apr 2026); reinstall "erased old sessions" (chrome-stats, 8 Dec 2026).
   - Tab Session Manager: "an entire bunch of research is just gone" (AMO, 4 Dec 2026); "Saved sessions disappear quite often" (5 Dec 2026); about 20% of tabs fail to restore in v7.4.0 (CWS, 7 Dec 2026).
   - Workona: "Deletes windows i try to restore" (AMO, 25 Jul 2025).
   - Edge Workspaces: Microsoft Q&A threads titled "workspaces are gone with the new update" (2026, dates not read).
   - Chrome saved tab groups disappearing: chromeunboxed (2023) and 2026 fix guides.
   - OneTab Plus: "Saved nothing… current tabs missing" (Dec 2023).
2. **Breaks after updates, unmaintained, autosave fails (6).**
   - Tab Session Manager: "it just won't autosave any sessions" (17 Oct 2026).
   - Session Buddy 4.1.2: "Plugin not starts" (28 Apr 2026).
   - Tab Wrangler: "tab time counters… resetting" (14 Feb 2026).
   - OneTab: "one or two tabs remain displayed" (2 Nov 2026).
   - Tabs Outliner: "mostly abandoned at this point" (12 Jan 2025).
   - Auto Tab Discard: favicon bug (7 Aug 2026).
3. **Paywalls, caps, forced accounts (4).**
   - Toby: "60 tabs limit makes this useless" (17 Sep 2025); "requires a subscription even to just start testing" (14 Jul 2025).
   - Partizion: "$60/year… insane" (9 Sep 2026); trial lock-out of your own sessions (Jul 2024).
   - Workona: 5-workspace cap and upgrade popups (Capterra, 2023).
   - Tabs Outliner: nag screen.
4. **Performance at scale: CPU, RAM, 10k+ tabs (4).**
   - Tab Session Manager: "Very High CPU usage" (21 Jul 2026); "Not fit… 10k+ tabs" (5 Dec 2026).
   - OneTab: 450 MB+ (2024).
   - Tabs Outliner: memory and crashes (chrome-stats summary).
   - Workona: "a bit slow" (2023).
5. **Tampers with the browser: rewrites URLs, deletes native groups or history (3).**
   - Tab Session Manager: rewrote closed tab-group URLs (8 Dec 2026).
   - OneTab: "will delete your tab groups and workspaces" (4 Nov 2026).
   - A "Tab Manager by Workona" listing: strips back/forward history (Mar 2025).
6. **No sync or limited sync (3).** Session Buddy (by design), OneTab (chrome-stats theme), OneTab Plus ("only an online sync option would be great").
7. **Can't find an old session / search broken (2).** Tab Session Manager (19 Jul 2026), Session Buddy (search bugs, Aug and Dec 2026).
8. **Clunky UI (3).** Tabs Outliner, OneTab ("good idea, terrible implementation", 8 Dec 2026), OneTab Plus.

## (d) Gaps and opportunities

- **Biggest unmet need: trust that saved tabs survive.** Data loss is the top complaint at the two biggest players (OneTab 2M users, Session Buddy 1M) and at the main open-source option (Tab Session Manager). The ratings show it: Session Buddy 3.3, OneTab 3.8, Tabs Outliner 3.2. Sync and AI rank well below it.
- **Proof of safety as the product:**
  - Versioned auto-snapshots that survive updates.
  - A visible "last good backup" health badge.
  - A restore test before an update migrates data.
  - One-click roll back of the extension's data.
  - An off-device copy in the user's own Google Drive, with no account on our servers.

  Today, a Drive backup is sold only by Tabs Outliner ($15 one-time). Toby, Workona and Partizion require an account on their own cloud.
- **Arc refugees, now.** Arc stops working 22 Dec 2026; its export is a Markdown list of links per Space. An "Import from Arc export" option is a 10-day window, and nobody else advertises one. Edge Workspaces also lost sharing in 2026.
- **Toby and Partizion refugees.** They are fleeing the 60-tab cap and per-month fees. One-click import from Toby, Partizion and Session Buddy, with no cap on saved tabs in the free tier.
- **Don't touch user data in the browser.** Never rewrite URLs and never delete native tab groups; preserve group names and colours.
- **Scale.** Keep the extension fast with 10k+ saved tabs, and publish that as a benchmark.
- **AI is not a moat.** Chrome ships a built-in Tab organizer, and the standalone AI groupers have 2–43 users each. Offer AI as a free, local nicety, not the paid hook.
- **Pricing anchors (all from the tables above):** free core (the norm); $15 one-time (Tabs Outliner); $38/yr (Raindrop); $54/yr (Toby); ~$84/yr (Workona, if $7/mo is right); ~$60–144/yr (Partizion). A Pro priced as a one-time fee or a low yearly fee, with backup and restore safety as the paid value, sits in an uncrowded gap between "free but loses data" and "$54+/yr with an account".

### Q1 – Weekly plans
- **No tab manager checked sells a weekly plan.** Checked: Toby, Workona, Partizion, Tabs Outliner, Raindrop and every free tool.
- **ExtensionPay**, the common extension payment library, supports only `month`, `year` or `once` intervals.
- **Weekly is a mobile-app paywall tactic.**
  - Adapty: weekly = 55.5% of app revenue in 2025; Utilities is 73.6% weekly; global median $7.48/week (US $9.99, India $5.62).
  - RevenueCat 2026: weekly median $5.99; Productivity is 77% monthly; annual plans earn ~5× the revenue per install of weekly.
  - Retention: weekly 5.5% at day 380 vs 19.9% annual (Adapty).
  - Weekly trials are tied to "fleeceware" reports (Avast/Gen Digital, Sophos).
- **Verdict:** weekly billing is not an accepted norm for productivity extensions. Using it would stand out negatively against the competitors' plans. The extension-specific evidence is the absence of weekly plans plus the ExtPay limitation; the mobile figures are context only.

### Q2 – Single biggest unmet need
Never losing saved tabs, with verifiable and recoverable backups. Sync across devices comes second (only account-based tools offer it); search and performance at scale come next.

## (e) Sources (read 11–12 Dec 2026 unless the cached-copy date is noted)
- CWS: OneTab chromewebstore.google.com/detail/onetab/chphlpgkkbolifaimnlloiipkdnihall (cache 26 Oct 2026); Session Buddy …/session-buddy/edacconmaakjimmfgnblocblbcdcpbko; Toby …/toby-for-chrome/hddnkoipeenegfoeaoibdmnaalmgkpip; Workona …/workona-spaces-tab-manager/ailcmbgekjpnablpdkmaaccecekgdhlh; Tabs Outliner …/tabs-outliner/eggkanocgddhmamlbiijnphhppkpkmkl (cache 25 Oct) + /reviews; Tab Session Manager …/tab-session-manager/iaiomicjabeggjcfkbimgmglanimpnae (cache 26 Oct); Tab Manager Plus …/cnkdjjdmfiffagllbiiilooaoofcoeff; Tabli …/igeehkedfibbnhbfponhjjplpkeomghi; Partizion …/ldimfpkkjopddckaglpeakpaepclcljn (+/reviews); Tab Wrangler …/egnjhciaieeiiohknchakcodbpgjnchh; Auto Tab Discard …/jhnleheckmknfcgijgkadoemagpecfol; Raindrop …/ldgfbffkinooeloadekpmfoklnobpien; OneTab Plus …/lepdjbhbkpfenckechpdfohdmkhogojf/reviews; AI groupers: …/fhingemfikggihmpbllepfcefcabigme, …/dbinommapgmihlgpnpnfdkgjgdlpanbp, …/dggaalcbkkblijccpgibdmkmnndekehd, …/cpmlaapifmhgklniidiijogjgnnhcbmn, …/hcpbchmdcjbgbmjihnenbfalepcdncnb, …/hgpmljkifpgkocgllffnndheblnfkcfn
- chrome-stats.com/d/{chphlpgkkbolifaimnlloiipkdnihall, edacconmaakjimmfgnblocblbcdcpbko, hddnkoipeenegfoeaoibdmnaalmgkpip, iaiomicjabeggjcfkbimgmglanimpnae, ldimfpkkjopddckaglpeakpaepclcljn, eggkanocgddhmamlbiijnphhppkpkmkl}
- AMO: addons.mozilla.org/en-US/firefox/addon/{onetab/reviews, tab-session-manager/reviews, toby-for-tabs/reviews, workona/reviews?score=1, auto-tab-discard/reviews, tabwrangler/reviews, sidebery, simple-tab-groups, tab-stash, tabsync-pro}; addons.mozilla.org/firefox/addon/tab-session-manager/
- Vendors: gettoby.com/pricing; workona.com/pricing; workona.com/help/subscriptions-billing; partizion.io/pricing; tabsoutliner.com; one-tab.com; raindrop.io/pro/buy; github.com/Glench/ExtPay; groups.google.com/g/sessionbuddy-discuss
- Third-party: capterra.com/p/197971/Workona (+/reviews); makerstack.co/reviews/raindrop-io-review; toolradar.com/tools/workona/pricing; superchargebrowser.com/library/toby-alternative (written by a competitor, used for context only); superchargebrowser.com/library/arc-browser-status-2026; techcrunch.com/2026/10/22/arc-browser-sunsets-december-22-as-the-browser-company-doubles-down-on-dia; chromestory.com/2026/06/edge-workspaces-v2-what-changed; learn.microsoft.com/en-us/answers/questions/5825522; chromeunboxed.com/chrome-tab-groups-delete-themselves-after-quit; blog.google/products/chrome/google-chrome-update-september-2024
- Subscription data: revenuecat.com/state-of-subscription-apps-2026 (+ -productivity); adapty.io/state-of-in-app-subscriptions-2026; newsroom.gendigital.com 2021-03-24 fleeceware release; sophos.com/blog/fleeceware-apps-persist-on-the-play-store; dev.to/ktg0215 (extension price points, 2–4% conversion); konabayev.com/blog/extension-monetization-statistics-2026

## Fact check (12 Dec 2026)
Every rival fact above was checked again three ways on 12 Dec 2026: see v2-fact-check-2026-12-12.md. 10 of 17 held as stated. Corrected: Session Buddy's no-sync source, the Arc 72-to-14 tab figure (one reviewer, Chrome vs Arc), and Chrome Tab Organizer (sign-in confirmed; "cloud only" and "US only" are out of date or unsettled). Still one source: Workona's $7/month. Unconfirmed: which cloud Tab Session Manager syncs to.
