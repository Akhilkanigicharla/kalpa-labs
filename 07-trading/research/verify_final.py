"""A512 second check: recompute the final-bot headline numbers from the saved trade file alone (no shared code with
final_bot.py or loss_audit_v17.py) and compare them with the report. Exit code 1 on any mismatch.
Usage (from 07-trading): python3 research/verify_final.py reports/final-bot-2026-12-19.json reports/final-bot-account-trades.csv"""
import json
import sys

import pandas as pd

PERIODS = {"2016-2020": ("2016-01-01", "2021-01-01"), "2021 to 21 Oct 2024": ("2021-01-01", "2024-10-22 15:44"),
           "Gold Reaper's live weeks": ("2024-10-22 15:44", "2100-01-01"), "2016 on": ("2016-01-01", "2100-01-01")}


def stats(d):
    g = d.usd[d.usd > 0].sum(); b = -d.usd[d.usd <= 0].sum()
    eq = d.sort_values("t_out").usd.cumsum(); dd = float((eq.cummax() - eq).max()) if len(eq) else 0.0
    return dict(trades=len(d), usd=round(float(d.usd.sum()), 0), pf=round(float(g / b), 2) if b > 0 else None,
                win=round(float((d.usd > 0).mean()), 3), max_dd=round(dd, 0))


def main(js, csv):
    rep = json.load(open(js)); t = pd.read_csv(csv, parse_dates=["t_in", "t_out"]); bad = 0
    for v, acc in rep["accounts"].items():
        tv = t[t.variant == v]
        for p, (a, b) in PERIODS.items():
            mine = stats(tv[(tv.t_in >= a) & (tv.t_in < b)]); theirs = acc[p]
            for q in ("trades", "usd", "pf", "win", "max_dd"):
                x, y = mine[q], theirs.get(q)
                ok = (x == y) or (x is not None and y is not None and abs(float(x) - float(y)) <= (1.0 if q in ("usd", "max_dd") else 0.011))
                if not ok:
                    bad += 1
                print("CHECK", "OK " if ok else "BAD", v, "|", p, q, "report", y, "recomputed", x)
    print("VERIFY", "PASS" if bad == 0 else f"FAIL ({bad} mismatches)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
