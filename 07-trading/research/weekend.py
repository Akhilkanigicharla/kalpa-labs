"""A661: the weekend relearn. Plan and marks: weekend-relearn-2027-01-02.md, written before its first run.
Usage: weekend.py FB_DIR M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv GC_1M.csv OLD_DIR OUT_DIR [YYYY-MM-DD of the Monday]. Simulated lessons and the demo's real closed trades; no server, no orders, not investment advice."""
from __future__ import annotations

import datetime as dt
import re
import subprocess
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import brain_file as BF  # noqa: E402
import demo_audit_data as DA  # noqa: E402
import demo_debug as DD  # noqa: E402
import fb_core as C  # noqa: E402
import fb_run as B  # noqa: E402
import gold_brain as G  # noqa: E402
import high_win_more as M5  # noqa: E402
import self_update as S  # noqa: E402
import ten_a_day as T  # noqa: E402
from winner_anatomy import utc_to_srv  # noqa: E402

EA, LOG = HERE.parent / "ea", []; ns = lambda v: np.asarray(v).astype("datetime64[ns]"); W13 = 13; OWN = 5.0  # noqa: E731


def say(name, what):
    LOG.append(f"{name}: {what}"); A.say(name, what)


def to_utc(srv):
    ny = pd.DatetimeIndex(srv) - pd.Timedelta("7h"); return ny.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")


def broker_utc(t):
    """The demo broker's server clock is UTC+2 in winter and UTC+3 in summer on Europe's dates (its own prices, 26 to 30 October 2026: gold opens at 00:00, not 01:00). New York + 7 hours is right outside two to three weeks in March and one in autumn."""
    return pd.DatetimeIndex(t).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")


def broker(price, folder, out):
    """The same with the broker's own 1-minute prices (branch mt5-tester-results, written by the demo server) after the public file's last minute; None when they aren't there or aren't newer."""
    f = Path(folder) / "prices_XAUUSD_M1.csv"
    if not f.exists(): return None
    b = pd.read_csv(f); b["utc"] = broker_utc(pd.to_datetime(b.time_server, format="%Y.%m.%d %H:%M")); b = b[b.utc.notna()]; b.index = utc_to_srv(pd.DatetimeIndex(b.utc).tz_localize(None)); b = b[~b.index.duplicated()].sort_index(); m = B.prices(price); j = m.index.intersection(b.index); add = b[b.index > m.index[-1]]
    if len(add) < 300 or len(j) < 1000: return None
    off = (b.close[j] - m.close[j]); d = pd.read_parquet(price); n = add[["open", "high", "low", "close"]].copy(); n["vol"] = add.tick_volume.values * float(m.vol[j].sum() / max(b.tick_volume[j].sum(), 1)); n.insert(0, "time_utc", add.utc.values); n["time_utc"] = pd.DatetimeIndex(n.time_utc).tz_localize("UTC"); n = n.dropna(); n["time_utc"] = n.time_utc.astype(d.time_utc.dtype) if d.time_utc.dt.tz is not None else n.time_utc.dt.tz_localize(None).astype(d.time_utc.dtype)
    p = Path(out) / "m1.parquet"; pd.concat([d, n[[c for c in d.columns if c in n]]], ignore_index=True).to_parquet(p, index=False); back = B.prices(p); say("PRICES", dict(source="the broker's own 1-minute prices after the public file's last minute", public_file_ends=str(m.index[-1]), minutes_added=len(n), last=str(back.index[-1]), minutes_in_both=len(j), broker_minus_public_in_dollars=[round(float(off.quantile(q)), 2) for q in (.05, .5, .95)])); return p


def newest(price, gc, out):
    """The price file with the days the public source does not reach, in the same form, so every test reads it unchanged."""
    m = B.prices(price); z, info = DD.splice(m, gc, DA.real_trades()); add = z[z.index > m.index[-1]]; d = pd.read_parquet(price); n = add[["open", "high", "low", "close", "vol"]].copy(); n.insert(0, "time_utc", to_utc(add.index)); n = n.dropna(); n["time_utc"] = n.time_utc.astype(d.time_utc.dtype) if d.time_utc.dt.tz is not None else n.time_utc.dt.tz_localize(None).astype(d.time_utc.dtype)
    p = Path(out) / "m1.parquet"; pd.concat([d, n[[c for c in d.columns if c in n]]], ignore_index=True).to_parquet(p, index=False); back = B.prices(p); assert back.index[-1] == add.index[-1] if len(add) else True; say("PRICES", info | dict(minutes_added=len(n), last=str(back.index[-1]))); return p


def rank_ic(p, y):
    return float(pd.Series(p).corr(pd.Series(y), method="spearman")) if len(p) > 20 else float("nan")


def clearly_worse(new, old, draws=10000):
    """A666: new, old = one list of results for each week. True when at least 95% of the redrawn sets of weeks say that the new brain's picks do worse, or when it picks nothing."""
    a, b = (np.array([[len(w), float(np.sum(w))] for w in z]) for z in (new, old))
    if a[:, 0].sum() == 0: return True
    if b[:, 0].sum() == 0: return False
    i = np.random.default_rng(666).integers(0, len(a), (draws, len(a))); A, B = a[i].sum(1), b[i].sum(1); ok = (A[:, 0] > 0) & (B[:, 0] > 0); return bool((A[ok, 1] / A[ok, 0] < B[ok, 1] / B[ok, 0]).mean() >= .95)


def half(fx, price, ext, macro, at, old, out):
    m, tp, t, n, Z, x, names = M5.ready(fx, price, ext, macro, True, True); net, tin, end = Z.net.values, ns(np.r_[t, t]), ns(Z.end.values); win = net > 0; done = end < at; weeks = [at - np.timedelta64(7 * k, "D") for k in range(W13, 0, -1)]; keep, T.SEEDS = T.SEEDS, range(3)
    fresh, stale = np.full((2 * n, 2), np.nan), np.full((2 * n, 2), np.nan); tr = np.flatnonzero(end < weeks[0]); S0 = T.brains(x[tr], net[tr], tin[tr], weeks[0])
    for a in weeks:
        k = np.flatnonzero((tin >= a) & (tin < a + np.timedelta64(7, "D")) & done); tr = np.flatnonzero(end < a)
        if len(k): stale[k] = T.ask(S0, x[k]); fresh[k] = T.ask(T.brains(x[tr], net[tr], tin[tr], a), x[k])
    T.SEEDS = keep; k = np.flatnonzero(np.isfinite(fresh[:, 0])); tr = np.flatnonzero(done); M = T.brains(x[tr], net[tr], tin[tr], at); L = [c.booster_ for c, _ in M] + [r.booster_ for _, r in M]; new = BF.pack(L, names); raw = np.column_stack([b.predict(x[k].astype(float), raw_score=True) for b in L]); gap = float(np.abs(BF.score(new, x[k].astype(float)) - raw).max()); o = old if old else BF.from_mqh(EA / "kalpa_half/HalfModel.mqh", "HF_")
    r1 = BF.answers(BF.score(new, x[k].astype(float))); r0 = BF.answers(BF.score(o, x[k].astype(float))); cut = BF.cuts(EA / "kalpa_half/HalfCuts.mqh"); over = [int(((r[:, 0] >= cut[10][0]) & (r[:, 1] > 0)).sum()) for r in (r0, r1)]; q = lambda r: [round(S.rank(r[k, 0], win[k]), 4), round(float(net[k][(r[k, 0] >= cut[10][0]) & (r[k, 1] > 0)].mean()), 4) if ((r[k, 0] >= cut[10][0]) & (r[k, 1] > 0)).any() else None]  # noqa: E731
    picks = lambda r: [net[j[(r[j, 0] >= cut[10][0]) & (r[j, 1] > 0)]] for j in (k[(tin[k] >= a) & (tin[k] < a + np.timedelta64(7, "D"))] for a in weeks)]; f, s, same = q(fresh), q(stale), rank_ic(r0[:, 0], r1[:, 0]); marks = {"reader gives the same answers": gap < 1e-6 and bool(np.isfinite(r1).all()), "agrees with the old brain in the main": same >= .6, "learning every weekend was not worse than standing still": f[0] >= s[0] - .01, "its picks did not do clearly worse than the old brain's": not clearly_worse(picks(fresh), picks(stale)), "trades about as often": .5 * over[0] <= over[1] <= 2 * max(over[0], 1)}
    say("HALF-HOUR BRAIN", dict(learned_from=f"{len(tr)} half-hour moments, {str(tin[tr].min())[:10]} to {str(tin[tr].max())[:10]}", last_13_weeks=f"{len(k)} moments", ranking_and_result_renewed_each_weekend=f, ranking_and_result_left_as_it_was=s, agrees_with_old=round(same, 3), half_hours_over_the_limit_old_and_new=over, reader_gap=gap)); return new, marks, 0 if f[0] >= .51 and (f[1] or 0) > 0 else max(2, int(round(f[0] * 1e4))) if np.isfinite(f[0]) else 1, x[k][:3].astype(float), names      # A666: rests unless it ranks at 0.51 or more and its picks made money after costs


def own_trades():
    """Every closed trade of the demo: the first file (44, to 28 December 2026) and every later one beside it, no trade twice; KALPA_NEW_TRADES = what demo_trades.py read from the terminal's journal this weekend. The late file of 31 December was missing until 2 January 2027."""
    new = Path(os.environ.get("KALPA_NEW_TRADES", "")); late = [new] if new.is_file() and len(pd.read_csv(new)) else []
    R = pd.concat([DA.real_trades(f) for f in [DA.REAL, *sorted(set(DA.REAL.parent.glob("demo-real-trades-*.csv")) - {DA.REAL}), *late]], ignore_index=True); R = R.drop_duplicates(["t_in", "entry", "side", "lot"]).reset_index(drop=True); say("REAL DEMO TRADES", dict(closed=len(R), won=int((R.usd > 0).sum()), lost=int((R.usd <= 0).sum()), dollars=round(float(R.usd.sum()), 2), last=str(R.t_out.max()))); return R


def lot(fb, fx, price, ext, macro, at, old, out):
    rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = B.prices(price); tp = A.Test(m, rd(ext), rd(macro).ry); A.DAYS = tp.g.days; h1 = C.hourly(m); base = tp.book([tp.play(tp.F[n], name=n) for n in A.CORE]); F0 = C.inputs(m, h1, base.t_in, base.side.values, base.risk_px.values, A.ctx_for(base, fx, macro)); cols = list(F0); fbt, fbF, z = B.load(fb); ok = z["ok"]  # noqa: E731
    R = own_trades(); R = R[np.isfinite(R.stop) & ((R.entry - R.stop).abs() > .5) & (R.in_srv >= m.index[30000]) & (R.out_srv < m.index[-1])].reset_index(drop=True); own = pd.DataFrame(dict(t_in=R.in_srv, end=R.out_srv, side=R.side.astype(int), risk_px=(R.entry - R.stop).abs(), name=R.setup)); own["net"] = R.usd / (own.risk_px * R.lot * 100); own = own.sort_values("t_in", kind="stable").reset_index(drop=True); F2 = C.inputs(m, h1, own.t_in, own.side.values, own.risk_px.values, A.ctx_for(own, fx, macro))
    big = pd.concat([F0, fbF[ok], F2], ignore_index=True)[cols].values.astype(float); y = np.r_[base.net.values, z["Y"][ok, 0], own.net.values]; tin = np.r_[ns(base.t_in), ns(fbt.t_in)[ok], ns(own.t_in)]; ten = np.r_[ns(base.end), z["end"][ok].astype("datetime64[ns]"), ns(own.end)]; w = np.r_[np.ones(len(base) + int(ok.sum())), np.full(len(own), OWN)]; good = np.isfinite(y)
    import lightgbm as lgb
    fit = lambda k: lgb.LGBMRegressor(random_state=B.SEED, **B.GB).fit(big[k], np.clip(y[k], *B.MD.CLIP), sample_weight=w[k])  # noqa: E731
    weeks = [at - np.timedelta64(7 * k, "D") for k in range(W13, 0, -1)]; fresh, stale = np.full(len(y), np.nan), np.full(len(y), np.nan); S0 = fit(np.flatnonzero(good & (ten < weeks[0])))
    for a in weeks:
        k = np.flatnonzero(good & (tin >= a) & (tin < a + np.timedelta64(7, "D")) & (ten < at))
        if len(k): stale[k] = S0.predict(big[k]); fresh[k] = fit(np.flatnonzero(good & (ten < a))).predict(big[k])
    tr = np.flatnonzero(good & (ten < at)); last = fit(tr); new = BF.pack([last.booster_], cols); k = np.flatnonzero(np.isfinite(fresh)); gap = float(np.abs(BF.score(new, big[k])[:, 0] - last.predict(big[k])).max()); o = old if old else BF.from_mqh(EA / "kalpa_gold4/Gold4Model.mqh", "FB_"); r0, r1 = BF.score(o, big[k])[:, 0], BF.score(new, big[k])[:, 0]
    f, s, same = rank_ic(fresh[k], y[k]), rank_ic(stale[k], y[k]), rank_ic(r0, r1); nb = len(base); p = last.predict(big[:nb]); p = np.sort(p[tin[:nb] >= at - np.timedelta64(730, "D")]); own_p = last.predict(big[-len(own):]) if len(own) else np.array([])
    # the limits for 0.5x, 1x and 1.5x: thirds of answers that were given before the trade was seen, as in the test; the yearly walk does that, so the limits move once a year, not every weekend
    marks = {"reader gives the same answers": gap < 1e-6 and bool(np.isfinite(r1).all()), "agrees with the old brain in the main": same >= .6, "learning every weekend was not worse than standing still": f >= s - .03}
    say("LOT BRAIN", dict(learned_from=f"{len(tr)} trades, {str(tin[tr].min())[:10]} to {str(tin[tr].max())[:10]}: {int((tr < nb).sum())} of the formula, {int(((tr >= nb) & (tr < nb + ok.sum())).sum())} of the other setups, {int((tr >= nb + ok.sum()).sum())} real demo trades ({int((own.net > 0).sum())} won, {int((own.net <= 0).sum())} lost) counted {OWN:.0f} times", newest_setup_trade=str(ns(fbt.t_in)[ok].max())[:10], last_13_weeks=f"{len(k)} trades", ranking_renewed_each_weekend=round(f, 4), ranking_left_as_it_was=round(s, 4), agrees_with_old=round(same, 3), reader_gap=gap)); return new, marks, not f > 0, big[k][:3], cols


def before(name, at, branch="gold-weekend", tmp="/tmp/old-brain"):
    """A668: the brain this one is compared with is the newest one made for an EARLIER Monday. A second run in one weekend must not meet its own twin. None: there is no earlier one yet, so the brain built into the bots is used."""
    git = lambda *a: subprocess.run(["git", "-C", str(HERE), *a], capture_output=True, check=True).stdout  # noqa: E731
    try: git("fetch", "-q", "origin", branch); tip = git("rev-parse", "FETCH_HEAD").decode().strip(); days = sorted((d for d in git("ls-tree", "-d", "--full-tree", "--name-only", tip).decode().split() if re.fullmatch(r"\d{4}-\d\d-\d\d", d)), reverse=True)
    except subprocess.CalledProcessError as x: say(f"OLD {name}", f"the branch {branch} can't be read: {x.stderr.decode()[:200]}"); return None
    for d in days:
        try: p = Path(tmp) / f"{d}-{name}.bin"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(git("show", f"{tip}:{d}/kalpa_brain_{name}.bin")); q = BF.read(p)
        except (subprocess.CalledProcessError, AssertionError, ValueError, IndexError) as x: say(f"OLD {name}", f"{d} left out: {repr(x)[:200]}"); continue
        made_for = np.datetime64(q["monday"], "s")
        if made_for < at: say(f"OLD {name}", f"compared with the brain made for Monday {str(made_for)[:10]}, folder {d}"); return q
    say(f"OLD {name}", "no brain of an earlier Monday yet: compared with the one built into the bots"); return None


def main(fb, price, fx, ext, macro, gc, old, out, monday="", prices_of_broker="/tmp/broker"):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); d = dt.date.today(); at = np.datetime64(monday or str(d + dt.timedelta(days=(7 - d.weekday()) % 7 or 7)), "ns"); price = broker(price, prices_of_broker, out) or newest(price, gc, out); lines = [f"# The gold brain's weekend relearn for Monday {str(at)[:10]}", f"Made {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC on a cloud machine, market closed. Simulated lessons, plus the demo's own closed trades. Not a promise of profit.", ""]
    for name, run in (("lot", lambda o: lot(fb, fx, price, ext, macro, at, o, out)), ("half", lambda o: half(fx, price, ext, macro, at, o, out))):
        o = before(name, at); new, marks, alarm, rows, names = run(o); good = all(marks.values()); q = new if good else o or (BF.from_mqh(EA / "kalpa_gold4/Gold4Model.mqh", "FB_") if name == "lot" else BF.from_mqh(EA / "kalpa_half/HalfModel.mqh", "HF_")); BF.write(out / f"kalpa_brain_{name}.bin", q, names, rows, int((at - np.datetime64(0, "ns")) / np.timedelta64(1, "s")), alarm); BF.write(out / f"kalpa_brain_{name}_new.bin", new, names, rows, int((at - np.datetime64(0, "ns")) / np.timedelta64(1, "s")), alarm)
        say(f"MARKS {name}", marks | dict(kept="new" if good else "old", alarm=bool(alarm))); lines += [f"## {'The brain that picks the lot' if name == 'lot' else 'The half-hour brain (the 67% version)'}", f"- Kept for Monday: **the {'new' if good else 'old'} brain**" + ("" if good else ", because it missed: " + ", ".join(k for k, v in marks.items() if not v)), *[f"- {k}: {'yes' if v else 'no'}" for k, v in marks.items()], (f"- Skill test: {'RESTS' if alarm else 'TRADES'} until the next weekend, because over the last 13 weeks {'it ranked under 0.51' if alarm < 5100 and alarm else 'its picks made nothing after costs' if alarm else 'it ranked at 0.51 or more and its picks made money after costs'}{f' (ranking {alarm / 1e4:.4f}, 0.5 is no skill)' if alarm > 1 else ''}" if name == "half" else f"- Drift alarm: {'ON, normal size for every trade' if alarm else 'off'}"), ""]
    (out / "log.md").write_text("\n".join([*lines, "## The numbers", *[f"- {s}" for s in LOG]]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
