-- D1 database kalpa-brain (created 23 Dec 2026, APAC). Same statements the deploy runs (all IF NOT EXISTS).
CREATE TABLE IF NOT EXISTS beats (ts INTEGER NOT NULL, host TEXT NOT NULL, service TEXT, mem_free_mb INTEGER, load1 REAL, state_age_s INTEGER);
CREATE INDEX IF NOT EXISTS beats_ts ON beats(ts);
CREATE INDEX IF NOT EXISTS beats_host_ts ON beats(host, ts);
CREATE TABLE IF NOT EXISTS state_backup (host TEXT PRIMARY KEY, ts INTEGER NOT NULL, bytes INTEGER NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS watch_meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
