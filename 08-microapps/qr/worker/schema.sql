-- Kalpa QR Pro (D1 / SQLite). Times are Unix ms (UTC). No IP addresses or user agents are stored.
CREATE TABLE IF NOT EXISTS accounts (
  id TEXT PRIMARY KEY,
  key_hash TEXT NOT NULL UNIQUE,          -- SHA-256 of the account key; the key itself is never stored
  created_at INTEGER NOT NULL,
  pro_until INTEGER NOT NULL DEFAULT 0,   -- end of the paid Pro pass (0 = free)
  pro_pid TEXT,                           -- payment id of the pass that set pro_until
  design TEXT NOT NULL DEFAULT ''         -- the owner's own design (JSON) for new codes and CSV uploads; '' = plain
);
CREATE TABLE IF NOT EXISTS codes (
  id TEXT PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  account_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  target TEXT NOT NULL,
  label TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  disabled INTEGER NOT NULL DEFAULT 0,    -- 1 = switched off for abuse by the owner of the service
  disabled_reason TEXT NOT NULL DEFAULT '',
  interstitial INTEGER NOT NULL DEFAULT 0,-- 1 = show the final website in large type before opening it
  check_until INTEGER NOT NULL DEFAULT 0, -- after a re-point, show the check page until this time (7 days)
  flagged INTEGER NOT NULL DEFAULT 0,     -- 1 = the nightly re-scan matched a fraud list (waits for a human look)
  design TEXT NOT NULL DEFAULT ''         -- colours, dots, corners, words and logo hash (JSON, src/designs.js); '' = plain
);
CREATE INDEX IF NOT EXISTS codes_account ON codes(account_id, created_at);
CREATE TABLE IF NOT EXISTS scans (
  code_id TEXT NOT NULL REFERENCES codes(id) ON DELETE CASCADE,
  day TEXT NOT NULL,                      -- YYYY-MM-DD (UTC)
  country TEXT NOT NULL,                  -- two letters, or XX
  device TEXT NOT NULL,                   -- mobile | tablet | desktop
  n INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (code_id, day, country, device)
);
CREATE TABLE IF NOT EXISTS passes (
  pid TEXT PRIMARY KEY,                   -- one payment unlocks one account
  account_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  item TEXT NOT NULL,
  exp INTEGER NOT NULL,
  claimed_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
  id TEXT PRIMARY KEY,
  slug TEXT NOT NULL,
  reason TEXT NOT NULL,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS rate (
  bucket TEXT PRIMARY KEY,                -- kind:who:window
  n INTEGER NOT NULL,
  until INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS events (       -- every create, re-point and switch-off, so a hijacked account can be traced
  code_id TEXT NOT NULL,
  at INTEGER NOT NULL,
  kind TEXT NOT NULL,                     -- created | repointed | relabelled | disabled | enabled | deleted
  detail TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS events_code ON events(code_id, at);
CREATE INDEX IF NOT EXISTS passes_account_exp ON passes(account_id, exp);
CREATE INDEX IF NOT EXISTS reports_slug_created ON reports(slug, created_at);
CREATE TABLE IF NOT EXISTS retired (      -- deleted short names are never handed out again, so a printed code can't be taken over
  slug TEXT PRIMARY KEY,
  at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS logos (        -- a logo kept once per account, named by the SHA-256 of its PNG data URL
  account_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  hash TEXT NOT NULL,
  data TEXT NOT NULL,                     -- data:image/png;base64,... (the page redraws logos to 256 px)
  created_at INTEGER NOT NULL,
  PRIMARY KEY (account_id, hash)
);
