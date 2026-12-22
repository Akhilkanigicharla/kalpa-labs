# Tab Lifeboat: features no other tab manager has (research, 19 Dec 2026)

**Method.** I read Chrome Web Store (CWS) and Firefox (AMO) listings, vendor sites, open-source GitHub issues (via the GitHub search API, sorted by thumbs-up) and forum threads on 19 Dec 2026. Some CWS pages came back as stored copies, dated where the fetcher said so.

**Rivals checked for every candidate ("top 8+")**
- OneTab: one-tab.com
- Session Buddy: sessionbuddy.com (stored 19 Dec)
- Toby: gettoby.com
- Workona: workona.com, plus its help pages
- Tab Session Manager: AMO, 170,906 users
- Tabox: CWS, about 30K users, updated 3 Nov 2026
- Tab Manager Plus for Chrome: CWS, about 200K users (stored 25 Oct)
- Tab Wrangler: CWS (stored 25 Oct)
- Partizion: CWS (stored 23 Oct)

**How to read the figures.**
- Store user counts and ratings come from one page each, so treat them as single-source.
- "Unverified" marks a fact I could confirm only once, or not at all.
- Reddit was not searched: this environment's browser blocks it (see wide-search-2026-12-12.md). Demand evidence therefore comes from GitHub, HN, TidBITS, AMO reviews and store install counts.

**Important correction for the share feature now being built.** Two small extensions already do accountless tab-group sharing:
- **GroupShare** (CWS, 140 users, 20 Feb 2026): "Share an entire Chrome Tab Group with a single link… zero backend", with tabs encoded in the hash fragment. https://chromewebstore.google.com/detail/nbfebgkbgmmbldcogeloogcnlobmjfcn
- **Tab Group Share** (390 users): shares a text code. https://chromewebstore.google.com/detail/tab-group-share/ddnmhlcgfenlkimakdeefbafjmifmbmd

So marketing must **not** say "the only tab manager that shares groups without an account or server". The QR and WhatsApp angle is still clear (see #7).

---

## (a) Ranked candidates

Effort assumes MV3, Tab Lifeboat's current permissions (tabs, tabGroups, storage, sidePanel) and no backend. `alarms`, `sidePanel`, `idle`, `storage` and `contextMenus` add no install warning (Chrome permissions list, per advanced-features-2026-12-12.md). `notifications` does add a warning, so use the badge or side panel instead.

| # | Feature | Demand proof | Who already has it (top 8+ and others) | Effort | Policy risk | Free / Pro |
|---|---|---|---|---|---|---|
| 1 | **Scheduled groups**: "Open my *Work* group (name + colour) at 9:00 on weekdays; save and close it at 18:00." | Tab Scheduler with auto open and close: **10,000 users**, 3.8★ (102) [S1]. Morning Coffee Quantum: 1,217 users, 4.5★ (86), last updated 2019 [S2]. Its predecessor Morning Coffee was popular enough for a Wikipedia page [S3]. Scheduled Tab Opener: 222 users [S4]. | **None of the top 8** (each feature list read; none mentions scheduling). Standalone openers (Tab Scheduler, OpenWhen [S5], Scheduled Tab Opener) open URLs but don't mention named or coloured groups or saved sessions. Near-miss: a *different* small "Tab Manager Plus" listing (643 users) sells Pro "Work and personal profiles with scheduled switching… 9 AM / 6 PM" [S6], which is evidence people pay for this. | ~1 day: `chrome.alarms` + `tabs.group` + `tabGroups.update`. Since Chrome 150, alarms persist across restarts and missed alarms fire on wake [S7]. Re-check alarms on startup. | Low | Free: 1 schedule. Pro: unlimited, plus auto save-and-close |
| 2 | **Time-boxed groups / exam focus timer**: a group gets N minutes; when time is up it is **saved to Lifeboat, then closed**, with a countdown on the badge. | Focus tools charge for this: OneTabFocus Pro costs **$24/yr or $39 lifetime** (140 users) [S8]. Arc's auto-archive is the feature people praise most (advanced-features file). Tab Wrangler issue #302, "Absolute timer in days" (8 👍) [G1]. | **None of the top 8.** Tiny tools: Fuse (4 users) "Set timers on tab groups… the tabs close automatically", with no save mentioned [S9]. TabCycle ages groups green→red→gone, with no restore mentioned [S10]. OneTabFocus hides tabs during a session instead of saving them [S8]. | ~1 day: alarms, badge, existing save code | Low | Free: 25/50-min presets. Pro: custom times and "auto-save into a named session" |
| 3 | **Reading checklist per saved group**: tick tabs as done, a "7/12 read" progress bar, auto-tick when opened, and a "share my progress" text. | NiceTab issue #354 (Jul 2026), which translates as: "when restoring tabs, add an option to mark opened tabs as 'read'" [G2]. HN: "it helps me keep track of what i have not read yet" (em-bee) [F1]. TidBITS reader: "Multiple reading lists would be really helpful" (Jul 2025) [F2]. | **None of the top 8.** Workona's tasks are separate to-dos, not tab marks [S11]. Chrome's built-in Reading List has read/unread, but it is one global list, not per group. KeepTabs (8 users) has "Mark as Read" [S12]. OneTab's site mentions "tasks" with no details [S13], so re-check before claiming. | <1 day (storage flag per tab) | Low | Free: checkboxes. Pro: progress stats and streaks |
| 4 | **Starter Packs gallery**: ready-made groups ("UPSC daily reading", "Job hunt India", "Learn Python") imported in one tap, plus "publish yours" via the share link. | Indirect only. Workona built "Space Templates", which it calls "a premium feature" and which can be shared only "with your team" [S14]. The rise of share links (Toby, Workona, Chrome shared groups) shows people pass link sets around. **No direct user quote found (unverified demand).** | **No public gallery found** at any of the top 8. Toby's /collections page is a feature page, not a gallery [S15]. Raindrop has per-user public pages, not a tab-group gallery [S16]. | ~1 day: a static JSON file on Netlify or GitHub Pages (send a CORS header) + import | Low. Remote **data** (JSON) is not remote code [S17]. Packs need manual review before listing. | Free (growth loop). Packs can link to Kalpa exam kits |
| 5 | **Session diff**: "What changed since 9 am?" Shows tabs added, closed and moved, with **restore only the lost ones**. | Data loss is the #1 complaint across 7 rivals (competitors-2026-12-12.md). Example: OneTab 1★ "after the latest update, I've lost ALL my sessions" (29 Nov 2026, AMO). TSM reviewers ask to update or overwrite autosaves instead of piling them up [F3]. | **None of the top 8.** Session Buddy can "view and restore tabs as they were at a past time" [S13b], which is a time travel, not a diff. VNCNT Sessionry (Firefox, 0 users, 11 Dec 2026) shows each version's "what was added or closed" [S18]. | ~1 day, built on existing snapshots | Low | Pro |
| 6 | **Dead-link rescue**: a saved tab that no longer loads gets an "Open archived copy" link (Wayback), plus an optional "Archive this group now". | Pew: **38% of webpages from 2013 are gone**, versus 8% from 2023 [S19]. HN: "i wish each tab would save at least one cached version" (em-bee) [F1]. | **No tab manager found.** Standalone Wayback extensions archive single pages [S20]. Browsing Session Archiver keeps snapshots locally only [S21]. | <1 day. Opening `web.archive.org/web/<url>` in a tab needs no new permission; the Wayback "latest capture" redirect is **unverified**. Archiving only on the user's click. | Low–medium: URLs go to the Internet Archive, so it must be opt-in with a privacy-policy line | Pro |
| 7 | **Whole group to phone by QR** (no app, no sign-in, works on iPhone Safari too) | Fits the share feature already being built. HN: "I never close tabs… on mobile, since the UI just buries them" [F1]. | QR for **one page** exists: Chrome's own QR, Tab2QR (540 users, updated 2023), QR Tab Sync (4 users) [S22, S23]. GroupShare has a link but no QR [S24]. Chrome's synced tab groups need the **same Google account** on the phone [S25]. **No whole-group QR found.** | Part of the share build. A QR holds at most about 2.9 KB, so cap the tabs or fall back to the link. | Low | Free (viral) |
| 8 | **"Tab Wrapped 2026"**: a shareable year card (tabs saved, crashes rescued, groups shared), carrying the referral link | Wrapped-style cards spread: Spotify Wrapped 2025 hit 200M users in its first day [S26] (TechCrunch, and MBW reports a 19% rise). The timing is right (December). | **None of the top 8.** Tab Black Hole (138 users) has a weekly "Your week on one card" [S27]. | ~1 day, all local counters. Render with canvas, no remote code. | Low. Must make no inflated RAM claims; label estimates. | Free |
| 9 | **Printable handout**: a group as a PDF with a QR code beside each link (tuition, teachers, offices) | Weak (no quote found). | PDF of tabs: Super Tab Exporter (314 users) [S28]. HTML export: Session Buddy. **No per-link QR found.** | <1 day (print CSS + bundled QR library) | Low | Free |
| 10 | **Panic button that saves**: one key saves everything to Lifeboat and closes it; the same key restores. | Hide Tabs (Panic Button) has **9,000 users but a 1.8★ rating (27)** [S29], so demand is there and users are unhappy. | **Not unique** (that extension exists, and OneTab does the same thing in effect). Don't claim "only". | Hours (`commands`) | Low | Free |
| 11 | **Live share through your own Google Drive**: the friend's copy updates when you change the group | Toby and Workona live links prove the value but need their account and servers [T1/W2 in share-referral file] | None found doing it on the *user's own* Drive | 2–3 days. **Feasibility unverified** (drive.file plus anyone-with-link, and a viewer page) | Medium | Pro, later |

**Dropped, because a rival already has them:**
- Tab budget with RAM stats: Tab Black Hole [S27], Tab Manager Plus "Limit open tabs" [S30], xTab.
- Password-locked sessions: Save Tabs [S31].
- Duplicate merge: Tab Manager Plus [S30].
- "Restore yesterday": Session Buddy history [S13b].
- Per-group notes: Toby and TabTaskTick.
- Offline use: all local managers already work offline.

**GitHub signals worth noting** (thumbs-up counts on 19 Dec 2026):
- TSM #587 "Moving tabs between sessions" (13).
- TSM #27 "Preserve Tab History" (12). This is not possible in Chrome: no API restores back/forward history.
- Tab Wrangler #278 "tab pressure" closing, i.e. close only when the tab count is high (6).
- Sidebery #2327 split view (78). Chrome 155 split-view API, see the advanced-features file.

## Pricing context

| Rival | What they charge for | Price |
|---|---|---|
| Toby | Unlimited tabs over 60, dedupe, AI | $6/mo or $54/yr (12 Dec file) |
| Workona | Unlimited spaces, backups; Space Templates are premium [S14] | Team $12/user/mo; Pro ~$7/mo (Capterra, unverified) |
| Tabs Outliner | Drive backup, shortcuts | $15 one-time |
| OneTabFocus | Pomodoro and focus blocks | $2/mo billed yearly ($24) or $39 lifetime [S8] |
| Tab Manager Plus (643-user listing) | Scheduled 9/6 switching, RAM saver, sync | Pro price not shown [S6] |
| Tabox | AI actions, collaboration | Pro, price not shown [S32] |
| Rabbitpair VertiTab | Vertical tabs | $29.99/yr or $69 lifetime (12 Dec file) |
| Raindrop.io | Full-text search, backups | $38/yr |

Tab Lifeboat ($1.99/wk, $2.99/mo, $12 lifetime) undercuts all of these. Features #1, #2, #5 and #6 are good Pro reasons because rivals already charge for scheduling and focus (#1 and #2).

---

## (b) "Only in Tab Lifeboat": marketing claims I could check (19 Dec 2026)

Use only after the feature ships, and re-check rivals on launch day. Safe wording: **"We couldn't find another tab manager that…"**, or "First in its class (as of Dec 2026)". Avoid a bare "only".

1. **Scheduled tab groups.** "We couldn't find another tab-session manager that reopens your saved, coloured tab groups on a schedule, for example Work at 9 am on weekdays."
   - Checked: OneTab, Session Buddy, Toby, Workona, Tab Session Manager, Tabox, Tab Manager Plus (200K), Tab Wrangler, Partizion. None lists it.
   - Caution: standalone URL schedulers exist [S1, S4, S5], and a 643-user "Tab Manager Plus" switches *profiles* on a schedule [S6]. Say "tab groups", not "tabs".
2. **Focus timer that saves, never loses.** "When your study timer ends, the group is saved to your Lifeboat, not lost."
   - Fuse (4 users) closes timed groups without saving [S9], and OneTabFocus hides tabs rather than saving them [S8].
   - Wording: "the only focus timer we found that saves the group first."
3. **Session diff.** "See exactly which tabs vanished since this morning, and bring back only those."
   - None of the top 8 has it. A 0-user Firefox add-on (VNCNT Sessionry) shows per-version adds and closes [S18], so say "on Chrome".
4. **Dead-link rescue.** "Saved a page that has since disappeared? Open the archived copy in one tap."
   - No tab manager found [S20, S21].
   - Cite the Pew figure as Pew's: "38% of pages from 2013 are gone" [S19].
5. **Whole tab group to any phone by QR, without sign-in.** "We couldn't find another tab manager that turns a whole group into one QR code."
   - Single-page QR tools and Chrome's QR exist [S22, S23], so say "whole group".
   - **Do not** claim "no server / no account sharing is unique": GroupShare does that [S24].
6. **Reading checklist on saved groups.** "Tick off tabs as you read them, with progress per group."
   - Caution: Chrome's own Reading List has read/unread, KeepTabs (8 users) marks read [S12], and OneTab mentions "tasks" [S13]. Use "per tab group, with progress", and only after re-checking OneTab.
7. **Starter Packs.** "Ready-made tab groups for exams and job hunts, free to import."
   - Workona's templates are premium and team-only [S14], and no public gallery was found. Safe as "free public library of tab-group packs".

Never claim: "only tab manager with sharing", "no-server sharing", "tab limits", "panic button", "password lock", or exact RAM saved without measurement.

---

## (c) Sources (all read 19 Dec 2026 unless a stored-copy date is shown)

- S1 Tab Scheduler with auto open and close: https://chromewebstore.google.com/detail/tab-scheduler-with-auto-o/dhpkakcoddfplipjgbhklfgomilbecnj (stored 4 Oct 2026)
- S2 Morning Coffee Quantum: https://addons.mozilla.org/en-US/firefox/addon/morning-coffee-quantum/
- S3 https://en.wikipedia.org/wiki/Morning_Coffee_(Firefox_extension)
- S4 Scheduled Tab Opener: https://chromewebstore.google.com/detail/hodoeenammclpfhloolbdhfamlcnpbcp
- S5 OpenWhen: https://chromewebstore.google.com/detail/openwhen/egcdipfkfhcjpkajpeijkficjmkfgcei. Also Tab Scheduler: Auto Open & Close (124 users): https://chromewebstore.google.com/detail/tab-scheduler-auto-open-c/aammlbcjbdfgkhahkgabdhkhhmjmcjkd
- S6 Tab Manager Plus (643 users): https://chromewebstore.google.com/detail/tab-manager-plus/pdimbjllbpmcpojgiaccdhpmbeggadmm?hl=en
- S7 chrome.alarms: https://developer.chrome.com/docs/extensions/reference/api/alarms
- S8 OneTabFocus: https://chromewebstore.google.com/detail/bjokjemhbfjjfkfojmdbabmoepooooif
- S9 Fuse: https://chromewebstore.google.com/detail/fuse/lghcobncbnjjfockbgoalheeiohonpah
- S10 TabCycle: https://chromewebstore.google.com/detail/tabcycle/ijiemkhlkipgfijmjhbpnefofhkpecil
- S11 Workona tasks: https://workona.com/help/tasks
- S12 KeepTabs: https://chromewebstore.google.com/detail/keeptabs/bkcjhaiokmhmihfbplcogcpjmoeejiaj
- S13 OneTab: https://www.one-tab.com/
- S13b Session Buddy: https://sessionbuddy.com/ (stored 19 Dec)
- S14 Workona Space Templates: https://workona.com/help/space-templates
- S15 https://www.gettoby.com/collections and https://gettoby.com/
- S16 Raindrop public page: https://help.raindrop.io/public-page (title only, unverified)
- S17 Remote code vs data: https://developer.chrome.com/docs/extensions/develop/migrate/remote-hosted-code
- S18 VNCNT Sessionry: https://addons.mozilla.org/firefox/addon/vncnt-sessionry/
- S19 Pew, "When Online Content Disappears" (17 May 2024): https://www.pewresearch.org/data-labs/2024/05/17/when-online-content-disappears/
- S20 Autosave to Wayback Machine: https://chrome.google.com/webstore/detail/autosave-to-wayback-machi/defmcmdgnplidnoilmeleeglnmjkalnk (stored copy)
- S21 Browsing Session Archiver: https://addons.mozilla.org/en-US/firefox/addon/browsing-session-archiver/
- S22 Tab2QR: https://chromewebstore.google.com/detail/tab2qr/mkfcgekjddmlceifimndhbliepfgnogo
- S23 QR Tab Sync: https://chromewebstore.google.com/detail/kbelkmeicifegaacjgljenbpbhnecfep
- S24 GroupShare: https://chromewebstore.google.com/detail/nbfebgkbgmmbldcogeloogcnlobmjfcn
- S25 Google, tab-group sync (10 Sep 2024, then "coming soon"): https://blog.google/products/chrome/google-chrome-update-september-2024/
- S26 TechCrunch, Spotify Wrapped 2025 (4 Dec 2025): https://techcrunch.com/2025/12/04/spotify-says-wrapped-2025-is-its-biggest-yet-with-200m-users-in-its-first-day. Also https://www.musicbusinessworldwide.com/spotify-wrapped-campaign-hit-200m-engaged-users-in-24-hours-a-19-yoy-increase
- S27 Tab Black Hole: https://chromewebstore.google.com/detail/tab-black-hole-tab-limit/kdjljmhpekmmmipeffindanjbblgpngo
- S28 Super Tab Exporter: https://chromewebstore.google.com/detail/npoabfojonhjmikgfnohlbngoahdcoah
- S29 Hide Tabs (Panic Button): https://chromewebstore.google.com/detail/hide-tabs-panic-button/cbaflamlbiffgoclkalmhboabeohfoke
- S30 Tab Manager Plus for Chrome (200K): https://chromewebstore.google.com/detail/tab-manager-plus-for-chro/cnkdjjdmfiffagllbiiilooaoofcoeff (stored 25 Oct)
- S31 Save Tabs, Browser Session Manager: https://addons.mozilla.org/addon/save-browser-tabs/
- S32 Tabox: https://chromewebstore.google.com/detail/tabox-save-and-share-tab/bdbliblipiempfdkkkjohnecmeknnpoa <!-- trufflehog:ignore (a public Chrome Web Store extension id, not a secret) -->
- Rival feature lists also checked:
  - Tab Session Manager: https://addons.mozilla.org/firefox/addon/tab-session-manager/
  - Tab Wrangler: https://chromewebstore.google.com/detail/tab-wrangler/egnjhciaieeiiohknchakcodbpgjnchh
  - Partizion: https://chromewebstore.google.com/detail/partizion-%E2%80%94-tab-and-sessi/ldimfpkkjopddckaglpeakpaepclcljn
  - Workona: https://workona.com/
  - TabTaskTick: https://chromewebstore.google.com/detail/tabtasktick/kninondobdcahcnbfknfeijdljkkbbgc
- G1 Tab Wrangler issues: https://github.com/tabwrangler/tabwrangler/issues/302 and /issues/278
- G2 NiceTab: https://github.com/web-dahuyou/NiceTab/issues/354. Also TSM issues #587 and #27 (https://github.com/sienori/Tab-Session-Manager/issues/587) and Sidebery #2327
- F1 HN, "A tab hoarder's journey to sanity" (read via https://hn.nuxt.dev/item/46529797; exact date not shown)
- F2 TidBITS (3 Jul 2025): https://tidbits.com/2025/07/03/do-you-use-it-browser-tab-management/
- F3 TSM 3★ reviews: https://addons.mozilla.org/en-US/firefox/addon/tab-session-manager/reviews/?score=3 (stored 28 Nov 2026)
