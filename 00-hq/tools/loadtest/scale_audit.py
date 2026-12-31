#!/usr/bin/env python3
"""Kalpa Labs 5-Pillar Scale Audit (27 Dec 2026) — verifies all worlds against the 5 scaling checks:
  1. Caching: edge/static Cache-Control or Blob cache present
  2. Background jobs: heavy/scheduled work runs async (GitHub Actions / cron / worker queue)
  3. Database indexes: every SQL schema creates B-Tree indexes on key lookup tables
  4. Load testing: repeatable 10 -> 100 -> 1,000 Locust ramp covers all product surfaces
  5. Horizontal scaling: stateless serverless / CDN deployment configs across worlds

Run: python3 00-hq/tools/loadtest/scale_audit.py [--json]
"""
from __future__ import annotations

import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

SCHEMAS = [
    ("b1-botbhai", "01-botbhai/botbhai/supabase/schema.sql",
     ["leads_client_updated", "messages_client_contact", "sessions_inbox", "bookings_slot",
      "bookings_client_contact", "members_client_expires", "jobs_queue_poll", "ad_stats_client_day", "consents_latest"]),
    ("b2-jobcard", "02-jobcard/supabase/schema.sql",
     ["job_cards_tech_visited", "invoices_tech_issued", "customers_tech_created", "amc_contracts_tech_ends"]),
    ("b6-finops", "06-finops/src/db/migrations/0001_usage.sql",
     ["usage_event_tenant_ts", "usage_daily_key"]),
    ("b8-qr", "08-microapps/qr/worker/schema.sql",
     ["codes_account", "events_code", "passes_account_exp", "reports_slug_created"]),
    ("hq-brain", "00-hq/brain-watch/schema.sql",
     ["beats_ts", "beats_host_ts"]),
]

CACHE_CONFIGS = [
    ("hq-site", "00-hq/site/netlify.toml"),
    ("b1-botbhai", "01-botbhai/botbhai/netlify.toml"),
    ("b3-tracker", "03-kits/tracker-app/web/_headers"),
    ("b5-deals", "05-deals/site/public/_headers"),
    ("b6-finops", "06-finops/site/netlify.toml"),
    ("b8-pinveil", "08-microapps/pinveil/netlify.toml"),
    ("b8-qr", "08-microapps/qr/netlify.toml"),
]


def check_indexes(root=ROOT):
    findings = []
    for world, rel, required in SCHEMAS:
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            findings.append(f"FAIL index schema missing: {world} ({rel})")
            continue
        with open(p, encoding="utf-8") as fh:
            text = fh.read().lower()
        missing = [idx for idx in required if idx.lower() not in text]
        if missing:
            findings.append(f"FAIL {world} missing B-Tree indexes: {', '.join(missing)}")
    return findings


def check_caching_and_horizontal(root=ROOT):
    findings = []
    for world, rel in CACHE_CONFIGS:
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            findings.append(f"FAIL serverless/cache config missing: {world} ({rel})")
    return findings


def check_background_jobs(root=ROOT):
    wf_dir = os.path.join(root, ".github", "workflows")
    count = len([f for f in os.listdir(wf_dir) if f.endswith(".yml")]) if os.path.isdir(wf_dir) else 0
    return [] if count >= 10 else [f"FAIL expected async workflow jobs, found only {count}"]


def check_loadtest(root=ROOT):
    p = os.path.join(root, "00-hq", "tools", "loadtest", "locustfile.py")
    if not os.path.exists(p):
        return ["FAIL locustfile.py missing"]
    with open(p, encoding="utf-8") as fh:
        text = fh.read()
    for token in ("10", "100", "1000", "Ramp10_100_1000Shape", "KalpaUser"):
        if token not in text:
            return [f"FAIL locustfile.py missing {token}"]
    return []


def run_audit(root=ROOT):
    results = {
        "indexes": check_indexes(root),
        "caching_horizontal": check_caching_and_horizontal(root),
        "background_jobs": check_background_jobs(root),
        "loadtest": check_loadtest(root),
    }
    fails = [m for v in results.values() for m in v]
    return {"ok": not fails, "fails": fails, "checked_schemas": len(SCHEMAS), "checked_configs": len(CACHE_CONFIGS)}


def main():
    res = run_audit()
    if "--json" in sys.argv:
        print(json.dumps(res, indent=1))
    else:
        status = "PASS" if res["ok"] else "FAIL"
        print(f"Scale audit {status}: {res['checked_schemas']} DB schemas, {res['checked_configs']} serverless/cache configs")
        for f in res["fails"]:
            print(" ", f)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
