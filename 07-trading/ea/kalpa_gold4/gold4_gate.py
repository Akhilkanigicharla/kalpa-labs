"""A648: writes the gate file for KalpaGold4: are real yields or the dollar lower than 20 of their own days ago? Each figure is used only from the day it was public (2 and 5 days later), as in research/gold3s.py.
Usage: python3 gold4_gate.py "<MT5 folder>/MQL5/Files/gold4_gate.csv". FRED's public files, standard library only. Run once a day."""
import csv
import datetime as dt
import io
import os
import sys
import urllib.request


def falling(series, lag, today):
    """True when the last public value is below the one 20 values before it; None when there is too little data."""
    v = [(d, x) for d, x in series if d + dt.timedelta(days=lag) <= today]
    return v[-1][1] < v[-21][1] if len(v) > 20 else None


def fred(sid):
    raw = urllib.request.urlopen(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", timeout=60).read().decode(); out = []
    for r in list(csv.reader(io.StringIO(raw)))[1:]:
        try: out.append((dt.date.fromisoformat(r[0]), float(r[1])))
        except ValueError: pass
    return out


def known(series, lag, today, back=0):
    """The last value that was public: gold's own volatility index, for the wall rules of KalpaExtra."""
    v = [x for d, x in series if d + dt.timedelta(days=lag) <= today]; return v[-1 - back] if len(v) > back else 0.0


def main(path):
    today = dt.date.today(); a, b = falling(fred("DFII10"), 2, today), falling(fred("DTWEXBGS"), 5, today)
    if a is None or b is None: sys.exit("FRED gave too little data: the old file stays, and the bot stops H4 buys once it is too old")
    try: v = fred("GVZCLS"); g, g5 = known(v, 2, today), known(v, 2, today, 5)
    except OSError: g = g5 = 0.0                                  # only the wall rules and the vega opinion wait
    tmp = path + ".new"; open(tmp, "w", encoding="ascii").write(f"{today:%Y.%m.%d};{int(a)};{int(b)};{g:.2f};{g5:.2f}\n"); os.replace(tmp, path); print(today, "real yields falling:", a, "dollar falling:", b)


if __name__ == "__main__":
    main(sys.argv[1])
