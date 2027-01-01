#!/usr/bin/env python3
"""db.py on a fake REST API: the key goes only in headers, unknown tables are refused, the check writes and reads one row,
and an error never carries row data."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db as D  # noqa: E402

rows, calls = [], []


def fake(method, url, headers, body=None):
    calls.append((method, url, headers))
    if method == "POST":
        rows.append(dict(body, id=len(rows) + 1))
        return 201, [rows[-1]]
    want = int(url.rsplit("eq.", 1)[1])
    return 200, [r for r in rows if r["id"] == want]


key = "test-" + "key"  # made-up, built from pieces
d = D.DB("https://x.supabase.co", key, fake)
assert D.check(d) == 0 and rows[0]["kind"] == "test"
assert calls[0][1] == "https://x.supabase.co/rest/v1/events" and key not in calls[0][1] and calls[0][2]["apikey"] == key
try:
    d.insert("pg_shadow", {}); raise SystemExit("unknown table accepted")
except ValueError:
    pass
bad = D.DB("https://x.supabase.co", key, lambda *a, **k: (403, None))
try:
    bad.select("customers"); raise SystemExit("a refusal passed")
except RuntimeError as e:
    assert "HTTP 403" in str(e)
assert D.check(D.DB("", "", fake)) == 1  # not set up: says so, no call
print("brain database: all checks passed")
