-- D1 database kalpa-brain (created 23 Dec 2026, APAC). Same statements the deploy runs (all IF NOT EXISTS).
CREATE TABLE IF NOT EXISTS beats (ts INTEGER NOT NULL, host TEXT NOT NULL, service TEXT, mem_free_mb INTEGER, load1 REAL, state_age_s INTEGER);
CREATE INDEX IF NOT EXISTS beats_ts ON beats(ts);
CREATE TABLE IF NOT EXISTS state_backup (host TEXT PRIMARY KEY, ts INTEGER NOT NULL, bytes INTEGER NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS watch_meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
-- 25 Dec 2026: one shared count of every free AI call, whoever made it (brain, agent teams, builder, tools), per provider day
CREATE TABLE IF NOT EXISTS ai_usage (day TEXT NOT NULL, key TEXT NOT NULL, model TEXT NOT NULL, who TEXT NOT NULL, calls INTEGER NOT NULL DEFAULT 0, tok_in INTEGER NOT NULL DEFAULT 0, tok_out INTEGER NOT NULL DEFAULT 0, refused INTEGER NOT NULL DEFAULT 0, closed_until INTEGER, PRIMARY KEY (day, key, model, who));
-- 25 Dec 2026: private documents for the brain (the company book). Written by hand, read only with BEAT_KEY by the
-- server's beat job, which saves them in the brain's state folder. Never in the public repo or a GitHub log.
CREATE TABLE IF NOT EXISTS private_doc (name TEXT PRIMARY KEY, ts INTEGER NOT NULL, body TEXT NOT NULL);
