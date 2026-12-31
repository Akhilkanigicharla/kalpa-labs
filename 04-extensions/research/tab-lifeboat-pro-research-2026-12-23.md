# Tab Lifeboat Pro rebuild: research → what v2.8 builds (23 Dec 2026)

Asked by Akhil, 23 Dec 2026 ("search white papers, PhD papers … check anything related to us"; "enhance it, full
engineer potential"). Sources come from `/mnt/project-files/guides/papers-2026-12-23.md` and
`product-audit-2026-12-23.md` (same day). Re-opened today for this note: three of them (marked ✓). The others were
opened by the research session earlier the same day and are marked "from the papers note". The research-first
standard file (`00-hq/standards/research-first-2026-12-23.md`) is not on main yet, so this note follows the plain
"source → finding → change" layout.

## Where we stand (facts, not estimates)
| Fact | Value | Source |
|---|---|---|
| Tab Lifeboat | live, v2.6.0 on the store, 5 users, 0 ratings | Chrome Web Store listing (product audit) |
| Rivals | OneTab 2M users 3.8★, Session Buddy 1M 3.3★, Toby 300K ($54/yr), Workona 200K | product audit |
| #1 complaint across rivals | saved tabs lost; an update breaks restore | product audit, `research/pain-mining-2026-11-27.md` |
| Pro prices (Sir, 22 Dec) | $4/mo, $19/yr, $36 lifetime (₹149 / ₹599 / ₹1,299); payments stay off | README.md |

## Papers → changes
| Source | Finding | What v2.8 does |
|---|---|---|
| Chang et al., CHI 2021, CMU summary ✓ https://www.cmu.edu/news/stories/archives/2021/may/overcoming-tab-overload.html | People keep tabs open for fear of losing them ("black hole" effect); ~25% in one part of the study had crashes from too many tabs | The newest restore point sits next to Save & close in the popup with a one-tap Restore and a "Checked" mark, so closing feels safe |
| Chang et al., Tabs.do, UIST 2021 (from the papers note) https://par.nsf.gov/servlets/purl/10358962 | People close tabs once they trust they'll come back; tasks, scroll restore and resurfacing helped | Someday card: one old saved tab a day (Open / Done with it / Not now). Named sessions already exist. Scroll restore: **skipped**, see below |
| Ma et al., CHI 2023 (from the papers note) | 46% resume their last session; organising features had no effect | Restore points on browser start, at a tab-count limit, and daily (Pro), kept apart from the 5-minute snapshots |
| Hsu, Tran, Fass, AsiaCCS 2024 ✓ https://arxiv.org/abs/2406.12710 | ~60% of store extensions were never updated; about half of known-vulnerable ones still listed 2 years later | `tests/v28-security.test.ts` fails CI if a permission, content script, host access, web-accessible resource or remote-code path is added; `SECURITY.md` gives a contact |
| Pantelaios & Kapravelos, NDSS WIP 2024 (from the papers note) | Malicious MV3 extensions kept power through web-accessible resources | None declared, and the test above keeps it that way |
| Kleppmann et al., Local-first software, Onward! 2019 (from the papers note) | Users should own their data, offline first, open formats | Unchanged: local IndexedDB, open JSON backup; the locked file is our documented format (`lib/vault.ts` header) |
| Hofmann & Truong, CCS 2024 ✓ https://eprint.iacr.org/2024/1616 | 4 of 5 E2EE cloud storage providers had severe flaws under a malicious server | Keys only on the device; standard AEAD (AES-GCM-256) via WebCrypto; no server ever supplies a key. The locked backup file is made and opened in the page; no new crypto library |

## What v2.8 builds (all unit-tested; real-Chrome test `tests/e2e/v28.e2e.mjs`)
1. **Restore points** (`lib/points.ts`, `lib/points-bg.ts`): on browser start (a copy of the last snapshot taken before
   the browser closed or crashed), when open tabs pass a limit you set (fires once, re-arms below 90%), daily at your
   time (Pro), and "Keep a restore point now". Free keeps 3, Pro up to 30; starred ones are never removed. They are
   kept apart from the 5-minute snapshots, so a busy hour can't push them out, and the daily backup file always
   includes them.
2. **Integrity + test restore:** every restore point gets a SHA-256 seal of its tabs, is read back right after it is
   written, and is test-restored through the same backup format a real restore uses. "Check them all now" re-checks
   all; a mismatch shows as "Needs a look", never silently dropped. A backup file whose sessions don't match their
   seals is reported in the restore preview.
3. **Locked backup file (Pro):** AES-GCM-256 file with a PBKDF2-SHA-256 (600,000 rounds) key from your passphrase,
   saved as `.tlbe`. Restoring one works on every plan (nobody is locked out of their own tabs).
4. **Someday card** in the popup.
5. **Security:** `SECURITY.md`, the manifest guard test, unchanged minimum permissions.
6. Pro list gains 2 lines (daily restore points + 30 kept; locked backup files). Free keeps unlimited saving
   (tab caps anger users: `research/pain-mining-2026-11-27.md`).

## Looked at and not built (why)
- **Scroll position restore:** needs a content script on every page (`<all_urls>` host access + `scripting`). Chrome
  shows "Read and change all your data on all websites" and pauses the extension for current users until they accept.
  That breaks the "minimum permissions" finding above, so it is skipped.
- **Workona importer:** no public format spec, and the public sample repos on GitHub couldn't be read from this
  session. Rule: never guess a format without a fixture. Toby, OneTab, Session Buddy, Pocket, Edge and bookmarks
  importers already exist with fixtures.
- **Google Drive sync** already exists behind the OAuth client setting (v2.0); nothing new is needed from it here.
