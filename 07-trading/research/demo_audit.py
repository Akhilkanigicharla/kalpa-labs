"""A598 (31 Dec 2026): the gold backtest against the real demo record, trade by trade. Asked by Akhil: "you are giving
wrong backtest numbers that's why bot is losing the trades in the live".

Three checks, all printed (lines start with a tag so the log can be read back):
  FILL   every real demo trade walked through the test's own fill rules from its real entry: does the test end it the
         same way and for the same money? Also: what if the bot had left it alone, and what his profit rule would do.
  MATCH  the test's own entry rules run over the demo's weeks: which real trades the test also takes, which only the
         demo took, which only the test took, with entry, stop, exit and money side by side.
  LIST   the stored research list (the one behind every reported backtest number) for the same weeks.
Prices: OANDA 1-minute to its last public bar, Yahoo GC=F futures minutes after that (see demo_audit_data.splice).
Not in the test, so not replayed here: the tree gate and brain gate, daily trade limits, the day stop, restarts.
Usage (from 07-trading): python3 research/demo_audit.py /tmp/oanda_m1.parquet [/tmp/gc_1m.csv [/tmp/gc_5m.csv]]
Research only: no secrets, no server, no orders."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import demo_audit_data as D  # noqa: E402

RULE = [(0.5, 0.05), (1.5, 0.5), (2.5, 1.5)]      # his steps; "keep 60% from +4R" left out (no demo trade came near +4R)
TOL = {"Pullback M5": 12, "EMT M5": 12, "Pullback M15": 25, "Donchian M30": 45, "Donchian H1": 75, "Volume profile H1": 75,
       "Donchian H4": 250, "Williams breakout": 240}
KIND = {"stop loss hit": "stop", "target hit": "target"}
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 400)


def fill_replay(m: pd.DataFrame, real: pd.DataFrame, oanda_last) -> pd.DataFrame:
    o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values; rows = []
    for r in real.itertuples():
        a = int(np.searchsorted(idx, np.datetime64(r.in_srv))); base = dict(t_in_utc=r.t_in, setup=r.setup, ran_on=r.ran_on, real_end=KIND.get(r.reason, "own close"), real_usd=r.usd)
        if a >= len(idx) or (m.index[a] - r.in_srv) > pd.Timedelta("3min"):
            rows.append(dict(base, prices="none")); continue
        x = min(int(np.searchsorted(idx, np.datetime64(r.out_srv))), len(idx) - 1); k = r.lot * 100.0
        gap = o[a] - (r.entry - D.SPREAD if r.side > 0 else r.entry)
        px, i, kind, peak = D.walk(o, h, l, a, x, r.side, r.entry, r.stop, r.target)
        px2, i2, kind2, _ = D.walk(o, h, l, a, x, r.side, r.entry, r.stop, r.target, hold=5 * 1440)
        px3, i3, kind3, _ = D.walk(o, h, l, a, x, r.side, r.entry, r.stop, r.target, steps=RULE)
        usd = lambda p: round(r.side * (p - r.entry) * k, 2)
        rows.append(dict(base, prices="OANDA" if r.out_srv <= oanda_last else "futures", gap=round(gap, 2), test_end=kind, test_usd=usd(px),
                         diff=round(usd(px) - r.usd, 2), mins_apart=int((m.index[i] - r.out_srv).total_seconds() // 60),
                         best_r=round(peak, 2), alone_end=kind2, alone_usd=usd(px2), rule_end=kind3, rule_usd=usd(px3)))
    return pd.DataFrame(rows)


def _norm(t: pd.DataFrame, name: str, cfg: str = "") -> pd.DataFrame:
    side = np.where(t.side.astype(str).isin(["buy", "1", "1.0"]), 1, -1)
    ex = t.exit.values if "exit" in t.columns else t.entry.values + side * t.r.values * (t.entry - t.stop).abs().values
    return pd.DataFrame(dict(name=name, cfg=cfg, side=side, t_in=t.t_in.values, t_out=t.t_out.values, entry=t.entry.values, stop=t.stop.values, exit=np.round(ex, 2), r=t.r.values))


def sim_lists(m: pd.DataFrame) -> pd.DataFrame:
    """Every setup's trades from the test's own generators (the functions behind the research lists), on prices m."""
    import exhaustion_mean as EM, live_gates as L, new_families as N, stack_hours_v17 as SH, volume_profile as VP, world_cup as WC
    import demo_audit_why as W
    gs, ge = L.gates(m, events_csv=SH.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge); out = []; late = {}

    def clip(name, sig):                                    # the builders skip a trade whose exit has not come by the last bar
        sig, late[name] = W.clip_exit(sig, len(m)); return sig

    def add(what, fn):
        try:
            out.extend(fn())
        except Exception as e:                              # one broken generator must not hide the others
            print("GENFAIL", what, repr(e)[:300], flush=True)

    def lower():
        sigs = {n: clip(n, g) for n, g in SH.lower_signals(m).items()}; res = []
        for cfg, k, hr in (("k1h15", 1, 15), ("k2h23", 2, 23)):
            low = SH.lower_list(m, closed, sigs, k, hr)
            res += [_norm(g, n, cfg) for n, g in low.groupby("name")]
        return res
    add("lower four", lower)
    for name, sig in (("Donchian H4", lambda: N.donchian(m, "4h")), ("Volume profile H1", lambda: VP.signals(m, np.ones(len(m)))),
                      ("Williams breakout", lambda: WC.williams(m)), ("EMT M5", lambda: EM.signals(m))):
        add(name, lambda name=name, sig=sig: [_norm(N.trades(m, closed, clip(name, sig()), N.SPREAD), name)])
    for k, w in L.WEIGHTS.items():
        setup, side, tf = k.split()
        add(k, lambda k=k, w=w, setup=setup, side=side, tf=tf: [_norm(L.run(m, gs, ge, setup, side, tf, max_stop=1.5 * L.BUDGET * w, spread=L.SPREAD, cost=0.0), k)])
    print("UNENDED entries whose exit signal had not come by the last bar (the builders drop these):", late, flush=True)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def live_filter(sim: pd.DataFrame, balance: float = 9800.0) -> pd.DataFrame:
    """Keep the simulated trades the version running at that minute could have placed (setup on, mode, 0.01-lot rule)."""
    import live_gates as L, min_lot_v17 as ML, quick_exits_v15 as Q
    from winner_anatomy import srv_to_utc
    sim = sim.copy(); sim["t_in_utc"] = srv_to_utc(sim.t_in); sim["ran_on"] = [D.version_at(x) for x in sim.t_in_utc]
    keep, lots = [], []
    for r in sim.itertuples():
        v = D.rules_at(r.ran_on); ok = r.name in v["setups"]
        if ok and r.name in D.LOWER:
            ok = r.cfg == f"k{v['kmax']}h{v['last_hour']}"
        risk = abs(r.entry - r.stop); lot = 0.01
        if ok and r.name not in D.MSNR:
            lot = ML.make_lots(v["x"])(risk, balance * v["risk"] / 100.0 * Q.LOWER.get(r.name, 1.0)); ok = lot > 0
        keep.append(ok); lots.append(lot)
    sim["lot"] = lots; sim["usd"] = np.round(sim.side * (sim.exit - sim.entry) * sim.lot * 100.0, 2)
    return sim[np.array(keep, bool)].reset_index(drop=True)


def key(setup: str) -> str:
    if setup.startswith("MSNR "):
        a, b, tf = setup[5:].split(); return f"{a} {b} {tf[1:]}h"
    return setup


def match(real: pd.DataFrame, sim: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Each real trade against the nearest unused simulated trade of the same setup and side."""
    used, rows = set(), []
    for r in real.itertuples():
        k = key(r.setup); tol = pd.Timedelta(minutes=TOL.get(k, 360))
        c = sim[(sim.name == k) & (sim.side == r.side) & ((sim.t_in - r.in_srv).abs() <= tol) & ~sim.index.isin(used)]
        if k in D.MSNR:
            c = c[(c.entry - r.entry).abs() <= 3.0]
        row = dict(t_in_utc=r.t_in, setup=r.setup, ran_on=r.ran_on, real_usd=r.usd, real_end=KIND.get(r.reason, "own close"))
        if len(c):
            j = (c.t_in - r.in_srv).abs().idxmin(); s = sim.loc[j]; used.add(j)
            row.update(in_test="yes", mins_apart=int((s.t_in - r.in_srv).total_seconds() // 60), entry_diff=round(s.entry - r.entry, 2),
                       stop_diff=round(s.stop - r.stop, 2), test_r=round(float(s.r), 2), test_usd=round(float(r.side * (s.exit - s.entry) * r.lot * 100), 2),
                       test_hours=round((s.t_out - s.t_in).total_seconds() / 3600, 1), real_hours=round((r.out_srv - r.in_srv).total_seconds() / 3600, 1))
        else:
            row.update(in_test="no")
        rows.append(row)
    return pd.DataFrame(rows), sim[~sim.index.isin(used)]


def tally(d: pd.DataFrame, col: str) -> str:
    d = d.dropna(subset=[col]); w = d[col] > 0
    if not len(d):
        return "0 trades"
    return (f"{len(d)} trades, {int(w.sum())} won ({w.mean():.0%}), ${d[col].sum():+.2f}, average win ${d[col][w].mean() if w.any() else 0:.2f}, "
            f"average loss ${d[col][~w].mean() if (~w).any() else 0:.2f}")


def main(oanda: str, gc1: str | None = None, gc5: str | None = None) -> int:
    import live_gates as L
    m = L.load(oanda); real = D.real_trades(); oanda_last = m.index[-1]
    g1, g5 = D.gc_bars(gc1), D.gc_bars(gc5)
    gc = g1 if g5 is None else (g5 if g1 is None else pd.concat([g5[g5.index < g1.index[0]], g1]))
    for nm, g in (("1m", g1), ("5m", g5)):
        print("FUTURES", nm, "none" if g is None else f"{len(g)} bars {g.index[0]} to {g.index[-1]} (server time)", flush=True)
    m2, info = D.splice(m, gc, real); print("JOIN", info, flush=True)
    print("REAL", tally(real, "usd"), flush=True)
    for v, g in real.groupby("ran_on", sort=False):
        print("REALV", v, "|", tally(g, "usd"), flush=True)
    #--- FILL
    f = fill_replay(m2, real, oanda_last); print("FILL table\n" + f.to_string(), flush=True)
    ok = f[f.prices != "none"]
    if len(ok):
        same = (ok.real_end == ok.test_end) & ((ok["diff"].abs() <= 1.0) | (ok["diff"].abs() <= 0.1 * ok.real_usd.abs()))
        print("FILL same ending and money within $1 or 10%:", int(same.sum()), "of", len(ok), "| no prices for", int((f.prices == "none").sum()), flush=True)
        for src, g in ok.groupby("prices"):
            print("FILL", src, "| real:", tally(g, "real_usd"), "| test fill rules:", tally(g, "test_usd"), "| left alone 5 days:", tally(g, "alone_usd"), "| his rule:", tally(g, "rule_usd"), flush=True)
        print("FILL all | real:", tally(ok, "real_usd"), "| test fill rules:", tally(ok, "test_usd"), "| left alone:", tally(ok, "alone_usd"), "| his rule:", tally(ok, "rule_usd"), flush=True)
        news = ok[real.reason.reindex(ok.index).str.contains("news")]
        print("FILL closed before news | real:", tally(news, "real_usd"), "| left alone:", tally(news, "alone_usd"), flush=True)
    #--- MATCH
    sim = sim_lists(m2[m2.index >= "2026-03-01"])
    if len(sim):
        raw = sim[sim.t_in >= "2026-11-27"].reset_index(drop=True); sim = live_filter(raw)
        sim = sim[sim.ran_on != "before the demo"].reset_index(drop=True)
        mt, extra = match(real, sim); print("MATCH table\n" + mt.to_string(), flush=True)
        print("MATCH real trades the test also takes:", int((mt.in_test == "yes").sum()), "of", len(mt), flush=True)
        both = mt[mt.in_test == "yes"]
        print("MATCH both | real:", tally(both, "real_usd"), "| test:", tally(both, "test_usd"), flush=True)
        print("MATCH only real | ", tally(mt[mt.in_test == "no"], "real_usd"), flush=True)
        print("MATCH only test | ", tally(extra, "usd"), "| trades still open at the last price:", int((extra.t_out >= m2.index[-1]).sum()), flush=True)
        import demo_audit_why as W, new_families as N, stack_hours_v17 as SH
        mm = m2[m2.index >= "2026-03-01"]; gs, ge = L.gates(mm, events_csv=SH.events_file(mm), extended=True)
        W.show(mm, real, mt, N.closed_mask(mm, gs, ge), TOL, raw, sim)
        print("ONLYTEST table\n" + extra[["t_in_utc", "name", "cfg", "ran_on", "side", "entry", "stop", "exit", "t_out", "r", "lot", "usd"]].assign(r=extra.r.round(2)).to_string(), flush=True)
        for v, g in sim.sort_values("t_in").groupby("ran_on", sort=False):
            print("TESTV", v, "| test, same weeks:", tally(g, "usd"), flush=True)
        print("TEST all, same weeks:", tally(sim, "usd"), "| OANDA part:", tally(sim[sim.t_in <= oanda_last], "usd"), "| futures part:", tally(sim[sim.t_in > oanda_last], "usd"), flush=True)
    #--- LIST
    lst = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"]); lst = lst[lst.variant == "v1.8"]
    print("LIST v1.8 ends", lst.t_in.max(), "| whole list:", tally(lst, "usd"), "| from 1 Nov 2026:", tally(lst[lst.t_in >= "2026-11-01"], "usd"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
