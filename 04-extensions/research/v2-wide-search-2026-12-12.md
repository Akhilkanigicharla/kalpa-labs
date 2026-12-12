# Tab Lifeboat: wide rival search (second pass)

Read date for every source: 12 Dec 2026, unless a line says otherwise. "1 src" means only one source confirmed the fact. "Stored copy" means the fetch tool served a cached page, with the date it gave.

## 1. Microsoft Edge Add-ons (search "tab manager", sorted by most installed)

| Extension | Users | Rating | Price |
|---|---|---|---|
| Tab Session Manager | 67,000+ | 3.7 (80) | Free |
| Workona | 34,000+ | 4.4 (102) | Freemium. Edge build last updated 4 Sep 2024 |
| TabXpert | 3,488 | 4.1 (33) | Pricing page not readable. Has cloud sync and backups |
| Tabox | not read | 4.1 (15) | not found |
| tabExtend | not read | 4.0 (20) | Pro $8/mo (SaaSworthy, data from Dec 2023, 1 src, stale) |

Sources: https://microsoftedge.microsoft.com/addons/search/tab%20manager?hl=en-US&sortBy=Install, and each listing's detail page.

## 2. Firefox Add-ons (not in the earlier list)

| Add-on | Users | Rating | Price | Notes |
|---|---|---|---|---|
| Simple Tab Groups | 62,331 | 4.0 (1,870) | Free | Last update 7 Apr 2025 (stored copy, 2 Dec) |
| Sidebery | 56,097 | 4.7 (1,086) | Free, MIT | Firefox "Recommended" badge |
| Tab Stash | 40,635 | 4.6 (611) | Free | Optional sponsorship |
| Session Sync | 6,325 | 4.5 (240) | Free | Sessions stored as bookmarks |
| Panorama Tab Groups | 3,517 | 4.4 (269) | Free | Not updated since 2020 |
| Super Session Manager | 61 | 5.0 (2) | Has Pro tier (price not shown) | Stored copy, 25 Oct 2026 |

Source: each listing at https://addons.mozilla.org/firefox/addon/{sidebery, simple-tab-groups, tab-stash, session-sync, super-session-manager}/ and /addon/panorama-tab-groups

## 3. Product Hunt (2024–2026)

| Product | Launch | Points | Pricing |
|---|---|---|---|
| Side Space (AI vertical tabs) | 16 Nov 2024; 2.0 on 22 Nov 2025 | Unlabelled counts (39/34). Reached #2 Product of the Day (Indie Hackers, 1 src) | Free plus paid and lifetime plans; amounts not found |
| VertiTab / Rabbitpair | Jul 2024, Dec 2025, May 2026 | Unlabelled counts | $29.99/yr, $69 lifetime (rabbitpair.com/en/pricing) |
| TabMaster | 11 Mar 2025 | 10 | Not shown on PH. tabmaster.app sells a $9.99 lifetime licence, but I couldn't confirm it's the same product |
| Tabwise | 25 Aug 2025 | 7 | Not shown |
| Tab Harbor (saves tabs to Notion) | 28 Dec 2025 | 2 | Not shown |
| TabForge | 2026 | 1 | "Free options" |

Every launch was small. No tab manager launched in 2024–2026 reached 100+ points.

## 4. Reddit: NOT DONE

reddit.com is on this cloud browser's blocked-site list. The search tool's Reddit domain filter returned an error, and plain searches returned no Reddit threads. I did not try a mirror, and no Chrome was available to try. I have no quotes, and I have not replaced them with quotes from rival blogs. The owner could search Reddit on his own device (for example r/chrome_extensions, "tab manager") to fill this in.

## 5. GitHub (stars from the GitHub search API; "last push" = latest push date, close to the last commit)

| Repo | Stars | Last push | Licence |
|---|---|---|---|
| mbnuqw/sidebery | 4,795 | 29 Nov 2026 | MIT |
| sienori/Tab-Session-Manager | 2,508 | 17 Aug 2026 | MPL-2.0 |
| Drive4ik/simple-tab-groups | 1,404 | 7 Nov 2026 | MPL-2.0 |
| josh-berry/tab-stash | 1,121 | 15 Nov 2026 | MPL-2.0 |
| web-dahuyou/NiceTab (OneTab/Toby/Session Buddy replacement) | 820 | 6 Dec 2026 | GPL-3.0 |
| furybee/chrome-tab-modifier ("Tabee") | 706 | 5 Dec 2026 | MIT |
| tabwrangler/tabwrangler | 674 | 9 Dec 2026 | GPL-3.0 |

## 6. Rivals cheaper than ours, and evidence that anyone pays

| Product | Price | Evidence of paying users |
|---|---|---|
| Uncluttr (sidebar tab manager) | $4.16/mo, billed yearly | Stripe-verified: 2 active subscriptions, $100 all-time (trustmrr.com/startup/uncluttr) |
| TabFolio (AI tab grouping) | not stated | 4 active subscriptions. $16 MRR snapshot vs $0 verified: the page contradicts itself |
| Side Space | not stated | 100+ paid users and $2.5K revenue, self-reported 24 Nov 2024 (Indie Hackers, 1 src, stored copy) |
| Nest | $4/mo or $36/yr | None found. A search snippet said $9/mo, but the pricing page says $4 |
| Tag my Tab | $4.99 once | None found |
| TabVault | $5 once (Gumroad) | 4 users on the Chrome Web Store |
| Tab Manager Pro | $4.99/mo | 0 ratings |
| TabMaster (tabmaster.app) | $9.99 lifetime | None ("100+ tab users" is marketing copy) |
| SuperchargeBrowser Pro | $29 lifetime at launch, then $24/yr or $58 | Not on sale yet. The free version has 34K weekly users |

No rival priced below our $19 lifetime showed real sales. Stripe-verified small tab managers at about $4/mo have 2–4 subscribers each.

## 7. Features in these rivals that aren't in Tab Lifeboat's listed features

- **Rules that act on URLs:** Sidebery moves tabs to a panel by URL. TabMaster adds tabs to groups by URL rules. Tabee renames or re-icons tabs by URL.
- **Firefox container integration:** Sidebery and Simple Tab Groups.
- **Tree-style tabs:** Sidebery, VertiTab, Forest.
- **Sessions saved as browser bookmarks,** so they sync for free through the browser's own sync: Tab Stash, Session Sync.
- **Tags and notes:** tag-based sessions (TabXpert, Tab Session Manager), dated comments on tabs (Tag my Tab), notes and reminders (tabExtend).
- **Scheduled sessions** that open on a timer: Nest.
- **Duplicate-tab finder and regex/fuzzy search:** Tab Manager Pro, TabForge, Super Session Manager.
- **Sharing a session or collection as a page:** Tabox, Super Session Manager.
- **Locked, favourite or temporary sessions, session stats, URL cleanup:** Super Session Manager.
- **Export to Markdown or rich text:** Tab Stash.
- **AI grouping with your own API key, and natural-language commands:** Side Space, VertiTab.
- **System-wide hotkey and tab thumbnails:** TabMaster.
- **Language count:** Tab Session Manager 34, Super Session Manager 21, TabXpert 17, against our 6.
- **Restoring Edge tab groups** is a reported pain point. In a 5-star Edge review (22 May 2026), the user says other tools failed to restore groups. Worth testing Tab Lifeboat on Edge.

## Lowest prices that sell (verdict)

- The paid tab managers with real traction (Toby, Workona, Side Space, Tabs Outliner) all charge $6/mo or more, or $15+ once.
- Cheap one-time prices ($4.99–$9.99) exist, but none showed evidence of sales.
- Our $3.99/mo matches Nest ($4) and Uncluttr ($4.16), which are the lowest monthly prices found.
- $1.99/week works out to about $8.60/mo. That is above every monthly price found here except tabExtend's stale $8. It is the one price point that stands out as high.
