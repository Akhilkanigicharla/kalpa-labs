"""A586 (25 Dec 2026): the checks the coordinator asked for before Monday, on the EA's real cost floor.

  table:     (overnight fees included at the demo broker's swap) his rule (exit A), v2.2 (exit B), exit brain (A or B per trade, walk-forward) and exit brain + lot sizer, test
             years 2018-2026 (each year trains only on trades closed before it), normal and double costs, worst drop,
             losing years; both "now" (the setup's own exit may close in loss) and v2.5 (his rule: never closes in loss).
             2025-2026 has been looked at twice before, so it is a weak check and is shown on its own line.
  leftovers: every trade the v2.5 bot still closes below entry, with its time, setup, and the slippage at that minute.
  gaps:      worst single trade and the worst weekend (all losers held over one weekend, loss past their stops).
Same trades, prices, lock floor and slippage as research/no_loss_close.py. Usage (from 07-trading):
python3 research/final_checks.py /tmp/oanda_m1.parquet. Research only. Demo only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import exit_brain as EB  # noqa: E402
import exit_brain_export as EX  # noqa: E402
import exits_v23 as X  # noqa: E402
import final_brain as FB  # noqa: E402
import no_loss_close as NL  # noqa: E402


SWAP_LONG, SWAP_SHORT = 0.126, 0.046      # $/oz a night: the demo broker's swap (-12.60 / -4.60 points, mode 1, EA log)


def swap_usd(t, e, idx, size):
    """Overnight fee for each trade: server midnights crossed, Wednesday night counted 3 times (weekend roll)."""
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1)
    d0 = t.t_in.values.astype("datetime64[D]"); d1 = pd.DatetimeIndex(idx[e]).values.astype("datetime64[D]")
    nights = (d1 - d0).astype(int); wed = np.array([np.busday_count(a, b, weekmask="0010000") for a, b in zip(d0, d1)])
    per = np.where(s > 0, SWAP_LONG, SWAP_SHORT)
    return (nights + 2 * wed) * per * t.lot.values * 100.0 * size


MIN_LOT, STEP, LOT_CAP, MIN_LOT_X, CAP_PCT = 0.01, 0.01, 0.10, 2.0, 2.0      # EA CMixEngine::Lot + inp_MixMinLotRiskX + 2% cap


def ea_lots(t, mult, balance=10000.0, floor_mode="ea"):
    """Lots the EA would send (A591, matches the quant task): target $ = balance x 0.25% x setup weight x sizer, rounded
    DOWN to 0.01; below 0.01 it takes 0.01 only if that risks at most 2x the target, else no trade. floor_mode "b": 0.01
    whenever the 1x size would have traded; "c": 0.01 on every setup."""
    tgt = balance * 0.0025 * t.w.values * mult; per = t.risk_px.values * 100.0
    lot = np.minimum(np.floor(tgt / per / STEP + 1e-9) * STEP, LOT_CAP)
    small = lot < MIN_LOT; ok = MIN_LOT * per <= MIN_LOT_X * tgt
    lot = np.where(small, np.where(ok, MIN_LOT, 0.0), lot)
    if floor_mode in ("b", "c"):
        t1 = balance * 0.0025 * t.w.values; one = np.floor(t1 / per / STEP + 1e-9) * STEP
        one_trades = (one >= MIN_LOT) | (MIN_LOT * per <= MIN_LOT_X * t1)
        lot = np.where((lot == 0) & (one_trades if floor_mode == "b" else True), MIN_LOT, lot)
    return lot


def capped(t, lot, e_idx, idx, balance):
    """Drop trades that would push open stop risk past 2% of the balance (EA cap), in time order."""
    risk = lot * t.risk_px.values * 100.0; keep = lot > 0; ends = idx[e_idx]; open_ = []
    for j in np.argsort(t.t_in.values, kind="stable"):
        if not keep[j]:
            continue
        now = t.t_in.values[j]; open_ = [(e, r) for e, r in open_ if e > now]
        if sum(r for _, r in open_) + risk[j] > CAP_PCT / 100.0 * balance:
            keep[j] = False; continue
        open_.append((ends[j], risk[j]))
    return np.where(keep, lot, 0.0)


def lot_row(t, r, e, lot, mask, idx):
    m = mask & (lot > 0); risk = lot * t.risk_px.values * 100.0
    sw = swap_usd(t, e, idx, lot / np.where(t.lot.values > 0, t.lot.values, 1))
    usd = (r * risk - sw)[m]; c2 = usd - (20.0 * lot)[m]
    out = dict(trades=int(m.sum()), largest_risk_usd=round(float(risk[m].max()), 2) if m.any() else 0, typical_risk_usd=round(float(np.median(risk[m])), 2) if m.any() else 0)
    for tag, v in (("normal", usd), ("double", c2)):
        ser = pd.Series(v, index=pd.DatetimeIndex(idx[e][m])).sort_index(); eq = ser.cumsum().values
        out[tag] = dict(usd=round(float(v.sum())), max_dd=round(float((np.maximum.accumulate(eq) - eq).max())) if len(eq) else 0)
    return out


def table_row(t, r, e, size, mask, idx):
    lotk = t.risk_px.values * t.lot.values * 100.0 * size
    usd = (r * lotk - swap_usd(t, e, idx, size))[mask]; c2 = usd - (20.0 * t.lot.values * size)[mask]
    out = {}
    for tag, v in (("normal", usd), ("double", c2)):
        s = pd.Series(v, index=pd.DatetimeIndex(idx[e][mask])).sort_index(); eq = s.cumsum().values
        yrs = pd.Series(v, index=t.t_in.dt.year.values[mask]).groupby(level=0).sum()
        out[tag] = dict(usd=round(float(v.sum())), max_dd=round(float((np.maximum.accumulate(eq) - eq).max())),
                        losing_years=int((yrs < 0).sum()), years=len(yrs))
    out["trades"] = int(mask.sum()); out["losers"] = int((r[mask] < 0).sum())
    out["swap_usd"] = round(float(swap_usd(t, e, idx, size)[mask].sum()))
    return out


def floor_compare(t, r, e, size, mask, idx, start=9748.40, floor=9300.0):
    """Akhil 25 Dec "Remove the floor": the demo from today's balance, on 2018-2026 trades at double costs, closed-trade
    equity. With the floor the account stops for good the first time equity is at or below $9,300 (its open trades
    would be closed there too; that is left out, so the floor case is if anything kinder than real)."""
    lotk = t.risk_px.values * t.lot.values * 100.0 * size
    c2 = (r * lotk - 20.0 * t.lot.values * size - swap_usd(t, e, idx, size))[mask]
    s = pd.Series(c2, index=pd.DatetimeIndex(idx[e][mask])).sort_index(); eq = start + s.cumsum()
    yrs = s.groupby(s.index.year).sum(); out = {"no floor": dict(end=round(float(eq.iloc[-1])), lowest=round(float(eq.min())), lowest_on=str(eq.idxmin().date()),
          worst_drop=round(float((eq.cummax() - eq).max())), worst_year=round(float(yrs.min())), worst_year_is=int(yrs.idxmin()))}
    hit = np.flatnonzero(eq.values <= floor)
    if len(hit):
        k = hit[0]; q = eq.iloc[:k + 1]; y = s.iloc[:k + 1].groupby(s.index[:k + 1].year).sum()
        out["with $9,300 floor"] = dict(stopped_on=str(eq.index[k].date()), end=round(float(q.iloc[-1])), worst_drop=round(float((q.cummax() - q).max())),
                                         worst_year=round(float(y.min())), trades_missed=int(len(s) - k - 1))
    else:
        out["with $9,300 floor"] = dict(stopped_on=None, note="never reached $9,300: same as no floor")
    return out


def main(path):
    import live_gates as L
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values; atr = X.atr_m15(m)
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True); t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1); slip = NL.slip_array(m.index)
    res = {}
    for mode, nlc in (("now", False), ("v2.5", True)):
        R, P, E, K, B = {}, {}, {}, {}, {}
        for k, nm in (("A", EB.A_NAME), ("B", EB.B_NAME)):
            v = np.array(X.VARIANTS[nm], dtype=np.float64)
            out = [NL.manage2(o, h, l, slip, int(a[j]), int(x[j]), int(s[j]), float(t.entry.iat[j]), float(t.stop.iat[j]),
                              float(t.r.iat[j]), v, X.SPREAD, nlc, NL.BUF) for j in range(len(t))]
            r, ei, pk, kd, bey = (np.array(z) for z in zip(*out))
            R[k], P[k], K[k], B[k] = r, pk, kd.astype(int), bey; E[k] = idx[ei.astype(int)].astype("datetime64[ns]")
        res[mode] = (R, P, E, K, B)
    names = sorted(t.name.unique())
    R0, _, E0, _, _ = res["now"]
    base = EB.features(m, atr, t, a, s, R0["A"], R0["B"], E0["A"], E0["B"])[EX.FEATS].copy()
    base["setup"] = t.name.map({n: i for i, n in enumerate(names)}).astype(float)
    tin = t.t_in.values
    for mode in ("now", "v2.5"):
        R, P, E, K, B = res[mode]
        closed = np.maximum(E["A"], E["B"])
        spans = [(closed < np.datetime64(f"{y}-01-01"), (tin >= np.datetime64(f"{y}-01-01")) & (tin < np.datetime64(f"{y + 1}-01-01")))
                 for y in range(2018, 2027)]
        test = (tin >= np.datetime64("2018-01-01")); weak = tin >= np.datetime64("2025-01-01"); early = test & ~weak
        ones = np.ones(len(t))
        rows = {"his rule (exit A)": (R["A"], np.searchsorted(idx, E["A"]), ones),
                "v2.2 (exit B)": (R["B"], np.searchsorted(idx, E["B"]), ones)}
        eb = FB.system(base.values, R, P, E, ["A", "B"], spans, sized=False)
        ebs = FB.system(base.values, R, P, E, ["A", "B"], spans, sized=True)
        rows["exit brain (A or B)"] = (eb[0], np.searchsorted(idx, eb[2]), ones)
        rows["exit brain + lot sizer"] = (ebs[0], np.searchsorted(idx, ebs[2]), ebs[3])
        for name, (r, e, size) in rows.items():
            e = np.minimum(e, len(idx) - 1)
            if mode == "v2.5":
                print("FLOOR", name, json.dumps(floor_compare(t, r, e, size, test, idx)), flush=True)
            for span, mk in (("2018-2026", test), ("2018-2024", early), ("2025-2026 weak check, seen twice", weak)):
                print("TABLE", mode, "|", name, "|", span, json.dumps(table_row(t, r, e, size, mk, idx)), flush=True)
    # A591: broker lots (rounded down to 0.01, min-lot rule, 2% cap) for the corrected table, and the sizer lot table
    R, P, E, K, B = res["v2.5"]; closed = np.maximum(E["A"], E["B"])
    spans = [(closed < np.datetime64(f"{y}-01-01"), (tin >= np.datetime64(f"{y}-01-01")) & (tin < np.datetime64(f"{y + 1}-01-01")))
             for y in range(2018, 2027)]
    eb = FB.system(base.values, R, P, E, ["A", "B"], spans, sized=False); ebs = FB.system(base.values, R, P, E, ["A", "B"], spans, sized=True)
    test = tin >= np.datetime64("2018-01-01"); one = np.ones(len(t))
    for name, (r, ee, mult) in {"his rule (exit A)": (R["A"], E["A"], one), "v2.2 (exit B)": (R["B"], E["B"], one),
                                "exit brain (A or B)": (eb[0], eb[2], one), "exit brain + lot sizer": (ebs[0], ebs[2], ebs[3])}.items():
        e = np.minimum(np.searchsorted(idx, ee), len(idx) - 1)
        lot = capped(t, np.where(test, ea_lots(t, mult), 0.0), e, idx, 10000.0)   # trades outside the test years have no exit
        for span, mk in (("2018-2026", test), ("2018-2024", test & (tin < np.datetime64("2025-01-01"))), ("2025-2026 weak check, seen twice", tin >= np.datetime64("2025-01-01"))):
            print("LOTTABLE", name, "|", span, json.dumps(lot_row(t, r, e, lot, mk, idx)), flush=True)
        bal = 9748.40 + np.cumsum(pd.Series((r * lot * t.risk_px.values * 100.0 - 20.0 * lot)[test], index=pd.DatetimeIndex(idx[e][test])).sort_index())
        print("LOWEST", name, json.dumps(dict(start="2018-01-01 at 9748.40, double costs, broker lots", lowest=round(float(bal.min())), on=str(bal.idxmin().date()),
              end=round(float(bal.iloc[-1])))), flush=True)
    e = np.minimum(np.searchsorted(idx, ebs[2]), len(idx) - 1)
    for span, mk in (("last 12 months", tin >= np.datetime64("2025-12-25")), ("2018-2026", test),
                     ("2018-2024", test & (tin < np.datetime64("2025-01-01"))), ("2025-2026 weak check", tin >= np.datetime64("2025-01-01"))):
        for tag, fm in (("a) as now", "ea"), ("b) 0.01 when the 1x size would have traded", "b"), ("c) 0.01 on every setup, 2% cap", "c")):
            lot = capped(t, np.where(mk, ea_lots(t, ebs[3], 9748.40, fm), 0.0), e, idx, 9748.40)
            print("SIZERTABLE", span, "|", tag, json.dumps(lot_row(t, ebs[0], e, lot, mk, idx)), flush=True)
    # leftovers and gaps, v2.5, his rule and v2.2
    R, P, E, K, B = res["v2.5"]
    lotk = t.risk_px.values * t.lot.values * 100.0
    for k in ("A", "B"):
        e = np.searchsorted(idx, E[k]); bad = ((K[k] == 0) | (K[k] == 3)) & (R[k] < 0)
        print("LEFTOVER", k, "count", int(bad.sum()), flush=True)
        for j in np.flatnonzero(bad)[:40]:
            print("LEFTOVER_TRADE", k, json.dumps(dict(t_in=str(t.t_in.iat[j]), exit=str(pd.Timestamp(E[k][j])), setup=t.name.iat[j],
                  kind=["own exit", "", "", "held then flat"][K[k][j]] if K[k][j] in (0, 3) else int(K[k][j]), r=round(float(R[k][j]), 3),
                  usd=round(float(R[k][j] * lotk[j]), 2), slip_at_minute=float(slip[e[j]]), stop_dist=round(float(t.risk_px.iat[j]), 2))), flush=True)
        usd = R[k] * lotk; w = int(np.argmin(usd))
        print("WORST_TRADE", k, json.dumps(dict(t_in=str(t.t_in.iat[w]), exit=str(pd.Timestamp(E[k][w])), setup=t.name.iat[w], usd=round(float(usd[w]), 2),
              r=round(float(R[k][w]), 2), past_stop_usd=round(float(B[k][w] * lotk[w]), 2))), flush=True)
        ex = pd.DatetimeIndex(E[k]); gap_bar = np.r_[True, np.diff(idx).astype("timedelta64[m]").astype(int) > 30][e]
        held_wk = gap_bar & (ex.weekday == 6) | gap_bar & (ex.weekday == 0) & (ex.hour < 2)
        wk = pd.Series((usd * held_wk), index=ex.to_period("W")).groupby(level=0).sum()
        pst = pd.Series(B[k] * lotk * held_wk, index=ex.to_period("W")).groupby(level=0).sum()
        print("WEEKEND_GAPS", k, json.dumps(dict(trades_stopped_at_reopen=int(held_wk.sum()), worst_weekend_loss_usd=round(float(wk.min()), 2),
              worst_weekend=str(wk.idxmin()), worst_weekend_past_stop_usd=round(float(pst.max()), 2),
              worst_single_gap_trade_usd=round(float(usd[held_wk].min()) if held_wk.any() else 0.0, 2))), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
