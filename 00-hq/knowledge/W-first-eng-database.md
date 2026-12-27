# W-first-eng-database · Database engineer (Engineering): Which stored data has no backup

_Agent: Kavi · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-27T05:54:43Z · status: waits for the free editor (closer.py)_

**Backup Audit: 25 Dec**

**Assumptions**
- `qr-backup.yml` covers Kalpa QR.
- `db-backup.yml` covers BotBhai and JobCard.
- No workflow exists for Ledger Peaks.

**Database Status**
```text
Database      | Status      | Method        | Retention
--------------|-------------|---------------|----------
BotBhai       | Backed up   | Nightly dump  | 7 days
JobCard       | Backed up   | Nightly dump  | 7 days
Kalpa QR      | Backed up   | qr-backup.yml | UNVERIFIED
Ledger Peaks  | NO BACKUP   | None          | N/A
```

**Risk**
Ledger Peaks is unprotected. A failure would cause total loss of transaction history and user balances.

Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: none needed for these findings.
