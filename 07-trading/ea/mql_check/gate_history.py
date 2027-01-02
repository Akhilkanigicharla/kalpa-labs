"""A673: a dated history of gold4_gate.csv, so that the formula's four-hour buys trade in MetaTrader's tester too. Every day's line holds only what was public that day, as gold4_gate.py writes it on the server: real yields falling, the dollar falling, gold's volatility index and the same five values earlier.
Usage: gate_history.py MACRO.csv GVZ.csv OUT.csv [FIRST_DAY]. Public figures of the US Fed. In the tester the file goes into the terminals' common folder, Common/Files."""
import sys

import pandas as pd


def table(macro, gvz, first="2015-01-01"):
    rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
    d, g = rd(macro), pd.to_numeric(rd(gvz).iloc[:, 0], errors="coerce").dropna(); days = pd.date_range(first, max(d.index[-1], g.index[-1]) + pd.Timedelta(days=5))
    known = lambda s, lag: s.set_axis(s.index + pd.Timedelta(days=lag)).reindex(days.union(s.index + pd.Timedelta(days=lag))).ffill().reindex(days)  # noqa: E731
    fall = lambda s: (s < s.shift(20)).astype(float)  # noqa: E731
    return pd.DataFrame({"ry": known(fall(d.ry.dropna()), 2), "dxy": known(fall(d.dxy.dropna()), 5), "gvz": known(g, 2), "gvz5": known(g.shift(5), 2)}).fillna(0)


def main(macro, gvz, out, first="2015-01-01"):
    t = table(macro, gvz, first); open(out, "w", encoding="ascii", newline="").write("".join(f"{x:%Y.%m.%d};{int(a)};{int(b)};{c:.2f};{e:.2f}\r\n" for x, a, b, c, e in t.itertuples())); print("GATE HISTORY", len(t), str(t.index[0])[:10], str(t.index[-1])[:10], "days with a buy allowed", int(((t.ry > 0) | (t.dxy > 0)).sum()))


if __name__ == "__main__": main(*sys.argv[1:])
