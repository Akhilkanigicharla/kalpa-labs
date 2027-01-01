# L-W-TLB-SYNC-KEEP-OLDER · Legal check of W-TLB-SYNC-KEEP-OLDER (b4): Tab Lifeboat sync: keep the older edit as a copy instead of dropping i

_Agent: Vidhi · model gemma-4-31b-it · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-01T01:53:54Z · status: waits for the free editor (closer.py)_

SCORES accuracy=5 usefulness=5 complete=5 rules=5
Scope: `00-hq/knowledge/W-TLB-SYNC-KEEP-OLDER.md` · Technical status report on a sync bug

Verdict: Hold — Keep Drive sync disabled until the ‘Recently deleted’ logic works.

Findings (max 10, P0 first):
1. P0 · L26 · "Sync drops older edits" · Rule: Data retention and deletion route must be clear. · Fix: Link to privacy policy explaining how sync conflicts and data deletion are handled.
2. P0 · L26 · MISSING: Privacy URL stating purpose, retention, deletion route and contact. · Rule: Privacy notice requirements. · Fix: Add the privacy policy link to the footer.

Facts check: match
Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: NEEDS LAWYER - data loss and deletion logic (Sync-01) affects user data retention.
