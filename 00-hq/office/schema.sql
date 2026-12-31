-- The private office page's own tables in the D1 database kalpa-live. New tables only; nothing existing is touched.
CREATE TABLE IF NOT EXISTS office_docs (coll TEXT NOT NULL, id TEXT NOT NULL, body TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (coll, id));
CREATE TABLE IF NOT EXISTS office_datasets (id TEXT PRIMARY KEY, at TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS office_links (link_hash TEXT PRIMARY KEY, code_hash TEXT NOT NULL, made INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS office_sessions (hash TEXT PRIMARY KEY, made INTEGER NOT NULL, until INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS office_log (n INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER NOT NULL, what TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS office_log_at ON office_log(what, at);
