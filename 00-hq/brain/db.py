#!/usr/bin/env python3
"""The brain's private database (Supabase project kalpa-brain, 31 Dec 2026): customers, leads, products (a copy of the
checkout list), orders, jobs, agent results and one event line per change. Read and written over Supabase's REST API
with the server-side key, which lives only in /etc/kalpa/brain.env (SUPABASE_BRAIN_URL, SUPABASE_BRAIN_KEY). Every
table has row-level security and no public access. Nothing read from here is printed in a public log: the check below
prints ids and counts only.

  db.py check      write one test event and read it back (the install's proof that the brain can use it)"""
import json
import os
import sys
import urllib.parse
import urllib.request

TABLES = ("customers", "leads", "products", "orders", "jobs", "agent_results", "events")


class DB:
    def __init__(self, url=None, key=None, call=None):
        self.url = (url or os.environ.get("SUPABASE_BRAIN_URL", "")).rstrip("/")
        self.key = key or os.environ.get("SUPABASE_BRAIN_KEY", "")
        self.call = call or self._http

    def ready(self):
        return bool(self.url.startswith("https://") and self.key)

    def _http(self, method, url, headers, body=None):
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                     headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, None  # the body may echo row data: never kept

    def _req(self, method, table, query="", body=None):
        if table not in TABLES:
            raise ValueError(f"unknown table {table}")
        hdr = {"apikey": self.key, "Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
               "Prefer": "return=representation"}
        st, data = self.call(method, f"{self.url}/rest/v1/{table}{query}", hdr, body)
        if st not in (200, 201):
            raise RuntimeError(f"database {method} {table}: HTTP {st}")
        return data

    def insert(self, table, row):
        return self._req("POST", table, body=row)[0]

    def select(self, table, **eq):
        q = "?" + urllib.parse.urlencode({k: f"eq.{v}" for k, v in eq.items()}) if eq else ""
        return self._req("GET", table, q)

    def event(self, actor, kind, ref=None, detail=None):
        return self.insert("events", {"actor": actor, "kind": kind, "ref": ref, "detail": detail or {}})


def check(db):
    if not db.ready():
        print("database: not set up on this server (SUPABASE_BRAIN_URL / SUPABASE_BRAIN_KEY missing)")
        return 1
    row = db.event("brain", "test", "install-check", {"note": "the brain wrote this row and reads it back"})
    back = db.select("events", id=row["id"])
    ok = len(back) == 1 and back[0]["kind"] == "test"
    print(f"database: wrote event {row['id']} and read it back: {'ok' if ok else 'MISMATCH'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(check(DB()) if sys.argv[1:] == ["check"] else (print(__doc__) or 2))
