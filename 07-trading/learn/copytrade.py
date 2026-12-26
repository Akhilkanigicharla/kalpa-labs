"""A630: would following a known gold trader have paid, with a real follower's delay and costs? (25 Dec 2026)

Reads the public trade lists saved on 19 Dec 2026 (research/validation/live-gold-bots/*.csv), puts each on our clock by
matching its prices to 1-minute gold, then trades a follower at 0.01 lot (1 ounce):
  mirror    in and out with the leader, 1, 5 or 15 minutes late, our spread, slippage and overnight fee; no stop of our own
  his rule  in with the leader, stop at the leader's own stop or 1.5x ATR(14, 1 hour), then Akhil's rule: +0.5R -> entry plus
            costs, and only the stop closes a losing trade (the leader's exit closes winners only)
"at most 2 open" and "random days" were added after the first run (same marks) to tell the trader's skill from gold's own rise.
Marks accounts that raise the size after a loss (martingale) or stack trades (grid). The lists were picked because they
looked good, so every figure here flatters them; a list that fails even so is out, one that holds goes to a live check.
Usage (from 07-trading): python3 -m learn.copytrade M1.parquet OUT_DIR"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import sim
from .market import Market, load_parquet

LISTS = Path(__file__).resolve().parents[1] / "research" / "validation" / "live-gold-bots"
DELAYS = (1, 5, 15)
MARKS = dict(trades=100, days=365, pf=1.2, drop_share=0.5, good_months=0.55)    # written before the run


def load(path) -> pd.DataFrame:
    d = pd.read_csv(path); d = d[d.Symbol.astype(str).str.upper().str.startswith(("XAUUSD", "GOLD")) & d.Action.isin(["Buy", "Sell"])]
    f = "%d.%m.%Y %H:%M:%S"; t = pd.DataFrame(dict(o=pd.to_datetime(d["Open Date"], format=f, errors="coerce"), c=pd.to_datetime(d["Close date"], format=f, errors="coerce"),
                                                 side=np.where(d.Action == "Buy", 1, -1), lots=pd.to_numeric(d.Lots, errors="coerce"), px=pd.to_numeric(d.Open, errors="coerce"),
                                                 px_out=pd.to_numeric(d.Close, errors="coerce"), sl=pd.to_numeric(d.SL, errors="coerce"), profit=pd.to_numeric(d.Profit, errors="coerce")))
    return t.dropna(subset=["o", "c", "px"]).sort_values("o").reset_index(drop=True)


def clock(m: Market, t: pd.DataFrame) -> tuple:
    """Hours to add to the list's times: the shift with the smallest usual gap between its open prices and ours."""
    best = (9e9, 0)
    for k in range(-14, 15):
        i = np.searchsorted(m.idx.values, (t.o + pd.Timedelta(hours=k)).values.astype("datetime64[ns]"), "right") - 1; i = np.clip(i, 0, len(m.idx) - 1)
        g = float(np.median(np.maximum(0, np.maximum(m.l[i] - t.px.values, t.px.values - m.h[i])) + 0.1 * abs(m.c[i] - t.px.values))); best = min(best, (g, k))
    return best[1], round(best[0], 2)


def signs(t: pd.DataFrame) -> dict:
    """Martingale and grid signs in the list itself."""
    lost = t.profit.shift() < 0; up = (t.lots > t.lots.shift() * 1.2) & lost; ev = pd.concat([pd.Series(1, index=t.o), pd.Series(-1, index=t.c)]).sort_index(kind="stable").cumsum()
    return dict(size_up_after_loss=round(float(up.sum() / max(1, lost.sum())), 2), most_open=int(ev.max()), no_stop=round(float(t.sl.isna().mean()), 2), hold_minutes=round(float((t.c - t.o).dt.total_seconds().median() / 60), 1))


def table(usd: np.ndarray, when) -> dict:
    s = pd.Series(usd, index=pd.DatetimeIndex(when)).sort_index(); eq = np.r_[0, s.cumsum().values]; up, dn = s[s > 0].sum(), -s[s < 0].sum(); mon = s.resample("MS").sum()
    return dict(trades=len(s), net_usd=round(float(s.sum()), 2), pf=round(float(up / dn), 2) if dn > 0 else None, winners=int((s > 0).sum()), losers=int((s < 0).sum()), worst_trade=round(float(s.min()), 2),
                worst_drop=round(float((np.maximum.accumulate(eq) - eq).max()), 2), good_months=round(float((mon > 0).mean()), 2))


def at_most(a: np.ndarray, e: np.ndarray, most: int) -> np.ndarray:
    """Which trades a follower takes when only this many may be open at once (the demo's limit for one setup is 2)."""
    keep, live = np.zeros(len(a), bool), []
    for j in range(len(a)):
        live = [x for x in live if x > a[j]]
        if len(live) < most:
            keep[j] = True; live.append(e[j])
    return keep


def chance(m: Market, t: pd.DataFrame, copies=100, seed=3) -> dict:
    """Is it the trader or gold's rise? The same list with every trade moved to a random day within 30 days, same side, minute
    and holding time, followed 5 minutes late with his rule and at most 2 open: how many of 100 such copies earn less a trade."""
    rng = np.random.default_rng(seed); mine = follow(m, t, 5)[2]; got = []
    for _ in range(copies):
        k = pd.to_timedelta(rng.integers(-30, 31, len(t)), unit="D"); q = t.assign(o=t.o + k, c=t.c + k); q = q[q.o.dt.weekday < 5].sort_values("o"); r = follow(m, q, 5)[2]
        got.append(r["net_usd"] / r["trades"] if r else 0.0)
    return dict(beats=int((np.array(got) < mine["net_usd"] / mine["trades"]).sum()), copy_usd_a_trade=round(float(np.mean(got)), 2), usd_a_trade=round(mine["net_usd"] / mine["trades"], 2)) if mine else {}


def follow(m: Market, t: pd.DataFrame, delay: int) -> tuple:
    """-> (mirror, his rule, his rule with at most 2 trades open), each {trades, net $ at 0.01 lot, ...}."""
    late = np.timedelta64(delay, "m"); a = np.searchsorted(m.idx.values, t.o.values.astype("datetime64[ns]") + late, "left"); x = np.searchsorted(m.idx.values, t.c.values.astype("datetime64[ns]") + late, "left")
    ok = (a < len(m.idx) - 1) & (x < len(m.idx)) & (x > a) & ((m.idx.values[np.minimum(a, len(m.idx) - 1)] - t.o.values.astype("datetime64[ns]")) < np.timedelta64(30 + delay, "m"))
    a, x, u = a[ok], x[ok], t[ok].reset_index(drop=True); s = u.side.values
    if not len(u):
        return None, None, None
    swap = sim.nights(m.idx[a], m.idx[x]) * np.where(s > 0, sim.SWAP_LONG, sim.SWAP_SHORT) / 100
    mirror = table(s * (m.o[x] - m.o[a]) - sim.SPREAD - 2 * sim.SLIP - swap, m.idx[x])
    b = m.bars("H1"); j = np.maximum(m.last_closed("H1", m.idx.values[a]), 0); entry = m.o[a] + np.where(s > 0, sim.SPREAD, 0.0); own = s * (u.px.values - u.sl.values)
    risk = np.where(np.isfinite(own) & (own > 1.0) & (own < 60), own, 1.5 * b.atr.values[j]); risk = np.where(np.isfinite(risk), risk, 5.0)
    r, e, _, _ = sim.manage_all(m.o, m.h, m.l, m.slip, a.astype(np.int64), x.astype(np.int64), s.astype(np.int64), entry, entry - s * risk, np.array(sim.EXITS["A"], float), sim.SPREAD, sim.BUF, False)
    usd = sim.net_r(r, risk, s, m.idx[a], m.idx[e], False) * risk; two = at_most(a, e, 2); return mirror, table(usd, m.idx[e]), table(usd[two], m.idx[e[two]])


def verdict(sg: dict, days: int, runs: dict) -> str:
    why = []; k = MARKS
    if sg["size_up_after_loss"] > 0.2: why.append("raises size after losses")
    if sg["most_open"] > 4: why.append(f"{sg['most_open']} trades open at once")
    if days < k["days"]: why.append(f"record only {days} days")
    v = runs[5][1]
    if not v or v["trades"] < k["trades"]: why.append("too few trades")
    elif v["net_usd"] <= 0: why.append("a follower 5 minutes late loses under his rule")
    elif (v["pf"] or 9) < k["pf"] or v["worst_drop"] > k["drop_share"] * v["net_usd"] or v["good_months"] < k["good_months"]: why.append("too weak or too bumpy when followed")
    return "Out: " + "; ".join(why) if why else "Worth a live check in the shadow run"


def main(argv):
    m = Market(load_parquet(argv[0])); out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); res = {}
    for p in sorted(LISTS.glob("*-trades.csv")):
        t = load(p); t = t[t.o <= m.idx[-1]]
        if len(t) < 30:
            continue
        k, gap = clock(m, t); t = t.assign(o=t.o + pd.Timedelta(hours=k), c=t.c + pd.Timedelta(hours=k)); sg = signs(t); days = int((t.o.max() - t.o.min()).days); runs = {d: follow(m, t, d) for d in DELAYS}
        res[p.stem.replace("-trades", "")] = dict(first=str(t.o.min())[:10], last=str(t.o.max())[:10], days=days, clock_shift_h=k, price_gap=gap, leader_net_usd_per_oz=round(float((t.side * (t.px_out - t.px)).sum()), 2), **sg,
                                                  follow={d: dict(mirror=a, his_rule=b, two_open=c) for d, (a, b, c) in runs.items()}, chance=chance(m, t), verdict=verdict(sg, days, runs))
    (out / "copy-trading.json").write_text(json.dumps(res, indent=1) + "\n")
    rows = ["# Following known gold traders, simulated at 0.01 lot (1 ounce)", "", "All figures simulated, after our spread, slippage and overnight fee. The lists were chosen because they looked good, so they flatter.", "",
            "| Trader | Days | Usual hold | Own trades, no costs | Follower 1 min late | 5 min late | 15 min late | 5 min late with his rule | Losers | Worst drop | Same, at most 2 open | Worst drop | Beats random days | Verdict |", "|" + "---|" * 14]
    for n, r in res.items():
        f = r["follow"]; d = lambda q, w: "none" if not f[q][w] else f"${f[q][w]['net_usd']:,.0f}"; h = f[5]["his_rule"] or {}  # noqa: E731
        rows.append(f"| {n} | {r['days']} | {r['hold_minutes']:g} min | ${r['leader_net_usd_per_oz']:,.0f} | {d(1, 'mirror')} | {d(5, 'mirror')} | {d(15, 'mirror')} | {d(5, 'his_rule')} | {h.get('losers', 0)} of {h.get('trades', 0)} | ${h.get('worst_drop', 0):,.0f} | {d(5, 'two_open')} | ${(f[5]['two_open'] or {}).get('worst_drop', 0):,.0f} | {r['chance'].get('beats', 0)} of 100 | {r['verdict']} |")
    (out / "copy-trading.md").write_text("\n".join(rows) + "\n"); print("\n".join(rows)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
