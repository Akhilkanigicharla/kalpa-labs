# Tab Lifeboat 2.8.1: answers to the third check (31 Dec 2026)

Every fault below was first reproduced with the reviewers' harness on the build being checked (5135c40a), then fixed.
Each has two tests that fail on that build: a check on the built worker (`tests/worker/third-check.mjs`, virtual clock,
runs in the store workflow) and a unit test (`tests/v281-third.test.ts`). Results on three builds:

| # | Fault | Fix | 5135c40a | This build | Live 2.8.0 |
|---|---|---|---|---|---|
| 1 | Undo, then the browser empties the database: the undone session isn't repaired | An Undo clears the "you deleted this" mark | fails | passes | not in 2.8.0 (came with 2.8.1's deleted-items memory) |
| 2 | Saving point settings on Free, or a friend's invite after the trial, drops points made during Pro | Every path uses the end of Pro; an invite that moves an ended trial keeps the old end | fails (14 of 17, 3 of 15) | passes | yes, worse (3 of 14) |
| 3 | A scheduled session closed while showing only a new tab is saved as that new tab | A window with nothing to save writes nothing | fails | passes | yes |
| 4 | Resting idle tabs closes a tab whose address is too long to archive | Only tabs that are in the saved archive close | fails | passes (the long one stays open) | yes |
| 5 | A window closed while a page keeps changing gets no copy | The live record is written at least every few seconds | fails | passes | yes |
| 6 | Snoozed tabs that wake with no window open are lost | A window is made; only tabs that opened leave the list | fails | passes | yes |
| 7 | Automatic copies restored from a file are gone 5 minutes later on Free | Restored copies are starred | fails | passes | yes |
| 8 | Undelete over a copy that came back from a file loses its edits | Both are kept | fails | passes | yes |
| L1 | After a crash, if the snapshot runs before start-up, the banner offers 1 tab | This run's start is noted first; the banner takes copies from before it | fails | passes | yes |
| L2 | After the clock is put right, the snapshot alarm can sit in the future with no warning | A last run dated in the future doesn't count; a far-future alarm is made again | fails | passes | yes |
| R | A refund or removed key seen before any run noted Pro as on drops copies made during paid Pro | The refund record and the removed-key date count as the end of Pro; Pro is noted at start-up | fails (3 of 9) | passes | yes (2 of 9; 2.8.0 keeps no paid-period copies at all) |

On 2.8.0 the worker check also fails A1, A2, A3, A8 and N1: those are the first and second check's findings, already
fixed in 2.8.1.

## Every place a saved tab can go

`REMOVAL-PATHS-2.8.1.md` lists all 75 lines that remove, overwrite or stop keeping a saved tab, with the rule that
protects each. `tests/removal-paths.test.ts` walks `lib/` and `entrypoints/background.ts`: a new line of that kind, or
a listed line that appears a different number of times, fails until the list says what protects it.

## Store text

Corrected in text A and text B (SUBMIT-2.8.1.md), listing.md and the English listing draft:
- the friend reward is out (this build refuses every reward; the invite's 7 days for the friend stays);
- trial copies: "kept for their full 90 days (one copy a day for older days)", restore points stay;
- asleep: only Chrome 156 or newer and more than 15 tabs;
- restore points: "Check them all now" shows a damaged copy;
- Recently deleted: sessions wait 7 days; one tab taken out of a session has 8 seconds of Undo;
- the daily file: what it holds, and that settings says so when it is too big;
- sharing by WhatsApp, Telegram, X, email or text message gives that app the whole link. The same gap is closed in the
  privacy policy draft (both copies); the site takes no update until about 10 January, so the live page is unchanged.

"Nothing closes without being saved" and "saved the moment you close it" are true in this build (faults 4 and 5).
Text B still waits for a policy that describes the India payments. The extension's own text names no friend reward;
its heading "Invite friends, get Pro" is left as it is (the line under it says the friends get the 7 days).
