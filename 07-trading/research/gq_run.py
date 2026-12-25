"""A585 runner for the quant-grade gold brain (rules: research/gold-quant-brain-2026-12-25.md, written before any result).
  prep     PRICES VOL OUT MACRO   entries, exits, inputs, look-ahead test, random entries, idea checks
  predict  OUT KIND [Y0 Y1]       out-of-sample predictions of one model (KIND: base ridge lgbm10 lgbm20 lgbm tabicl gru)
  finish   OUT                    the model years the predict jobs did not finish
  verdicts OUT TRIALS.CSV         writes each version's pass or fail into the trial log
  judge    OUT                    all versions against the demo setup, the choice rule, the report file
From 07-trading. Research only: no server, no orders. Not investment advice."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))
import gq_inputs as G  # noqa: E402
import gq_judge as J  # noqa: E402
import gq_models as MD  # noqa: E402
import gq_sim as Q  # noqa: E402

V = HERE / "validation"; ORDER = MD.MENU + ["O"]
KINDS = ["base", "ridge", "lgbm10", "lgbm20", "lgbm", "tabicl", "gru"]


def say(tag, x):
    print(tag, json.dumps(x, default=str), flush=True)


def clock_check(m):
    """Is the trade list on the same clock as the prices? Median gap between a trade's entry and the price at its minute,
    for clocks 0 to 4 hours apart. (The live EA feeds the brain UTC hours; the training list's hour must match.)"""
    d = pd.read_csv(V / "final-bot-account-trades.csv", parse_dates=["t_in"]); d = d[d.variant == "v1.8"]; out = {}
    for h in range(-4, 5):
        p = m.open.reindex(d.t_in + pd.Timedelta(hours=h)); out[f"{h:+d}h"] = round(float(np.nanmedian(np.abs(p.values - d.entry.values))), 3)
    say("CLOCK v1.8 list vs prices (server time), median $ gap", out)


def simulate(m, t, friday):
    o, h, l = (m[c].values for c in ("open", "high", "low")); idx = m.index; sl = Q.slip_array(idx); fr = Q.friday_cut(idx); s = t.side.values.astype(np.int64)
    a = np.searchsorted(idx.values, t.t_in.values); x = np.minimum(np.searchsorted(idx.values, t.t_out.values), len(idx) - 1); out = {}
    for k in ORDER:
        r, e, p, kd, sf = Q.manage_all(o, h, l, sl, fr, a, x, s, t.entry.values, t.stop.values, np.array(Q.EXITS[k]), Q.SPREAD, Q.BUF, friday)
        ns = idx.values.astype("datetime64[ns]"); out[k] = dict(r=r, end=ns[e], peak=p, kind=kd, safe=ns[sf])
    return out


def random_entries(m, t, sims, draws=100, seed=3):
    """Same count, minute of day, side, stop size (as a share of price) and holding time, on random days within 60 days."""
    o, h, l = (m[c].values for c in ("open", "high", "low")); idx = m.index.values; sl = Q.slip_array(m.index); fr = np.zeros(len(m), bool)
    k = np.flatnonzero(t.t_in.values >= np.datetime64("2017-01-01")); tt = t.iloc[k]; a0 = np.searchsorted(idx, tt.t_in.values); x0 = np.minimum(np.searchsorted(idx, tt.t_out.values), len(idx) - 1)
    s = tt.side.values.astype(np.int64); w = tt.w.values; rng = np.random.default_rng(seed); res = {q: [] for q in ORDER}; frac = tt.risk_px.values / tt.entry.values
    for _ in range(draws):
        sh = rng.integers(5, 61, len(k)) * rng.choice([-1, 1], len(k)); want = tt.t_in.values + sh.astype("timedelta64[D]"); a = np.minimum(np.searchsorted(idx, want), len(idx) - 2)
        ok = (np.abs(idx[a] - want) <= np.timedelta64(10, "m")); a = np.where(ok, a, a0); x = np.minimum(a + (x0 - a0), len(idx) - 1)
        e = o[a] + np.where(s > 0, Q.SPREAD, 0.0); d = frac * e; st = e - s * d
        for q in ORDER:
            r, en, *_ = Q.manage_all(o, h, l, sl, fr, a, x, s, e, st, np.array(Q.EXITS[q]), Q.SPREAD, Q.BUF, False); nr = Q.net_r(r, d, s, idx[a], idx[en])
            res[q].append(float(np.average(nr[ok], weights=w[ok])))
    out = {}
    for q in ORDER:
        real = float(np.average(Q.net_r(sims[q]["r"][k], tt.risk_px.values, s, tt.t_in.values, sims[q]["end"][k]), weights=w))
        out[q] = dict(bot=round(real, 4), random_mean=round(float(np.mean(res[q])), 4), random_best=round(max(res[q]), 4), beats=int(sum(real > z for z in res[q])), of=draws)
    say("RANDOM_ENTRIES net R a trade at double costs, 2017-2026", out); return out


def idea_checks(t, F, Y, seed=9):
    """The ideas still marked untested: opening/closing candle and psychology. Trades that agree against random subsets."""
    yr = pd.DatetimeIndex(t.t_in).year.values; rng = np.random.default_rng(seed); out = {}
    tests = {"day candle so far agrees": F.oc_dayopen > 0, "yesterday's candle agrees": F.oc_prevday > 0, "London first hour agrees": F.oc_london > 0,
             "2+ of the last 3 trades lost": F.ps_loss3 >= 2, "0 of the last 3 trades lost": F.ps_loss3 == 0, "same setup's last trade won": F.ps_setup_last > 0}
    for nm, k in tests.items():
        for ex, col in (("A", 0), ("O", 4)):
            for lab, y0, y1 in (("2017-2024", 2017, 2024), ("2025-2026", 2025, 2026)):
                q = (yr >= y0) & (yr <= y1); z = Y[q, col]; kk = k.values[q]; n = int(kk.sum())
                if n < 30:
                    continue
                mu = float(z[kk].mean()); rd = np.array([z[rng.choice(len(z), n, replace=False)].mean() for _ in range(500)])
                out[f"{nm} | exit {ex} | {lab}"] = dict(trades=n, r=round(mu, 4), all_r=round(float(z.mean()), 4), beats_random=round(float((rd < mu).mean()), 3))
    for a, b in out.items():
        say("IDEA " + a, b)
    return out


def trade_list(m):
    """The demo's entries. From 2016 on: the list as every earlier test used it, unchanged. 2010-2015: the same code asked to
    start in 2010 (quick_exits_v15.FIRST cuts it at 2016) with its yearly setup gate run from 2011 (brain_all.FIRST_TEST; each
    year still learns only from earlier years), used only as training years. Rows from 2016 on that differ between
    the two builds are counted, never mixed in."""
    import brain_all as BA
    import quant_ml_run as QR
    import quick_exits_v15 as QE
    cols = ["t_in", "t_out", "name", "side", "entry", "stop", "r", "w"]; old = QE.FIRST, BA.FIRST_TEST; late = QR.build_v20(m)[cols]
    try:
        QE.FIRST, BA.FIRST_TEST = 2010, 2011; early = QR.build_v20(m)[cols]
    finally:
        QE.FIRST, BA.FIRST_TEST = old
    cut = pd.Timestamp("2016-01-01"); key = ["t_in", "name"]; both = late.merge(early[early.t_in >= cut][key], on=key, how="outer", indicator=True)._merge.value_counts()
    say("LIST_CHECK from 2016: same trades in both builds, only in the usual one, only in the 2010 one", [int(both.get(k, 0)) for k in ("both", "left_only", "right_only")])
    t = pd.concat([early[early.t_in < cut], late[late.t_in >= cut]]).sort_values("t_in", kind="mergesort").reset_index(drop=True); y = t.t_in.dt.year
    say("LIST_BY_YEAR trades, average R before the bot's exits", {int(k): [len(g), round(float(g.r.mean()), 3)] for k, g in t.groupby(y)}); say("LIST_BEFORE_2016 by setup", t.name[t.t_in < cut].value_counts().to_dict()); return t


def prep(prices, vol_path, out, macro_csv):
    import live_gates as L
    import quant_ml_run as QR
    from winner_anatomy import utc_to_srv
    out = Path(out); out.mkdir(parents=True, exist_ok=True); t0 = time.time(); m = L.load(prices); info = dict(prices=[str(m.index[0]), str(m.index[-1])]); clock_check(m)
    v = pd.read_parquet(vol_path); vol = pd.Series(v.vol.values, index=utc_to_srv(pd.DatetimeIndex(v.time_utc).tz_localize(None))); vol = vol[~vol.index.duplicated()].sort_index()
    t = trade_list(m); t = t[(t.t_out <= m.index[-1])].reset_index(drop=True)
    t["side"] = np.where(t.side.astype(float) > 0, 1, -1); t["risk_px"] = (t.entry - t.stop).abs()
    t = t[t.risk_px > 0].reset_index(drop=True); info["trades"] = len(t); say("LIST", dict(n=len(t), first=t.t_in.min(), last=t.t_in.max(), names=t.name.value_counts().to_dict(), sec=round(time.time() - t0)))
    sims = simulate(m, t, False); fri = simulate(m, t, True); end = np.max(np.vstack([sims[k]["end"].astype("datetime64[ns]").astype("int64") for k in ORDER]), axis=0).astype("datetime64[ns]")
    Y = np.column_stack([Q.net_r(sims[k]["r"], t.risk_px.values, t.side.values, t.t_in.values, sims[k]["end"]) for k in ORDER])
    refs = dict(events=QR.events(m), macro=G.macro_frame(macro_csv), cot=G.cot_frame(V / "cot-gold-managed-money-2006-2026.csv"), news=G.news_frame(V / "gold-news-tone-gdelt-2017-2026.csv"))
    F = G.build(m, vol, t, refs, sims["A"]["end"], sims["A"]["r"]); say("INPUTS", {c: round(float(F[c].notna().mean()), 2) for c in F.columns}); print("SEC", round(time.time() - t0), flush=True)
    bad, compared = G.leak_test(m, vol, t, refs, sims["A"]["end"], sims["A"]["r"]); reg = G.regime_leak_test(m, t)
    if reg:
        bad["vol_rank250"] = bad["hmm_hivol"] = reg
    info["leak"] = dict(changed=bad, trades_compared=compared, inputs=F.shape[1]); say("LOOKAHEAD_TEST", info["leak"]); F = F.drop(columns=list(bad)); print("SEC", round(time.time() - t0), flush=True)
    names = list(F.columns); info["inputs"] = names; info["top20"] = MD.top20(F.values, np.clip(Y[:, :4], *MD.CLIP), end, t.t_in.values, names); say("TOP20", info["top20"])
    info["random"] = random_entries(m, t, sims); info["ideas"] = idea_checks(t, F, Y); S = MD.sequences(m, vol, t)
    t.to_parquet(out / "trades.parquet"); F.to_parquet(out / "inputs.parquet"); np.savez_compressed(out / "arrays.npz", Y=Y, S=S, end=end)
    for lab, z in (("sims", sims), ("fri", fri)):
        np.savez_compressed(out / f"{lab}.npz", **{f"{k}_{q}": z[k][q] for k in ORDER for q in ("r", "end", "peak", "safe")})
    (out / "info.json").write_text(json.dumps(info, default=str)); print("PREP_DONE", round(time.time() - t0), flush=True)


def load(out):
    out = Path(out); t = pd.read_parquet(out / "trades.parquet"); F = pd.read_parquet(out / "inputs.parquet"); z = np.load(out / "arrays.npz"); return t, F, z["Y"], z["S"], z["end"], json.loads((out / "info.json").read_text())


def predict(out, kind, y0=2015, y1=2026):
    """One file a year, written as soon as that year is done; years already on disk are skipped, so a stopped job carries on."""
    todo = [y for y in range(int(y0), int(y1) + 1) if not (Path(out) / f"pred_{kind}_{y}.npz").exists()]
    if not todo:
        return
    t, F, Y, S, end, info = load(out); setup = F.setup.values.astype(int); cols = {"lgbm10": G.E10, "lgbm20": info["top20"]}.get(kind, list(F.columns))
    X = F[[c for c in cols if c in F]].values
    for y in todo:
        p = MD.walk("lgbm" if kind.startswith("lgbm") else kind, X, Y[:, :4], S, t.t_in.values, end, setup, range(y, y + 1)); f = Path(out) / f"pred_{kind}_{y}.npz"
        np.savez_compressed(f.with_suffix(".tmp.npz"), p=p); f.with_suffix(".tmp.npz").rename(f)


def finish(out):
    """Whatever model years the parallel jobs left undone."""
    for k in KINDS:
        predict(out, k)


def write_verdicts(info, path):
    """The 32 versions' rows in trials.csv: pass or fail and the numbers, whatever they are."""
    import csv
    import io
    R = info["results"]; lines = Path(path).read_bytes().decode().split("\n"); head = next(csv.reader([lines[0].rstrip("\r")]))
    at = {c: head.index(c) for c in ("strategy", "dsr", "pbo", "oos_trades", "verdict")}
    for i, x in enumerate(lines):                                        # only this study's lines are rewritten; older rows stay byte for byte
        if ",H-quant-brain-a585," not in x:
            continue
        end = "\r" if x.endswith("\r") else ""; c = next(csv.reader([x.rstrip("\r")])); q = R.get(c[at["strategy"]])
        if q:
            s, w, r = q["sel"], q["weak"], q["rules"]; bad = " ".join(k[0] for k, v in r["checks"].items() if not v)
            c[at["dsr"]], c[at["pbo"]], c[at["oos_trades"]] = str(r["dsr"]), str(info["choice"]["pbo"]), str(s["trades"])
            c[at["verdict"]] = f"{'pass' if r['passed'] else 'fail (rules ' + bad + ')'}: 2017-2024 ${s['profit']:,} worst drop ${s['worst_drop']:,}; 2025-2026 ${w['profit']:,} at double costs, simulated"
        else:
            c[at["verdict"]] = "not finished: model missing from the run"
        f = io.StringIO(); csv.writer(f, lineterminator="").writerow(c); lines[i] = f.getvalue() + end
    Path(path).write_bytes("\n".join(lines).encode())


def sims_of(out, lab):
    z = np.load(Path(out) / f"{lab}.npz"); return {k: {q: z[f"{k}_{q}"] for q in ("r", "end", "peak", "safe")} for k in ORDER}


def book(t, sims, pick, size, keep_min, double=True):
    """Account replay of one version. pick = position in ORDER; -1 = outside the test years."""
    ok = pick >= 0; ix = np.flatnonzero(ok); tt = t.iloc[ix].reset_index(drop=True); g = lambda q: np.choose(pick[ix], [sims[k][q][ix].astype("datetime64[ns]").astype("int64") if q in ("end", "safe") else sims[k][q][ix] for k in ORDER])  # noqa: E731
    acc = Q.account(tt, g("r"), g("end").astype("datetime64[ns]"), g("safe").astype("datetime64[ns]"), size[ix], keep_min, double); return acc, g("peak")


def judge(out):
    import gq_report as RPT
    t, F, Y, S, end, info = load(out); sims, fri = sims_of(out, "sims"), sims_of(out, "fri"); yr = pd.DatetimeIndex(t.t_in).year.values; n = len(t); test = yr >= 2015; preds = {}
    for k in KINDS:
        p = np.full((n, 4), np.nan)
        for f in Path(out).glob(f"pred_{k}_*.npz"):
            q = np.load(f)["p"]; r = np.isfinite(q).all(axis=1); p[r] = q[r]
        if np.isfinite(p[yr >= 2017]).all():
            preds[k] = p
        else:
            say("MODEL_MISSING", k); info.setdefault("missing", []).append(k)
    if all(k in preds for k in ("ridge", "lgbm", "tabicl", "gru")):
        preds["ens"] = np.mean([preds[k] for k in ("ridge", "lgbm", "tabicl", "gru")], axis=0)
    say("RANK_CORRELATION prediction vs net R, exits A C D B, 2017-2024", {k: [round(float(pd.Series(p[(yr >= 2017) & (yr <= 2024), j]).corr(pd.Series(Y[(yr >= 2017) & (yr <= 2024), j]), method="spearman")), 3) for j in range(4)] for k, p in preds.items()})
    one = np.ones(n); fx = lambda j: np.where(test, j, -1)  # noqa: E731
    dp, ds = MD.demo_copy(F[G.E10].values, Y, t.t_in.values, end); books = {"DEMO now (v2.6 brain + sizer)": (dp, ds, False)}
    refs = {"His rule alone (A)": (fx(0), one, True), "v2.2 alone (B)": (fx(3), one, True), "Breakeven then own exit (C)": (fx(1), one, True), "C + lock at 1.5R (D)": (fx(2), one, True),
            "Setups' own exits, no breakeven (reference)": (fx(4), one, True), "DEMO brain, small lots kept at 0.01": (dp, ds, True)}
    E = F[G.E10].values; lp, ls = MD.demo_copy(E, Y, t.t_in.values, end, live=MD.live_clock(E, t.t_in.values, G.E10)); refs["DEMO before the clock fix of 25 Dec (hour read in UTC)"] = (lp, ls, False)
    vers = {}
    for k, p in preds.items():
        for mn, menu in J.MENUS.items():
            for sk in (False, True):
                a, b, _ = J.policy(p, menu, yr, sk); vers[f"{k} {mn} {'may skip' if sk else 'size only'}"] = (a, b, True)
    res = {}; days = {}
    for nm, (a, b, km) in {**books, **refs, **vers}.items():
        acc, pk = book(t, sims, a, b, km); res[nm] = dict(sel=J.row(acc, pk, *J.SEL), weak=J.row(acc, pk, *J.WEAK)); days[nm] = J.daily(acc, *J.SEL)
        acc1, pk1 = book(t, sims, a, b, km, False); res[nm]["sel_normal_cost"] = J.row(acc1, pk1, *J.SEL); res[nm]["weak_normal_cost"] = J.row(acc1, pk1, *J.WEAK)
        say("ROW " + nm + " | 2017-2024 double", res[nm]["sel"]); say("ROW " + nm + " | 2025-2026 double", res[nm]["weak"])
    D = "DEMO now (v2.6 brain + sizer)"; bd = pd.DatetimeIndex(sorted(set().union(*[set(d.index) for d in days.values()]))); M = pd.DataFrame({k: d.reindex(bd, fill_value=0.0) for k, d in days.items()}); pv = float(J.pbo(M[list(vers)].values)); var = float((M[list(vers)].mean() / M[list(vers)].std()).var())
    say("PBO all versions", round(pv, 3)); passed = {}; grp = np.array([f"{a}{b}" for a, b in zip(t.name, yr)])
    for nm, (a, b, km) in vers.items():
        bp = J.boot((M[nm] - M[D]).values); r = J.rules(res[nm]["sel"], res[D]["sel"], bp, 100, pv); beat = -1
        if all(v for k, v in r["checks"].items() if k[0] in "1234"):
            k, mn = nm.split()[:2]; beat = 0
            for sd in range(100):
                qa, qb, _ = J.policy(J.shuffled(preds[k], grp, sd), J.MENUS[mn], yr, "may skip" in nm); ac, _ = book(t, sims, qa, qb, km); y = pd.DatetimeIndex(ac.t_in).year; beat += res[nm]["sel"]["profit"] > ac.usd[(y >= 2017) & (y <= 2024)].sum()
        r = J.rules(res[nm]["sel"], res[D]["sel"], bp, beat, pv); r["dsr"] = round(J.dsr(M[nm].values, var), 3); res[nm]["rules"] = r; say("RULES " + nm, r)
        if r["passed"]:
            passed[nm] = res[nm]["sel"]
    res[D]["dsr"] = round(J.dsr(M[D].values, var), 3); final = dict(pbo=round(pv, 3), dsr_demo=res[D]["dsr"]); show = {}
    for mn, lab in (("R", "his breakeven rule on every trade"), ("F", "may use v2.2: breaks his breakeven rule on some trades")):      # two separate choices, never merged
        mine = [k for k in vers if k.split()[1] == mn]; ps = {k: v for k, v in passed.items() if k in mine}; pick = J.choose(ps); ok = bool(pick and J.weak_check(res[pick]["weak"], res[D]["weak"]))
        show[mn] = pick or max(mine, key=lambda k: res[k]["sel"]["profit"] / max(1, res[k]["sel"]["worst_drop"])); final[mn] = dict(menu=lab, passed=list(ps), chosen=pick, weak_check=ok, shown=show[mn])
    say("CHOICE", final); sens = {}
    for nm in (show["R"], show["F"], D, "His rule alone (A)", "v2.2 alone (B)"):
        a, b, km = {**books, **refs, **vers}[nm]; ac, pk = book(t, fri, a, b, km); sens[nm] = dict(sel=J.row(ac, pk, *J.SEL), weak=J.row(ac, pk, *J.WEAK)); say("FRIDAY_CLOSE_IN_PROFIT " + nm, {q: [sens[nm][q]["profit"], sens[nm][q]["worst_drop"]] for q in ("sel", "weak")})
    info.update(results=res, choice=final, shown=show, friday=sens); (Path(out) / "result.json").write_text(json.dumps(info, default=str, indent=1)); (Path(out) / "result.md").write_text(RPT.markdown(info)); (Path(out) / "message.txt").write_text(RPT.message(info)); print("JUDGE_DONE", flush=True)


if __name__ == "__main__":
    {"prep": prep, "predict": predict, "judge": judge, "finish": finish, "verdicts": lambda o, f: write_verdicts(json.loads((Path(o) / "result.json").read_text()), f)}[sys.argv[1]](*sys.argv[2:])
