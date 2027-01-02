"""A669: the real grid's worst grids, order by order, from the bot's own code: what each lost as a share of the account at that moment, and why two orders of one grid could both lose. Usage: grid_look.py WORK_DIR FILES (as one_check.py). Simulated. Research only."""
import sys
from pathlib import Path

import pandas as pd

import one_check as O
import run_check as K


def main(work, *files):
    out = Path(work); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = K.B.prices(files[0]); tp = K.A.Test(m, rd(files[1]), rd(files[2]).ry); K.inputs(m, tp.sp, files[2], files[3], out)  # noqa: E731
    t, _ = O.play("look", O.G4, ["InpMagicBase=770500", "InpGrid=5", "InpMaxDay=15"], out, "9777"); t = t.sort_values(["magic", "t_in", "t_out"]).reset_index(drop=True); t["no"] = t.note.str.extract(r" L(\d+)$")[0].fillna(1).astype(int); t["grid"] = (t.no == 1).groupby(t.magic).cumsum(); t["full"] = t.usd / ((t.entry - t.stop).abs() * 100 * t.lot)
    c = t.sort_values("t_out"); bal = lambda s: 9777 + c.usd[c.t_out <= s].sum(); day = lambda s: str(pd.to_datetime(s, unit="s"))  # noqa: E731
    g = [(k, x, x.usd.sum(), bal(x.t_in.min())) for k, x in t.groupby(["magic", "grid"])]; share = sorted((round(100 * u / b, 2), day(x.t_in.min()), round(u, 1), round(b), len(x)) for k, x, u, b in g)
    O.say("LOOK | the ten worst grids: % of the account then, when, dollars, account, orders", share[:10]); O.say("LOOK | grids that lost more than 1%, more than 1.1%, more than 1.5%", [sum(s[0] < -q for s in share) for q in (1, 1.1, 1.5)]);
    risk = pd.Series([100 * x.iloc[0].lot * 100 * abs(x.iloc[0].entry - x.iloc[0].stop) / b for k, x, u, b in g]); O.say("LOOK | what the first order had at risk, % of the account: middle, largest", [round(float(risk.median()), 2), round(float(risk.max()), 2)])
    two = [(k, x) for k, x, u, b in g if (x.full < -.25).sum() > 1]; O.say("LOOK | grids with two or more losing orders (more than a quarter of the risk)", len(two))
    for k, x in two[-25:]: O.say("TWO", "; ".join(f"L{r.no} {day(r.t_in)} {'buy' if r.side > 0 else 'sell'} {r.entry:.2f} stop {r.stop:.2f} out {day(r.t_out)} {r.exit:.2f} {r.how} {r.usd:.1f}" for r in x.itertuples()))


if __name__ == "__main__":
    main(*sys.argv[1:])
