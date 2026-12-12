# Tab Lifeboat 2.0 (12 Dec 2026)

Akhil asked (12 Dec 2026, 18:32 IST): three prices (weekly "like 2 or 1", monthly, lifetime), more features, a detailed
competitor study, and a solid new version with Google backup. Research: `research/v2-competitors-2026-12-12.md` and
`research/v2-oss-payments-drive-2026-12-12.md` (every figure has a source and read date).

## What the research says (short)
- **Losing saved tabs is the #1 complaint** in seven rivals' reviews (OneTab 29 Nov 2026, Session Buddy Apr 2026,
  Tab Session Manager Dec 2026, Workona, Edge Workspaces, Chrome saved groups, OneTab Plus). So 2.0 sells proof that
  backups work, not more buttons.
- **Nobody sells a weekly plan** for a tab manager. Weekly billing is a mobile-app pattern (Adapty: weekly 55.5% of app
  revenue 2025; day-380 retention 5.5% weekly vs 19.9% annual). Fixed fees per payment eat small weekly prices:
  on Dodo's rates $1.99/week loses about 26% to fees, $2.99 about 20%, $3.99 about 16%.
- **Arc stops working on 22 Dec 2026**; its export is a Markdown file, one section per Space. No rival advertises
  importing it.
- **Payments from India:** Lemon Squeezy closed new sign-ups (16 Nov 2026); Stripe is invite-only in India (so
  ExtensionPay is out). Dodo Payments (merchant of record, takes Indian sole proprietors, licence keys built in) is the
  first pick; weekly billing is in its API but not its dashboard docs, so test it before selling weekly. Polar.sh is the
  backup. Razorpay supports weekly but is not merchant of record (foreign sales tax is ours).

## What 2.0 adds
| Feature | Why | Where |
|---|---|---|
| Weekly / Monthly / Lifetime plans | Akhil's ask | `lib/licence.ts` (kind `week`, 2-day grace), `lib/feedback.ts` PRICES, options price cards |
| Backup check after every Drive upload | #1 complaint is lost tabs; a backup counts only once it was downloaded, opened and matched byte for byte | `lib/drive.ts` `verifyBackup`, "Check my backup" button |
| Passphrase-locked Drive backups (AES-256-GCM, PBKDF2-SHA-256 600,000) | privacy: not even Google or Kalpa Labs can read them | `lib/vault.ts`, "Lock backups with a passphrase" |
| Google Drive backup on Edge, Brave, Opera, Vivaldi | Edge has no `getAuthToken`; `launchWebAuthFlow` instead | `lib/oauth.ts`, `entrypoints/background.ts` |
| Arc and Markdown import | Arc dies 22 Dec 2026; Notion/Obsidian lists too | `lib/importers.ts` `parseMarkdown` |

Free stays as it is (unlimited saving, restoring, imports, last 3 snapshots, backup file). Old yearly keys still work.

## Prices (approved by Akhil 12 Dec 2026, 19:28 IST; one line each in `lib/feedback.ts`)
| Plan | USD | EUR | INR |
|---|---|---|---|
| Weekly | $1.99 | €1.99 | ₹99 |
| Monthly | $2.99 | €2.99 | ₹149 |
| Lifetime | $12 | €12 | ₹599 |

Lowered 12 Dec 2026 23:24 IST on Akhil's pick ("Keep week at $1.99"), after the wide rival search
(research/wide-search and pricing files): was $3.99 a month and $19 lifetime. $2.99 a month is under every paid
rival found ($4 to $9); $12 lifetime is under Tabs Outliner's $15. Fees at $2.99 are about 20%.

Anchors (rivals, 12 Dec 2026): Tabs Outliner $15 once (Drive backup); Toby $6/month; Workona $7/month (Capterra only; Workona hides its prices);
Partizion $10–12/month. Weekly $1.99 is his "like 2"; at that price about a quarter goes to fees.

## Akhil's steps before Pro can sell (laptop)
1. Payment provider sign-up (Dodo first pick) and KYC; test that a weekly product can be created.
2. `node tools/licence.mjs keygen <file outside the repo>` once; set the printed public line as `WXT_LICENCE_PUBLIC_KEY`.
3. Google Cloud: OAuth client type "Chrome Extension" (`WXT_GOOGLE_CLIENT_ID`) and, for Edge/Brave, a "Web application"
   client with redirect `https://<extension id>.chromiumapp.org/` (`WXT_GOOGLE_WEB_CLIENT_ID`). Scope `drive.appdata` only
   (non-sensitive, no Google security review).
4. Store release (docs/store-publish.md) only after his "go".

## 2.1 (12 Dec 2026): Akhil: "those are part of basic", more please
Research: `research/v21-advanced-features-2026-12-12.md` (15 features rivals and users love that we lacked, with sources).
Built, all on this computer, no new install warning, no paid API:
| Feature | Who has it today | Where |
|---|---|---|
| Tab rest: unload idle tabs (off by default; 15 min to 2 h), "Rest other tabs" button | Auto Tab Discard, Chrome Memory Saver | `lib/rest.ts` `toRest`, `tabs.discard` |
| Auto-archive (Pro): tabs unused 12 h / 1 day / 3 days are saved as "Archived tabs", then closed | Arc (12 h default) | `lib/rest.ts` `toArchive` |
| Snooze a tab (right-click a page, or the popup): comes back at 1 h / 3 h / 8 PM / 9 AM / Saturday / Monday | Tab Snooze (4.9 rating) | `lib/snooze.ts`, `alarms` |
| Group by site in one click (private alternative to cloud AI grouping) | Chrome Tab Organizer (needs Google sign-in; launched in the US first) | `lib/sites.ts` `groupBySite` |
| Quick switch: the search box finds open tabs first and jumps to them | Arc command bar, Chrome Tab Search | `lib/sites.ts` `findOpen`, popup |
| Keep Tab Lifeboat open on the side (Chrome side panel) | Arc sidebar, Sidebery, Tabs Outliner | `sidePanel` permission (no warning) |
Next from the research (not built yet): Spaces (one-click switch between Work / Study), lazy restore, two-way Drive sync between computers, on-device AI grouping on capable laptops, session diff, split-view save.

## 2.2 (12 Dec 2026): Akhil "Merge and build the rest"
| Feature | Plan | Where |
|---|---|---|
| Spaces: save a window as "Work", "Study"…, switch with one click; tabs are saved into the space you leave before anything closes; pinned tabs stay | 3 free, up to 12 in Pro (Akhil 12 Dec) | `lib/spaces.ts`, popup |
| Sync saved sessions between computers through the person's own Drive folder (random computer ID per backup; snapshots stay local; deletes don't come back) | Pro | `lib/sync.ts` |
| Restored tabs setting: asleep for big sessions (default), always asleep, always loaded | Free | `lib/capture.ts` `lazyAtFor` |
| What changed? Pages open earlier (this morning / last hour / yesterday) that are closed now, reopen one or all | Free | `lib/diff.ts`, settings |
Honest limits: a sleeping tab loads once and then sleeps (discarding a loading tab crashed Chrome in our tests); sync needs Drive on and, for locked backups from another computer, that passphrase typed once.
