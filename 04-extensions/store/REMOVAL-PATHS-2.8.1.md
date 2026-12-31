# Tab Lifeboat 2.8.1: every place a saved tab can be removed, overwritten or stop being kept

Each row is one place in the code, the rule that protects it, and the test that guards the rule. The test
`tests/removal-paths.test.ts` walks every file in `lib/` and `entrypoints/background.ts`; a new place that removes or
overwrites saved tabs fails it until a row is added here and in `tests/fixtures/removal-paths.json`.

| Id | File | What it does | Rule that protects it | Test |
| S1 | lib/store.ts | Wipes both stores | Tests only: no file in lib/ or entrypoints/ calls it (checked by this test) | removal-paths.test.ts |
| S2 | lib/store.ts | Writes a session by id (overwrites a same-id copy) | Callers below each make a new id or write the same session's newer state | removal-paths.test.ts |
| S3 | lib/store.ts | Saves edits; old ids go to Recently deleted | Each removed id is copied to Recently deleted in the same transaction before it leaves | lifeboat.test.ts |
| S4 | lib/store.ts | Writes edited sessions | Part of S3; the version before the edit is kept for Undo | lifeboat.test.ts |
| S5 | lib/store.ts | Moves edited-away sessions out | Copy to trash comes first, same transaction | lifeboat.test.ts |
| S6 | lib/store.ts | Undo of an edit | Puts the earlier versions back; trash rows removed only because they are live again | lifeboat.test.ts |
| S7 | lib/store.ts | Undo writes | Part of S6 | lifeboat.test.ts |
| S8 | lib/store.ts | Thins automatic copies | Autos only; never starred, kept, just made, made during Pro (proEnded), future-dated, or thinned by a wrong clock (both clocks must agree); copies restored from a file (kept) are left out | v281.test.ts |
| S9 | lib/store.ts | Thinning call | Part of S8 | v281.test.ts |
| S10 | lib/store.ts | Deletes automatic copies | Re-checks each row: only kind auto, not starred, not restored from a file (kept) | v28-points.test.ts |
| S11 | lib/store.ts | Delete guard | Part of S10: never a starred copy or one restored from a file (kept) | v28-points.test.ts |
| S12 | lib/store.ts | Restores a backup | restorePlan never overwrites a newer copy; a different copy is kept beside it | lifeboat.test.ts |
| S13 | lib/store.ts | Restore write | Part of S12 | lifeboat.test.ts |
| S14 | lib/store.ts | Delete one session | Copied to Recently deleted in the same transaction; kept 7 days | lifeboat.test.ts |
| S15 | lib/store.ts | Delete write | Part of S14 | lifeboat.test.ts |
| S16 | lib/store.ts | Undelete | If a live copy with the same id exists, both are kept (new id for the old one) | v281-third.test.ts |
| S17 | lib/store.ts | Undelete write | Part of S16 | v281-third.test.ts |
| S18 | lib/store.ts | Adds a copy to Recently deleted | Adds only; removes nothing | v281.test.ts |
| S19 | lib/store.ts | Delete forever from Recently deleted | Only the person's own press; the spare copy is refreshed first | lifeboat.test.ts |
| S20 | lib/store.ts | Delete forever write | Part of S19 | lifeboat.test.ts |
| S21 | lib/store.ts | Delete all | Every session copied to Recently deleted in the same transaction | lifeboat.test.ts |
| S22 | lib/store.ts | Delete all write | Part of S21 | lifeboat.test.ts |
| S23 | lib/store.ts | Empty Recently deleted | Only the person's own press; spare copy refreshed first | lifeboat.test.ts |
| S24 | lib/store.ts | Empty write | Part of S23 | lifeboat.test.ts |
| S25 | lib/store.ts | Removes Recently deleted older than 7 days | Only from the daily alarm, by the age clock that follows real running time; reading the list never deletes | v281.test.ts |
| S26 | lib/store.ts | Purge write | Part of S25 | v281.test.ts |
| P1 | lib/points-bg.ts | Drops restore points over the limit | pointsToDrop skips starred, made during Pro, future-dated and the point just made | v28-points.test.ts |
| P2 | lib/points-bg.ts | Point drop | Part of P1, then S10's guard | v28-points.test.ts |
| P3 | lib/points-bg.ts | New restore point | New id | v28-points.test.ts |
| P4 | lib/points-bg.ts | After a new point | Part of P1 | v28-points.test.ts |
| P5 | lib/points-bg.ts | After settings are saved | Part of P1; Pro-period points stay | v28-points.test.ts |
| SP1 | lib/spare.ts | Self-repair from the spare copy | Only lost sessions; deleted ones are skipped by tombstone; Undo clears the tombstone | v281-third.test.ts |
| SP2 | lib/spare.ts | Rewrites the spare copy | Written from the current sessions after any repair; starred (restored) copies are in it (fourth check) | v281-fourth.test.ts |
| B1 | entrypoints/background.ts | Snapshot unchanged: thin | S8 rules; last copy kept | v281.test.ts |
| B2 | entrypoints/background.ts | New automatic copy | New id | removal-paths.test.ts |
| B3 | entrypoints/background.ts | Snapshot: thin | S8 rules; copy just made kept | v281.test.ts |
| B4 | entrypoints/background.ts | Nothing to save: thin | S8 rules | v281.test.ts |
| B5 | entrypoints/background.ts | Session edit from a page | S3 rules; Undo kept for 30 s | lifeboat.test.ts |
| B6 | entrypoints/background.ts | Closes tabs after a save | Only tabs whose save was read back from the database | removal-paths.test.ts |
| B7 | entrypoints/background.ts | Close write | Part of B6 | removal-paths.test.ts |
| B8 | entrypoints/background.ts | Save and close | B6 rules | removal-paths.test.ts |
| B8b | entrypoints/background.ts | Save and close from the popup | B6 rules | removal-paths.test.ts |
| B9 | entrypoints/background.ts | Save a new session | New id | removal-paths.test.ts |
| B10 | entrypoints/background.ts | Archive save | Saved first | v281-third.test.ts |
| B11 | entrypoints/background.ts | Archive close | Only tabs that are in the saved archive (long addresses included) | v281-third.test.ts |
| B12 | entrypoints/background.ts | Snooze a tab | Stored before the tab closes | v281-third.test.ts |
| B13 | entrypoints/background.ts | Snooze close | Only after B12 is stored | v281-third.test.ts |
| B14 | entrypoints/background.ts | Wake snoozed tabs | Only tabs that really opened leave the list (a window is made if none is open) | v281-third.test.ts |
| B15 | entrypoints/background.ts | Space: first save | New id | removal-paths.test.ts |
| B16 | entrypoints/background.ts | Space: leave | An empty window writes nothing; a changed space keeps the old version in Recently deleted | v281.test.ts |
| B17 | entrypoints/background.ts | Space: before switching | New id | removal-paths.test.ts |
| B18 | entrypoints/background.ts | Space: close tabs | Only after B16/B17 are written | v281.test.ts |
| B19 | entrypoints/background.ts | Sync from Drive | S12 rules; deleted ones stay deleted | lifeboat.test.ts |
| B20 | entrypoints/background.ts | Merge | Merged copy written, the old one to Recently deleted, Undo kept | v281-third.test.ts |
| B21 | entrypoints/background.ts | Merge close | B6 rules | removal-paths.test.ts |
| B22 | entrypoints/background.ts | Focus end | Saved, read back, then closed | removal-paths.test.ts |
| B23 | entrypoints/background.ts | Live window record | Kept for the browser run only; written every few seconds even while a page keeps changing | v281-third.test.ts |
| B24 | entrypoints/background.ts | Live record on window close | The closed window is saved before its entry leaves; if its tabs were being closed one by one until it closed, the fuller record from before that run is saved (fourth check) | v281-fourth.test.ts |
| B25 | entrypoints/background.ts | Closed window copy | New id; S8 rules; the copy just made kept | v281-third.test.ts |
| B26 | entrypoints/background.ts | Snooze from the menu | B12 rules | v281-third.test.ts |
| B27 | entrypoints/background.ts | Daily purge | S25 rules; spare refreshed first | v281.test.ts |
| B28 | entrypoints/background.ts | Undo | Same rule as S6 | lifeboat.test.ts |
| B29 | entrypoints/background.ts | Delete | Same rule as S14 | lifeboat.test.ts |
| B30 | entrypoints/background.ts | Undelete | Same rule as S16 | v281-third.test.ts |
| B31 | entrypoints/background.ts | Delete all | Same rule as S21 | lifeboat.test.ts |
| B32 | entrypoints/background.ts | Empty | Same rule as S23 | lifeboat.test.ts |
| B33 | entrypoints/background.ts | Delete forever | Same rule as S19 | lifeboat.test.ts |
| B34 | entrypoints/background.ts | Import | New ids only | lifeboat.test.ts |
| B35 | entrypoints/background.ts | Cleanup | Everything saved first | removal-paths.test.ts |
| B36 | entrypoints/background.ts | Cleanup close | Only after B35 | removal-paths.test.ts |
| B37 | entrypoints/background.ts | Drive restore | S12 rules; restored automatic copies are starred, as for a file (fourth check) | lifeboat.test.ts |
| B38 | entrypoints/background.ts | Snooze list read | Reads only | removal-paths.test.ts |
| B39 | entrypoints/background.ts | Open one snoozed tab now | Leaves the list only if the tab opened | v281-third.test.ts |
| B40 | entrypoints/background.ts | Open a share | New id | removal-paths.test.ts |
| B41 | entrypoints/background.ts | Restore a backup file | S12 rules; restored automatic copies are marked kept, so no automatic limit removes them (not starred, so they keep their place in lists) | v281-third.test.ts |
