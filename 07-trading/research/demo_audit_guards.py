"""A598 (31 Dec 2026): two closures the live gold bot makes that the research list never had, put onto the list.

The list behind every reported backtest (research/validation/final-bot-account-trades.csv, variant v1.8, 2016-2026)
lets each trade run to its own exit. The bot on the demo also:
  NEWS    within 120 minutes before a high-impact US release closes positions, losers first then the largest, until a
          3% jump against the net book would cost at most 2% of the account (CMSNREngine.NewsDerisk);
  FRIDAY  from Friday 22:00 server closes positions, losers first, until stop risk is at most 1.25% of the account and
          the worst-case weekend gap (3.75% of price a lot) is at most 3% of the account (CGuardCoordinator.WeekendRiskCut).
Both are replayed here on OANDA 1-minute prices with a fixed $10,000 account (today's loss is left out of the news room,
which is kind to the list). News times: the same ones the test already blocks entries around (payrolls by rule, ISM x2,
ADP, plus the research event file when present); the bot's MT5 calendar has more, so NEWS is a floor, not the full effect.
Usage (from 07-trading): python3 research/demo_audit_guards.py /tmp/oanda_m1.parquet. Research only: no orders."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
SPREAD, ACCOUNT, JUMP, JUMP_BUDGET, NEWS_MIN = 0.20, 10_000.0, 0.03, 0.02, 120
FRI_HOUR, FRI_RISK, GAP, GAP_BUDGET = 22, 0.0125, 0.0375, 0.03


def cut_times(idx: pd.DatetimeIndex, events_srv: pd.DatetimeIndex, news: bool, friday: bool) -> list:
    """Sorted (minute index, kind) of every cut that has a price bar within the hour after it."""
    out = []
    if news:
        for t in events_srv - pd.Timedelta(minutes=NEWS_MIN):
            i = int(np.searchsorted(idx.values, np.datetime64(t)))
            if i < len(idx) and idx[i] - t <= pd.Timedelta("60min"):
                out.append((i, "news"))
    if friday:
        days = pd.date_range(idx[0].normalize(), idx[-1].normalize(), freq="1D")
        for t in days[days.dayofweek == 4] + pd.Timedelta(hours=FRI_HOUR):
            i = int(np.searchsorted(idx.values, np.datetime64(t)))
            if i < len(idx) and idx[i] - t <= pd.Timedelta("60min"):
                out.append((i, "friday"))
    return sorted(set(out))


def replay(m: pd.DataFrame, t: pd.DataFrame, cuts: list) -> pd.DataFrame:
    """t: t_in, t_out, side (+1/-1), entry, stop, lot, usd. Adds usd_g (money with the closures) and cut (why closed)."""
    o = m.open.values; idx = m.index.values; n = len(t)
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = t.side.values.astype(float); en = t.entry.values; lot = t.lot.values; risk = np.abs(en - t.stop.values) * lot * 100.0
    d = o[np.minimum(a, len(o) - 1)] - np.where(s > 0, en - SPREAD, en)
    end = x.copy(); usd = t.usd.values.astype(float).copy(); why = np.array([""] * n, dtype=object)
    order = np.argsort(a, kind="stable"); ptr = 0; live: list[int] = []
    for c, kind in cuts:
        while ptr < n and a[order[ptr]] < c:
            live.append(int(order[ptr])); ptr += 1
        live = [j for j in live if end[j] > c]
        if not live:
            continue
        px = lambda j: o[c] - d[j] + (0.0 if s[j] > 0 else SPREAD)
        pl = {j: s[j] * (px(j) - en[j]) * lot[j] * 100.0 for j in live}

        def close(j):
            usd[j] = pl[j]; end[j] = c; why[j] = kind; live.remove(j)
        for _ in range(200):
            if not live:
                break
            if kind == "news":
                net = sum(s[j] * lot[j] for j in live)
                if abs(net) * 100.0 * o[c] * JUMP <= JUMP_BUDGET * ACCOUNT:
                    break
                side = [j for j in live if s[j] * net > 0]
                close(max(side, key=lambda j: (pl[j] < 0) * 1e6 + lot[j]))
            else:
                total = sum(risk[j] for j in live); worst = sum(max(risk[j], GAP * o[c] * lot[j] * 100.0) for j in live)
                losers = [j for j in live if pl[j] < 0]
                if total > FRI_RISK * ACCOUNT:
                    close(max(losers or live, key=lambda j: risk[j]))
                elif worst > GAP_BUDGET * ACCOUNT:
                    close(max(losers or live, key=lambda j: lot[j]))
                else:
                    break
    return t.assign(usd_g=usd, cut=why, t_out_g=idx[end])


def row(t: pd.DataFrame, col: str) -> dict:
    u = t[col]; w = u > 0; c2 = u - 20.0 * t.lot
    if not len(t):
        return dict(trades=0)
    return dict(trades=len(t), win=round(float(w.mean()), 3), usd=round(float(u.sum())), usd_double_costs=round(float(c2.sum())),
                avg_win=round(float(u[w].mean()), 2) if w.any() else 0.0, avg_loss=round(float(u[~w].mean()), 2) if (~w).any() else 0.0, best_trade=round(float(u.max())),
                top20_share=round(float(u.nlargest(20).sum() / max(u[w].sum(), 1e-9)), 2), losing_years=int((c2.groupby(t.t_in.dt.year).sum() < 0).sum()))


def events(m: pd.DataFrame) -> pd.DatetimeIndex:
    import live_gates as L, stack_hours_v17 as SH
    from winner_anatomy import utc_to_srv
    ev = pd.read_csv(SH.events_file(m)); eu = pd.DatetimeIndex(pd.to_datetime(ev.event_utc, utc=True).dt.tz_localize(None))
    e = utc_to_srv(eu.append(L.extra_events(m.index[0], m.index[-1])).sort_values())
    return e[~e.isna()]


def main(path: str) -> int:
    import live_gates as L
    m = L.load(path); d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True); t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True)
    t["side"] = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1); ev = events(m)
    print("GUARD list", len(t), "trades", t.t_in.min(), "to", t.t_in.max(), "| news times", len(ev), "(", round(len(ev) / max((m.index[-1] - m.index[0]).days / 30.4, 1), 1), "a month)", flush=True)
    hold = (t.t_out - t.t_in).dt.total_seconds() / 86400.0
    wk = t.t_out.dt.isocalendar().week.values != t.t_in.dt.isocalendar().week.values
    print("GUARD as the list is | held over a weekend:", int(wk.sum()), "trades, $", round(float(t.usd[wk].sum())), "| held 3 days or more:", int((hold >= 3).sum()),
          "trades, $", round(float(t.usd[hold >= 3].sum())), "| all others: $", round(float(t.usd[hold < 3].sum())), flush=True)
    for name, nw, fr in (("news cut only", True, False), ("friday cut only", False, True), ("both", True, True)):
        g = replay(m, t, cut_times(m.index, ev, nw, fr)); hit = g.cut != ""
        print("GUARD", name, "| closed early:", int(hit.sum()), "| those trades made $", round(float(g.usd[hit].sum())), "on the list and $", round(float(g.usd_g[hit].sum())), "with the cut", flush=True)
        for span, lo, hi in (("2016-2026", "2016", "2027"), ("2016-2024", "2016", "2025"), ("2025-2026", "2025", "2027")):
            k = (g.t_in >= lo) & (g.t_in < hi)
            print("GUARDROW", name, "|", span, "| list:", row(g[k], "usd"), "| with cut:", row(g[k], "usd_g"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
