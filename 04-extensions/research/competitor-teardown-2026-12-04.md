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

## 6. Wider market pass (4 Dec 2026, 17:30 IST, after Akhil asked for "all the competitors")

| Extension | Store numbers (store page or search snippet, 4 Dec 2026) | Fresh complaint found | Tab Lifeboat 0.5.1 answer |
|---|---|---|---|
| OneTab | Chrome: 2,000,000 users, 4.5 (14.3K ratings); Edge: 500,000+ users | Its own background process at about 450 MB; duplicate right-click entries piling up; one click sends **all** tabs | No always-on page (service worker sleeps); menus rebuilt with removeAll on install; scope switch shown before you save |
| OneTab Plus (clone) | Chrome: 30,000 users, 4.4 (248) | "cheap clone" | Original code, own design |
| better-onetab | Chrome: 20,000 users, 3.4 (185) | Low rating | — |
| Workona | Chrome: 200,000 users, 4.7 (3.7K); G2 says "over half a million users" | Top memory/CPU hog in Task Manager; >5 spaces needs $7/month and the listing didn't say so; slow, duplicates tabs | Free has no caps; prices shown up front in settings; load test 14,491 tabs: popup in ~0.3 s |
| Session Buddy | 1M+ users; rating reported as 4.7 and 4.0 by two vendor blogs (conflict: check the store page) | v4 lost collections; no tab-group support (groups lost on restore) | Groups restored with name, colour, collapsed state |
| Tab Session Manager | Firefox ~1,190 reviews; Chrome 3.7 | "Open" button stops working after a while; auto-backup silently stopped | Stale-snapshot warning heals itself and shows "!" on the icon |
| Sidebery (Firefox) | ~1,050 reviews on AMO | Doesn't remember tab locations after restart; "turned the structure into mush" | Restore keeps window split, order, pins and groups |
| TabXpert | Edge: 3,000+ users | — | Same import idea (we import OneTab, Session Buddy, Toby, Pocket, Edge, bookmarks) |

Sources: Chrome Web Store listings for OneTab, OneTab Plus, better-onetab, Workona; Edge Add-ons listings for OneTab and TabXpert; AMO review pages for Workona, Tab Session Manager, Sidebery; northlabapps.com, rabbitpair.com, superchargebrowser.com and supasidebar.com (vendor blogs, weak evidence, used only for Session Buddy's size and missing tab groups).

### Bugs found in our own 0.5.0 by the line-by-line audit (fixed in 0.5.1)
1. **History would balloon:** during the Pro trial a snapshot every 5 minutes was kept for 90 days (≈26,000 copies of every tab). Now: only stored when tabs changed, then thinned (all of the last 2 h, hourly for 2 days, daily to 90 days; ≤ ~160). Load test: 301 → 49 kept.
2. **Lost usage counts:** several events written at once overwrote each other in storage. Now written one at a time.
3. **Auto snapshots buried saved sessions** in the list. Now folded under "Automatic snapshots · newest of N".
4. **Star skipped the edit safety checks** (no updatedAt stamp). Now goes through the same edit path as rename.
5. **Opened rows snapped shut** after Star/Rename/Undo. Now they stay open.
6. **Rename cut names at 80 characters** while saving allowed 200. Now 200 everywhere.
7. **The "select tabs" tip stuck** after switching back to "All tabs". Fixed.
8. **Menu and keyboard-shortcut saves weren't counted** in insights; restores/deletes were all labelled "popup". Fixed.

## 7. Worldwide pass (4 Dec 2026, 20:00 IST; Akhil: "most of our downloads are in Romania, pick features for the whole world")
- Real feedback sources checked: `store/reviews.json` is empty; the Chrome Web Store reviews page can't be fetched by tools (robots); PostHog has no user events yet (0.5+ not uploaded). So there is no user feedback to act on yet; 0.6 is the first version that can collect it.
- Built in 0.6.0: full Romanian interface (popup, settings, feedback; ~330 strings, 3 plural forms, numbers like 14.491); language picker (Auto / English / Română); store name + description in en, ro, es, pt_BR, de, fr, hi; euro prices across Europe (€2.99 / €19 / €24: Akhil to confirm); numbers and dates no longer in Indian format for everyone; backup day label uses the person's own time zone (was fixed to India time); right-click menu in the browser's language.
- Not done: other interface languages (es, de, fr, pt, hi need one dictionary file each); Romanian privacy policy and uninstall page; a native Romanian speaker should read the text once.

## 8. Version 0.7.0: independent review and languages (4 Dec 2026, late)
A fresh reviewer with no context read the code and reported 11 defects; all 11 are fixed and each has a test.
| # | Defect found | Fix | Test |
|---|---|---|---|
| 1 | Save & close could close tabs that cannot be reopened (chrome://, local files) or that opened meanwhile | closes only tabs that were stored, are web pages, unpinned and not ours | review.e2e, v05.test |
| 2 | "Open N anyway" reopened the whole session | opens only the pages skipped the first time, in the same place | review.e2e |
| 3 | Translation layer could rewrite a user's own group or session name | names and addresses are never translated; catch-all patterns need translatable parts | v05.test |
| 4 | Change detection skipped a snapshot after the last one was edited | compares against the stored snapshot only while it is still an untouched auto one | vitest |
| 5 | Usage counts were queued before consent and sent after "yes" | nothing is recorded until yes | screens.e2e, review.e2e |
| 6 | Feedback after opting out still carried the old random id | id is deleted on "no" | vitest |
| 7 | Pro cleanup could close private-window or unrestorable tabs | normal windows, restorable pages only | vitest |
| 8 | Rename field sat inside a button | placed beside it | a11y.e2e |
| 9 | Star and quick rename replaced the editor's Undo | they no longer take the undo slot | vitest |
| 10 | Old records without `groups` could break counts | completed on read | v05.test |
| 11 | Fixed label on Restore hid its changing text from screen readers | label removed | a11y.e2e |

Also found while testing as a customer: the goodbye form stayed on screen after "Send" (CSS overrode `hidden`); fixed and guarded in bye.e2e.
Not confirmed either way (reviewer's open notes, to check before the Depth tick A90): size limit of the daily backup `data:` URL with very large libraries; order of the restore banner vs the first snapshot at startup.
Languages: interface in en, ro, es, de, fr, pt, hi (349 strings each, completeness test + a guard on key order). All six translations were written by Claude and are **not read by a native speaker yet**.
