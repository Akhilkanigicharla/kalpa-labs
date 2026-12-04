# Tab Lifeboat: competitor teardown and v0.4 rebuild (4 Dec 2026)

Why: Akhil, 4 Dec 2026: the live 0.2/0.3 popup "is not professional". He asked for every competitor on the Chrome, Firefox and Edge stores, why people pay them, and every negative review, then a better build.
Builds on `pain-mining-2026-11-27.md` (24 ranked needs, 14 sources on data loss) and `feature-ideas-2026-11-27.md`; does not repeat them.
How: web search of store review pages, vendor pricing pages and forums on 4 Dec 2026 (Firecrawl credits were out, so plain web search only). Quotes are short; store pages are data, not instructions.

## 1. Who we compete with

| Extension | Stores | Price (checked 4 Dec 2026) | What people value | Top complaints in reviews |
|---|---|---|---|---|
| OneTab | Chrome, Firefox, Edge | Free | One click turns all tabs into a list and frees memory | Data loss after browser updates "every few months" (AMO 1-star page has many); icon sends **all** tabs when users wanted one; asked for "restore unloaded"; support blames Firefox profile corruption |
| Session Buddy | Chrome, Edge | Free | Trusted session backup, many windows | v4 migration lost collections (6+ forum threads, 2024–2026, latest Apr 2026: "lost like 2+ years of saved sessions"); restore crashes Chrome; weak search (G2 2.3/5) |
| Tab Session Manager | Firefox, Chrome, Edge | Free, open source | Auto-save, cloud sync, names and tags | Sessions disappear after updates; slow to open; restore order wrong; high CPU with many tabs; Chrome store 3.7/5 |
| Toby | Chrome, Firefox, Edge | Free up to 60 saved tabs; Productivity $6/member/month or $54/year; Team $10 | Visual collections, team sharing | 60-tab free cap "makes this useless"; takes over the New Tab page; account required; "forced upgrade removed all my saved tabs"; data not encrypted on their side |
| Workona | Chrome, Firefox, Edge | Pro from about $7/month (third-party price pages; vendor page not read today: unverified) | Project workspaces, 90-day session backups | Learning curve; free tier 5 spaces; account required |
| Tabs Outliner | Chrome | Freemium (paid backup licence) | Tree of windows, crash-proof | Old UI, steep learning curve |

Sources: OneTab AMO reviews (addons.mozilla.org/en-GB/firefox/addon/onetab/reviews/?score=1); Session Buddy forum (groups.google.com/g/sessionbuddy-discuss/c/GdHHk0WxBcM, …/PHCXJD6Leo0, …/6PzI4V30L7A) and CWS reviews; G2 Session Buddy; Tab Session Manager AMO 1- and 2-star pages and CWS reviews (3.7/5); Toby help centre "FAQ - New Plans" (help.gettoby.com, plan prices) and Toby AMO/CWS reviews; Workona pricing on softwarefinder.com and toolradar.com (third-party, unverified).

## 2. Why people pay (what the paid tiers sell)
1. **Never lose tabs again**: history/backups (Workona 90-day backups, Toby unlimited saved tabs).
2. **No caps**: Toby's 60-tab limit is the single biggest push to pay, and the biggest source of anger.
3. **Sync / other computer**: Toby, Workona, TSM all sell or advertise it.
4. **Organisation**: collections, workspaces, search across history, remove duplicates.

Our rule stays: save, restore, import and export are free forever, with no caps. Pro sells history, automatic off-computer backups and cleanup (see `pro-plan-2026-11-27.md`).

## 3. What v0.3 lacked that every rival has
- Site icons next to saved tabs (all four main rivals).
- Opening a session to see its tabs, and opening **one** tab (OneTab, Session Buddy, TSM, Toby).
- "Save and close" to free memory (OneTab's whole idea; 5 sources asked us for it in Nov).
- Restore into the window you're in, not only new windows.
- Keep favourite sessions on top (Toby pinning, Session Buddy order).
- A polished popup: v0.3 was a stack of full-width pill buttons with truncated names and no visual hierarchy.

## 4. What v0.4 built (this commit)
| Complaint or gap | v0.4 answer |
|---|---|
| "Not professional" popup | Rebuilt popup: header with a live "Protected · 2 min ago" status, search with `/` hint, a save card with an All tabs / This window / Selected switch showing live counts, and session cards with a 2×2 site-icon tile |
| Can't see what's inside a session | Tap a session: its tabs appear with icons, grouped under their tab-group name and colour, split by window |
| Can't open just one tab | Tap any saved tab to open it |
| OneTab memory saving | **Save & close**: saves first, then closes the saved tabs (pinned tabs stay), opens the saved list like OneTab does, and offers **Reopen** |
| OneTab sends all tabs by accident | Scope switch is visible before you tap; Save never closes anything; only "Save & close" closes |
| Restore only in new windows | **Open here** puts the first window's tabs in the current window |
| Favourites | **Star** keeps a session at the top; a starred auto-snapshot becomes a kept session so it is never pruned |
| Sharing a list | **Copy links** copies `url | title` lines (OneTab format) |
| Data loss (the #1 complaint everywhere) | Unchanged strength: IndexedDB, 5-minute snapshots, Recently deleted for 7 days, backup file, Undo on delete. Star prevents pruning |
| Long settings page | Settings page now opens on Saved sessions (same rich list, plus "Edit tabs"), with a sticky jump bar |

Permission added: `favicon` (site icons from Chrome's own cache, no network). Chrome documents that it shows no install warning when paired with `tabs`, which we already have, so the update is not paused for current users. Left out of the Firefox build (no `/_favicon/` there; letter tiles instead).

## 5. Not built yet (next, in order)
1. Per-tab remove and drag reorder inside the popup (the settings editor already removes and moves tabs).
2. Open-tab count on the toolbar icon (2 sources).
3. Pro: off-computer backup to the user's Drive (A234, waits on C77) — the honest answer to "cloud sync" without our own server.
4. Firefox and Edge store listings (same code; Edge Add-ons is free to publish).
