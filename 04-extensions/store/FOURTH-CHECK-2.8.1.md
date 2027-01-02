# Tab Lifeboat 2.8.1: answers to the fourth check (31 Dec 2026)

## Stops it: a window's tabs closed one by one
The live record of each window is written while its tabs are being closed, so on its own it ended up with 2 or 3 of 10.
The cause is fixed, not only the timer: when the first tab of a run of closes goes, the record from just before it is
kept aside (`lib/closed.ts`, `noteTabClose`). If the window closes while that run is still going (each close within
5 seconds of the last), the fuller record is saved (`closingCopy`). Tabs closed earlier, with a pause before the window
goes, stay closed. The record is still written every 1.5 seconds, so fault 5 (a page that keeps changing) stays fixed.

Tabs in the closed-window copy, 10-tab window:

| Between closes | Live 2.8.0 | Third-check package (db86659d) | This build |
|---|---|---|---|
| 0.2 s | 10 | 2 to 3 | 10 |
| 0.4 s | 10 | 2 | 10 |
| 1 s | 10 | 2 | 10 |
| 1.4 s | 10 | 2 | 10 |
| 3 s | 0 | 0 | 10 |
| every tab, the last one closing the window | 10 | 2 | 10 |
| 3 closed, 8 s pause, then the window | 7 | 7 | 7 (the 3 stay closed) |
| a title that changes every 0.5 s (fault 5) | 0 of 3 | 3 of 3 | 3 of 3 |

Measured in a real Chromium 162 with the unpacked package (`tests/e2e/closetabs.e2e.mjs`, now in the store workflow),
and in the worker harness (`tests/worker/third-check.mjs`, L1 at five speeds).

## In the same go
- **A refund's date is noted once** (`lib/pro-end.ts`, `refundAt`). 20 days after a refund: 3 restore points and 3
  snapshots as on Free; the 9 copies made during Pro stay. Buying again clears it, so a later refund notes a new date.
  Nothing starred or restored is deleted (thinning never removes a starred copy).
- **Starred copies are in the spare copy and the daily file** (`backupSet` keeps `starred`). 14 restored, database
  emptied: all 14 come back; the daily file holds them. A Drive restore now stars them too (Drive is off in this build).

## Tests (each fails on the third-check package)
- `tests/v281-fourth.test.ts`: 7 unit tests.
- `tests/worker/third-check.mjs`: L1 at 0.2, 0.4, 1, 1.4 and 3 s, F1, R1 (3 checks).
- `tests/e2e/closetabs.e2e.mjs`: 8 checks in real Chromium (third-check package 2 of 8; live 2.8.0 6 of 8).
- The new-faults check (code155) on this change: "No new fault in this change."
