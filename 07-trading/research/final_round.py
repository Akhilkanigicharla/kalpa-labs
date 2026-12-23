"""A562: the final gold bot check before any real money (23 Dec 2026, Akhil: "i want one final gold bot because i am planning
to add real money"). Rules fixed before the run (research/final-gold-bot-2026-12-23.md, trials T0111-T0118).

  1. v2.0 = v1.9 + the advisory desk rule (A561 G3: skip a trade when the 24-hour forecast gives its direction under 40%,
     half size from 40% to 45%), next to v1.9, on the same data and account (fixed $10K, 0.30% x weight risk, 2% open-risk
     cap, $150 day stop, minimum-lot rule), 2017 to Dec 2026 out of sample.
  2. Robustness for both: (a) costs three times ($0.20 spread + $0.40 slippage) and four times; (b) a broker spread of
     $0.35 instead of $0.20; (c) swap: nights each trade is held x an assumed $50 per lot per night against the trade,
     both sides (to be replaced by the broker's own figure, which v2.0 logs at start); (d) Monte Carlo: 5,000 one-year
     paths of 20-day blocks of real days: profit range, chance of a losing year, worst drop range; (e) every year and
     the last 12 months; win rate, green days, average trades a day.
  3. Ideas Akhil gave that were never run on XAUUSD: the 13 Critical Trading daily rules (A249 code, long or flat on
     gold's daily bars) and the Turtle breakout (20/10 and 55/20 days, 2N stop, long or flat), with gold CFD costs counted
     twice ($0.40 a round trip) and 3% a year financing while held. A249 gates: train Sharpe > 0.5, profit in the last
     2 years (looked at once), better than 95% of random entries, PBO < 0.5, deflated Sharpe > 0.95.
Usage (from 07-trading): python3 research/final_round.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice. No promise of daily profit."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))
import brain_findings as BF  # noqa: E402
import brain_sizing as BS  # noqa: E402
import green_days as GD  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_brain_v2 as QB  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

from final_parts import SWAP_PER_LOT_NIGHT, CFD_FIN, gold_daily_ideas, money, monte_carlo, stats  # noqa: E402,F401


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = BF.features(m, v18); oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST)
    keep = np.where(oos, QF.q1_wild(t), True) & (t.t_in.values >= np.datetime64("2016-01-01"))
    base = t[keep].sort_values("t_in", kind="mergesort").reset_index(drop=True); boos = base.t_in.values >= np.datetime64(MB.FIRST_TEST)
    p = QB.forecast_prob(m, base); pdir = np.where(base.side.values > 0, p, 1 - p); nan = np.isnan(pdir)
    mu = np.where(boos & ~nan & (pdir < 0.40), 0.0, np.where(boos & ~nan & (pdir < 0.45), 0.5, 1.0))
    bots = {"v1.9": base, "v2.0 (v1.9 + desk rule)": base[mu > 0].assign(w=(base.w * mu)[mu > 0])}
    res = {"assumptions": dict(swap_per_lot_night=SWAP_PER_LOT_NIGHT, cfd_financing=CFD_FIN), "bots": {}}
    for nm, sel in bots.items():
        a = LA.account_fixed(sel[MB.COLS].sort_values("t_in").reset_index(drop=True)); d = a[(a.skip == "") & (a.t_in >= "2017-01-01")].copy()
        r = {}
        for k, kw in {"double costs": {}, "triple costs": dict(extra=0.40), "four times costs": dict(extra=0.60),
                      "spread $0.35": dict(spread_add=0.15), "swap $50/lot/night": dict(swap=SWAP_PER_LOT_NIGHT),
                      "triple costs + spread $0.35 + swap": dict(extra=0.40, spread_add=0.15, swap=SWAP_PER_LOT_NIGHT),
                      # A562: the demo broker's own figures, logged by v2.0 at start (23 Dec 13:38 server): spread 15 points
                      # ($0.15, under the replay's $0.20), swap long -12.60 / short -4.60 points = $12.60 / $4.60 a lot a night
                      "broker costs measured + $0.20 slippage": dict(extra=0.15, swap_long=12.60, swap_short=4.60),
                      "broker costs measured + $0.40 slippage": dict(extra=0.35, swap_long=12.60, swap_short=4.60)}.items():
            r[k] = stats(d, money(d, **kw))
        last = d[d.t_in >= d.t_in.max() - pd.Timedelta(days=365)]; r["last 12 months, double costs"] = stats(last, money(last))
        r["years, double costs"] = {int(y): round(float(money(g).sum()), 0) for y, g in d.groupby(d.t_in.dt.year)}
        r["months green, double costs"] = round(float((money(d).groupby(d.t_out.dt.to_period("M")).sum() > 0).mean()), 3)
        r["monte carlo, broker costs measured + $0.20 slippage"] = monte_carlo(d, money(d, extra=0.15, swap_long=12.60, swap_short=4.60))
        r["monte carlo, double costs"] = monte_carlo(d, money(d)); r["monte carlo, triple costs + swap"] = monte_carlo(d, money(d, extra=0.40, swap=SWAP_PER_LOT_NIGHT))
        res["bots"][nm] = r; print("BOT", nm, json.dumps(r, default=str), flush=True)
    res["daily ideas on XAUUSD"] = gold_daily_ideas(m)
    (out / "final-gold-bot-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
