"""A562 (v2.0): the hourly forecast the EA's desk rule reads (Execution/CForecastGate.mqh).

P(gold higher in 24 h) from the last closed hour, the same LightGBM and inputs as the A557/A561 walk-forward (quant_daily.p_up_24h),
on OANDA history + COMEX GC=F hours from Yahoo shifted onto spot. Writes one line "YYYY.MM.DD HH:MM,p_up" (UTC time the
last closed hour ended) to OUT, keeping the newest 500 lines. The EA trades at full size as v1.9 when the file is missing
or older than inp_FcMaxAgeMin. Research only, not investment advice.
Usage (from 07-trading): python3 research/forecast_feed.py --hist oanda_m1.parquet --recent gc_1h.csv --out kalpa_forecast.csv"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import quant_daily as QD  # noqa: E402


def line(made: pd.Timestamp, p: float) -> str:
    if not 0.0 < p < 1.0:
        raise ValueError("probability out of range")
    return f"{made:%Y.%m.%d %H:%M},{p:.4f}"


def append(out: Path, row: str, keep: int = 500) -> None:
    old = out.read_text().splitlines() if out.exists() else []
    out.write_text("\n".join((old + [row])[-keep:]) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--hist"); ap.add_argument("--recent"); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    h, info = QD.load_hours(a.hist, a.recent)
    fc = QD.p_up_24h(h, None, None)
    made = h.index.max() + pd.Timedelta("1h")
    row = line(made, fc["p_up"]); append(Path(a.out), row)
    print("FORECAST", row, fc["model"], info.get("last_hour"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
