"""A513 second check: recompute the brain report's headline numbers from its saved trade file alone (no shared code
with brain_findings.py or loss_audit_v17.py). Exit code 1 on any mismatch.
Usage (from 07-trading): python3 research/verify_ml.py reports/brain-findings-2026-12-19.json reports/brain-findings-account-trades.csv"""
import json
import sys

import pandas as pd


def stats(d):
    g = d.usd[d.usd > 0].sum(); b = -d.usd[d.usd <= 0].sum()
    eq = d.sort_values("t_out").usd.cumsum(); dd = float((eq.cummax() - eq).max()) if len(eq) else 0.0
    return dict(trades=len(d), usd=round(float(d.usd.sum()), 0), pf=round(float(g / b), 2) if b > 0 else None,
                win=round(float((d.usd > 0).mean()), 3) if len(d) else None, max_dd=round(dd, 0))


def main(js, csv):
    rep = json.load(open(js)); t = pd.read_csv(csv, parse_dates=["t_in", "t_out"]); bad = 0
    for v, acc in rep["variants"].items():
        tv = t[t.variant == v]
        for p, (a, b) in rep["periods"].items():
            mine = stats(tv[(tv.t_in >= a) & (tv.t_in < b)]); theirs = acc[p]
            for q in ("trades", "usd", "pf", "win", "max_dd"):
                x, y = mine[q], theirs.get(q)
                ok = (x == y) or (x is not None and y is not None and abs(float(x) - float(y)) <= (1.0 if q in ("usd", "max_dd") else 0.011))
                bad += 0 if ok else 1
                print("CHECK", "OK " if ok else "BAD", v, "|", p, q, "report", y, "recomputed", x)
    print("VERIFY", "PASS" if bad == 0 else f"FAIL ({bad} mismatches)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
