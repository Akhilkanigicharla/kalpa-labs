-- Only for a D1 database made before 24 Dec 2026 (schema.sql already has these for a new one).
-- npx wrangler d1 execute kalpa-qr --remote --file migrations/2026-12-24-designs.sql
ALTER TABLE accounts ADD COLUMN design TEXT NOT NULL DEFAULT '';
ALTER TABLE codes ADD COLUMN design TEXT NOT NULL DEFAULT '';
CREATE TABLE IF NOT EXISTS logos (
  account_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  hash TEXT NOT NULL,
  data TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  PRIMARY KEY (account_id, hash)
);
