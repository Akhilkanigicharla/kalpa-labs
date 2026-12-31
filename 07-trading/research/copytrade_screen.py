"""A562: screen the live gold bots Akhil's 19 Dec research collected (trade lists in /mnt/project-files/gold-top5/) that
were queued: DFway, Gold Breakout Low Risk, MSC Gold Fund Pro, Paul's HighProfit LowRisk, UpperX Gold. A copy-trading
leader is worth rebuilding only if its record is long, does not double up after losses (martingale) or stack many
trades at once (grid), and uses stop-losses. Reads the CSVs only. Research only, not investment advice.
Usage: python3 research/copytrade_screen.py DIR OUT.md"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

BOTS = {"dfway-trades.csv": "DFway", "gold-breakout-low-risk-trades.csv": "Gold Breakout Low Risk",
        "msc-gold-fund-pro-trades.csv": "MSC Gold Fund Pro", "pauls-highprofit-lowrisk-trades.csv": "Paul's HighProfit LowRisk",
        "upperx-gold-trades.csv": "UpperX Gold"}


def screen(df: pd.DataFrame) -> dict:
    t = df[df.Action.isin(["Buy", "Sell"])].copy()
    t["o"] = pd.to_datetime(t["Open Date"], format="%d.%m.%Y %H:%M:%S", errors="coerce")
    t["c"] = pd.to_datetime(t["Close date"], format="%d.%m.%Y %H:%M:%S", errors="coerce")
    t = t.dropna(subset=["o"]).sort_values("o")
    lots = pd.to_numeric(t.Lots, errors="coerce"); pr = pd.to_numeric(t.Profit, errors="coerce")
    prev_loss = pr.shift() < 0; up_after_loss = (lots > lots.shift() * 1.2) & prev_loss
    ev = pd.concat([pd.Series(1, index=t.o), pd.Series(-1, index=t.c.fillna(t.o))]).sort_index().cumsum()
    no_sl = (t.SL.astype(str).str.strip().isin(["-", "", "nan", "0"])).mean()
    win, loss = pr[pr > 0], pr[pr < 0]
    days = (t.o.max() - t.o.min()).days if len(t) else 0
    return dict(trades=int(len(t)), first=str(t.o.min())[:10], last=str(t.o.max())[:10], record_days=int(days),
                lot_up_after_loss_share=round(float(up_after_loss.sum() / max(prev_loss.sum(), 1)), 3), max_open_at_once=int(ev.max()) if len(ev) else 0,
                no_stop_loss_share=round(float(no_sl), 3), profit_factor=round(float(win.sum() / -loss.sum()), 2) if len(loss) else None,
                avg_win=round(float(win.mean()), 2) if len(win) else None, avg_loss=round(float(loss.mean()), 2) if len(loss) else None,
                biggest_loss_vs_avg_win=round(float(-loss.min() / win.mean()), 1) if len(loss) and len(win) else None)


def verdict(s: dict) -> str:
    why = []
    if s["record_days"] < 3 * 365: why.append(f"record only {s['record_days']} days (years before it went live cannot be judged)")
    if s["lot_up_after_loss_share"] > 0.2: why.append("raises size after losses (martingale sign)")
    if s["max_open_at_once"] > 5: why.append(f"up to {s['max_open_at_once']} trades open at once (grid sign)")
    if s["no_stop_loss_share"] > 0.5: why.append("most trades show no stop-loss")
    if (s["biggest_loss_vs_avg_win"] or 0) > 20: why.append(f"one loss = {s['biggest_loss_vs_avg_win']} average wins")
    return "Out: " + "; ".join(why) if why else "Worth rebuilding"


def main(src, out):
    rows = ["| Bot | Trades | Record | Size up after loss | Most open at once | No stop-loss | Profit factor | Biggest loss / avg win | Verdict |",
            "|---|---|---|---|---|---|---|---|---|"]
    for f, nm in BOTS.items():
        p = Path(src) / f
        if not p.exists():
            rows.append(f"| {nm} | file missing | | | | | | | not screened |"); continue
        s = screen(pd.read_csv(p))
        rows.append(f"| {nm} | {s['trades']} | {s['first']} to {s['last']} | {s['lot_up_after_loss_share']:.0%} | {s['max_open_at_once']} | "
                    f"{s['no_stop_loss_share']:.0%} | {s['profit_factor']} | {s['biggest_loss_vs_avg_win']} | {verdict(s)} |")
    Path(out).write_text("\n".join(rows) + "\n"); print("\n".join(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
