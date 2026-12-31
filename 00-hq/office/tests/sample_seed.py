#!/usr/bin/env python3
"""Rows for a test copy of the office page: today's public numbers from refresh.py, and made-up targets and marks for the private parts.
  python3 00-hq/office/tests/sample_seed.py OUT > seed.json      (OUT: the folder ceo_room_refresh.sh filled)
The targets here are sample numbers, never the real plan: this repo and its pictures are public."""
import datetime as dt, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "00-hq/office"))
import refresh as R  # noqa: E402

DOC, SET = "INSERT INTO office_docs(coll,id,body,at) VALUES(?,?,?,?)", "INSERT INTO office_datasets(id,at,body) VALUES(?,?,?)"


def rows(out, now):
    at, org = now.isoformat(), R.load(ROOT / "00-hq/agents/org/roles.json")
    name = {k: d["name"] for k, d in org["departments"].items()}
    book = [dict(id=r["id"], name=r["name"], team=name[r["dept"]], counted="Sample count", private_output=False, next_job="A sample next job",
                 targets=dict(to_31_dec="1", jan="2", feb="3", mar="4")) for r in org["roles"]]
    plan = [dict(name=n, by=f"2027-{m}T23:59:59+05:30", target=t) for n, m, t in (("January", "01-31", 100), ("February", "02-28", 200), ("March", "03-31", 300))]
    seed = [[SET, ["book", at, json.dumps(book)]], [SET, ["book_plan", at, json.dumps(plan)]],
            [DOC, ["status", "hq1", json.dumps(dict(s="done", by="akhil", at=at)), at]], [DOC, ["ready", "hq4", json.dumps(dict(why="A sample reason.", at=at, by="check")), at]]]
    sets, docs = R.collect(out, now=now)
    return seed + [list(c) for c in R.calls(sets, docs, at)]


if __name__ == "__main__":
    json.dump(rows(sys.argv[1], dt.datetime.now(dt.timezone.utc)), sys.stdout, ensure_ascii=False)
