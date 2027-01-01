#!/usr/bin/env python3
"""Company Brain 22-Product Zero-Output & Health Watchdog (27 Dec 2026).

Catches silent failures where a workflow exits 0/GREEN while producing 0 real output
(e.g. Deals refusing all offers, Exam Alerts stuck in dry-run, Marketing locked on 1 product,
or paid offers turned off in catalog.json). Standard library only.

  python3 00-hq/brain/product_watchdog.py [--json] [--strict]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[2]
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

# All 22 Kalpa Labs products & autonomous company engines across worlds b1..b8 + HQ.
PRODUCTS_22: list[dict[str, str]] = [
    {"id": "P01", "world": "hq", "name": "Kalpa Labs HQ Site", "path": "00-hq/site/index.html"},
    {"id": "P02", "world": "hq", "name": "Agent Team Pack", "path": "00-hq/site/agent-team/index.html"},
    {"id": "P03", "world": "hq", "name": "Company Brain (24x7 Oracle)", "path": "00-hq/brain/config.json"},
    {"id": "P04", "world": "hq", "name": "Marketing Autopilot (24x6)", "path": "00-hq/marketing/autopilot/products.json"},
    {"id": "P05", "world": "hq", "name": "Marketing ML + 26-Hook Linter", "path": "00-hq/marketing/ml/hooks_and_lint.py"},
    {"id": "P06", "world": "hq", "name": "HyperFrames Motion Reel Engine", "path": "00-hq/marketing/autopilot/hyperframes_reel.py"},
    {"id": "P07", "world": "hq", "name": "Kalpa Leads Finder", "path": ".github/workflows/kalpa-leads.yml"},
    {"id": "P08", "world": "hq", "name": "Amazon KDP Book 1 (Part 107)", "path": "00-hq/amazon/books/ledger.json"},
    {"id": "P09", "world": "hq", "name": "Kaggle Free TPU/GPU Compute", "path": "00-hq/tools/kaggle_tpu.py"},
    {"id": "P10", "world": "b1", "name": "BotBhai Salon Automation", "path": "01-botbhai/botbhai/supabase/schema.sql"},
    {"id": "P11", "world": "b1", "name": "BotBhai Gym & Real Estate", "path": "01-botbhai/README.md"},
    {"id": "P12", "world": "b2", "name": "JobCard Worldwide App", "path": "02-jobcard/supabase/schema.sql"},
    {"id": "P13", "world": "b3", "name": "Exam Kits Shop (28 Exams)", "path": "03-kits/shop/shop.json"},
    {"id": "P14", "world": "b3", "name": "Study Tracker App", "path": "03-kits/tracker-app/build.py"},
    {"id": "P15", "world": "b3", "name": "Exam Alerts Telegram Bot", "path": "03-kits/exam-kits/dates.json"},
    {"id": "P16", "world": "b4", "name": "Tab Lifeboat Pro Extension", "path": "04-extensions/src/package.json"},
    {"id": "P17", "world": "b5", "name": "Telugu Deals Telegram Poster", "path": "05-deals/site/src/bot/state.json"},
    {"id": "P18", "world": "b5", "name": "Telugu Deals Calculator Site", "path": "05-deals/site/package.json"},
    {"id": "P19", "world": "b6", "name": "Ledger Peaks AI FinOps", "path": "06-finops/README.md"},
    {"id": "P20", "world": "b7", "name": "Gold & Nifty Quant ML Desk", "path": "07-trading/quant/desk_gates.py"},
    {"id": "P21", "world": "b8", "name": "Map Story & Chart Story Reels", "path": "00-hq/site/map-story/index.html"},
    {"id": "P22", "world": "b8", "name": "Kalpa QR Micro-App", "path": "08-microapps/qr/worker/schema.sql"},
]


def _read_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def audit_company(root: pathlib.Path = ROOT, now: dt.datetime | None = None) -> dict[str, Any]:
    """Audit all 22 products for missing files, silent zero-output states, and sales locks."""
    now = now or dt.datetime.now(IST)
    alerts: list[dict[str, str]] = []
    present = 0
    for p in PRODUCTS_22:
        if (root / p["path"]).exists():
            present += 1
        else:
            alerts.append({"severity": "HIGH", "product": p["id"], "issue": f"missing artifact: {p['path']}"})

    # 1. Marketing focus lock check (must promote all live products, not locked to 1).
    mkt_path = root / "00-hq/marketing/autopilot/products.json"
    if mkt_path.exists():
        mkt = _read_json(mkt_path)
        if mkt.get("focus"):
            alerts.append({"severity": "HIGH", "product": "P04", "issue": f"marketing focus locked to {mkt['focus']}"})

    # 2. Checkout catalog check (international Dodo/PayPal offers must be on_sale).
    cat_path = root / "00-hq/site/netlify/functions/_apps/catalog.json"
    if cat_path.exists():
        cat = _read_json(cat_path)
        items = cat.get("items") if isinstance(cat.get("items"), dict) else cat
        on_sale = sum(1 for v in items.values() if isinstance(v, dict) and v.get("on_sale") is True)
        if on_sale < 10:
            alerts.append({"severity": "HIGH", "product": "P21", "issue": f"only {on_sale} catalog offers on_sale"})

    # 3. Telugu Deals zero-output check (stale > 72h).
    deals_state = root / "05-deals/site/src/bot/state.json"
    if deals_state.exists():
        st = _read_json(deals_state)
        posted = st.get("posted") or []
        if not posted:
            alerts.append({"severity": "HIGH", "product": "P17", "issue": "deals poster has 0 recorded posts"})
        else:
            last_at = str(posted[-1].get("at") or "")
            try:
                dt_last = dt.datetime.fromisoformat(last_at)
                age_h = (now - dt_last).total_seconds() / 3600.0
                if age_h > 72:
                    alerts.append({"severity": "WARN", "product": "P17", "issue": f"deals poster silent for {int(age_h)}h"})
            except ValueError:
                alerts.append({"severity": "WARN", "product": "P17", "issue": "deals state.json has unreadable timestamp"})

    # 4. Exam alerts upcoming dates check.
    dates_path = root / "03-kits/exam-kits/dates.json"
    if dates_path.exists():
        rows = _read_json(dates_path)
        upcoming = [r for r in rows if isinstance(r, dict) and str(r.get("date", "")) >= now.date().isoformat()]
        if not upcoming:
            alerts.append({"severity": "HIGH", "product": "P15", "issue": "dates.json has 0 upcoming exam dates"})

    # 5. Brain multi-model routing check (must have >= 5 free models configured).
    brain_cfg = root / "00-hq/brain/config.json"
    if brain_cfg.exists():
        cfg = _read_json(brain_cfg)
        models = (cfg.get("llm") or {}).get("models") or {}
        if len(models) < 5:
            alerts.append({"severity": "HIGH", "product": "P03", "issue": f"brain only has {len(models)} LLM models"})

    high = [a for a in alerts if a["severity"] == "HIGH"]
    return {
        "checked_at": now.isoformat(timespec="seconds"),
        "products_total": len(PRODUCTS_22),
        "products_present": present,
        "high_alerts": len(high),
        "warn_alerts": len(alerts) - len(high),
        "alerts": alerts,
        "ok": len(high) == 0,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit all 22 Kalpa Labs products for silent failures.")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args(argv)
    rep = audit_company()
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print(f"22-Product Watchdog: {rep['products_present']}/{rep['products_total']} present | HIGH={rep['high_alerts']} WARN={rep['warn_alerts']}")
        for a in rep["alerts"]:
            print(f"  [{a['severity']}] {a['product']}: {a['issue']}")
    return 1 if (args.strict and not rep["ok"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
