"""A659: one bot with every part, all of them on or picked by the brain each month. Plan: one-bot-2027-01-02.md, written before any result.
Usage: one_bot.py PREDICTIONS_DIR (of high_win_more.py fit) FB_DIR M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv GVZ.csv OUT_DIR. Simulated, research only: no server, no orders, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import demo_versions as V  # noqa: E402
import fb_core as C  # noqa: E402
import gold_brain as G  # noqa: E402
import high_win as H  # noqa: E402
import ten_a_day as T  # noqa: E402

say, CORE, EQ = A.say, A.CORE, 9777.0; WEEK = np.timedelta64(7, "D")


def result(c, sized=None):
    """Each signal by itself: when it ended and what it made in its own risk, all orders together."""
    net = sum(np.where(q.on.values, q.usd.values, 0.0) for q in c["legs"]) / np.maximum(c["risk"], .01); k = np.flatnonzero(c["ok"]); return c["end"][k], net[k] * (1.0 if sized is None else sized[k])


def picked(ends, net, months):
    """For each month: 30 trades or more in the three years before, t of at least 1.0 on the weekly sums, and a gain over the last 12 months. Only trades that had ended."""
    o = np.argsort(ends, kind="stable"); e, r = ends[o], net[o]; on = np.zeros(len(months), bool)
    for j, a in enumerate(months):
        lo, mid, hi = np.searchsorted(e, [a - 156 * WEEK, a - 52 * WEEK, a]); x = r[lo:hi]
        if hi - lo < 30 or r[mid:hi].sum() <= 0: continue
        w = np.bincount(((a - e[lo:hi]) // WEEK).astype(int).clip(0, 155), x, 156); on[j] = w.mean() / max(w.std(ddof=1), 1e-9) * np.sqrt(156) >= 1.0
    return on


def only(part, allow):
    """A part with the signals of its switched-off months taken out."""
    ways, budget, size = part; return [dict(c, ok=c["ok"] & allow) for c in ways], budget, size


def main(preds, fb, price, fx, ext, macro, gvz, out):
    V.PER = ((2013, 2021), (2022, 2024), (2025, 2026), (2018, 2024), (2013, 2024)); Path(out).mkdir(parents=True, exist_ok=True); g = G.main(fb, price, fx, ext, macro, gvz, out, Path(out) / "lot.mqh", "all"); m, tp, D = g["m"], g["tp"], g["days"]; i = H.moments(m, tp.g.wide); t = m.index[i]; n = len(i); dist = T.stops(C.hourly(m), t); v = np.full((2 * n, 2), np.nan)
    for f in sorted(Path(preds).rglob("*.npz")): z = np.load(f); v[z["k"]] = np.mean([z[f"quarter-recent-{s}"] for s in T.SEEDS], axis=0)
    share = lambda q: EQ * .005 * np.array([g["W"].get(int(u), {}).get(q, 0) for u in g["year"][g["one"][q]["a"]]]) * g["scale"][g["one"][q]["a"]]  # noqa: E731
    row, w, _ = T.picks(v, t, n, 10); half = T.half_parts(tp, i, t.hour * 2 + t.minute // 30, dist, n, row, w); M = {("formula", q): ([g["one"][q]], share(q), g["brain"][q]) for q in CORE} | {("grid", q): (g["ways"][q], share(q), g["brain"][q]) for q in CORE} | {("half", q): p for q, p in half.items()} | {("setups" if q in g["own"] else "rules", q): ([c], np.full(len(c["a"]), EQ * .0025), g["part_brain"][q]) for q, c in g["parts"].items()}; say("PARTS", {b: sum(k[0] == b for k in M) for b in ("formula", "grid", "half", "setups", "rules")})
    months = pd.date_range("2013-01-01", "2027-01-01", freq="MS").values.astype("datetime64[ns]"); ix = m.index.values.astype("datetime64[ns]"); at = np.searchsorted(months, ix, "right") - 1; on = {}
    for k, (ways, _, size) in M.items():
        if k[0] != "half": e, r = result(ways[0], size); on[k] = picked(ix[e], r, months)
    say("EACH PART BY ITSELF", "trades, sum of results in its own risks, weekly t, for 2013 to 2021 | 2022 to 2024 | 2025 to 2026. A t over 5 means a fault in the part, not a find")
    for k, (ways, _, size) in M.items():
        if k[0] == "half": continue
        e, r = result(ways[0], size); q = pd.Series(r, index=ix[e]); z = {}
        for a, b in V.PER[:3]: x = q[(q.index.year >= a) & (q.index.year <= b)]; wk = x.groupby(x.index.normalize()).sum().reindex(pd.date_range(f"{a}-01-01", f"{b}-12-11"), fill_value=0.0).resample("W").sum(); z[f"{a}-{b}"] = [len(x), round(float(x.sum()), 1), round(float(wk.mean() / max(wk.std(), 1e-9) * np.sqrt(len(wk))), 2)]
        say(f"PART | {k[0]} | {k[1]}", z)
        e, r = result(ways[0]); yr = ix[e].astype("datetime64[Y]").astype(int) + 1970; say(f"ALONE | {k[0]} | {k[1]} | every lot the same: trades, real wins, tiny wins, losers, sum in its own risks after costs", {f"{a}-{b}": [len(x := r[(yr >= a) & (yr <= b)]), int((x >= .25).sum()), int(((x >= 0) & (x < .25)).sum()), int((x < 0).sum()), round(float(x.sum()), 1)] for a, b in V.PER[:3]})      # A667: for Antigravity, which has no lot brain
    h = [result(p[0][0], p[2]) for p in half.values()]; z = picked(ix[np.concatenate([a for a, _ in h])], np.concatenate([b for _, b in h]), months); on |= {k: z for k in M if k[0] == "half"}; say("SWITCHED ON, months of 168 (2013 to 2026), the busiest first", {f"{k[0]} {k[1]}": int(x[:-1].sum()) for k, x in sorted(on.items(), key=lambda q: -q[1][:-1].sum()) if x[:-1].any() and k[1] not in list(half)[1:]})
    say("PARTS ON, average of each year", {str(y): round(float(np.mean([sum(x[j] for k, x in on.items() if k[0] != "half") + z[j] for j in range(len(months)) if pd.Timestamp(months[j]).year == y])), 1) for y in range(2013, 2028)}); final = {f"{k[0]}|{k[1]}": bool(x[-1]) for k, x in on.items()}; Path(out, "parts-january-2027.json").write_text(json.dumps(final, indent=0)); say("ON IN JANUARY 2027", [k for k, x in final.items() if x and not (k.startswith("half") and k != "half|H00")])
    pick = {k: only(p, on[k][np.maximum(at[p[0][0]["a"]], 0)]) for k, p in M.items()}; keep = {k: M[k] if k[0] == "formula" else p for k, p in pick.items()}
    versions = {"Formula alone": {k: p for k, p in M.items() if k[0] == "formula"}, "Formula and grid": {k: p for k, p in M.items() if k[0] in ("formula", "grid")}, "1 everything on": M, "2 the brain picks the parts": pick, "3 the brain picks, the formula always on": keep}; J = {}

    def run(name, parts, cost=0.0, live=False):
        P = parts if not cost else {k: ([dict(c, legs=[q.assign(usd=q.usd - cost * q.on, r=q.r - cost / np.maximum(c["risk"], .01)) for q in c["legs"]]) for c in ways], b, s) for k, (ways, b, s) in parts.items()}; k, skip = G.account({"one": {f"{a}|{b}": p for (a, b), p in P.items()}}, EQ, 15, D, live_rules=live); return k, skip
    for name, parts in versions.items():
        k, skip = run(name, parts); J[name] = T.show(m, k); say(f"ONE | {name} | orders, real wins, tiny wins, losers, dollars, worst drop, orders a day", J[name] | dict(skipped=skip)); say(f"MODULES | {name}", {b: V.table(m, q) for b, q in k.groupby(k.part.str.split("|").str[0])}); d = k.groupby(m.index[k.e.values].normalize()).usd.sum().reindex(pd.bdate_range("2013-01-01", "2024-12-31"), fill_value=0.0); wk = d.resample("W").sum(); say(f"T | {name} | weekly t 2013 to 2024; without its best 1% of trades", [round(float(wk.mean() / wk.std() * np.sqrt(len(wk))), 2), round(float(np.sort(k.usd.values)[:-max(1, len(k) // 100)].sum()))]); k.assign(t_in=ix[k.i.values], t_out=ix[k.e.values]).to_parquet(Path(out) / f"one-{name[0]}.parquet"); say(f"COSTS | {name} | $0.20 an ounce more", V.table(m, run(name, parts, .2)[0]))
    # A664: as the bot has it (a part rests after 2 losers in a day, waiting orders count), and with every lot the same, for Antigravity's first numbers, which have no lot brain
    flat = lambda P: {k: (ways, b, np.ones(len(s))) for k, (ways, b, s) in P.items()}; on0 = {k: picked(ix[result(p[0][0])[0]], result(p[0][0])[1], months) if k[0] != "half" else on[k] for k, p in M.items()}; pick0 = {k: only(p, on0[k][np.maximum(at[p[0][0]["a"]], 0)]) for k, p in M.items()}  # noqa: E731
    plain = dict(zip(versions, ({k: p for k, p in M.items() if k[0] == "formula"}, {k: p for k, p in M.items() if k[0] in ("formula", "grid")}, M, pick0, {k: M[k] if k[0] == "formula" else p for k, p in pick0.items()})))
    for name in versions:
        for tag, parts, live in (("the bot's own day rules", versions[name], True), ("every lot the same", flat(plain[name]), False), ("the bot's own day rules, every lot the same", flat(plain[name]), True)): k, skip = run(name, parts, 0.0, live); say(f"RULES | {name} | {tag} | orders, real wins, tiny wins, losers, dollars, worst drop", V.table(m, k) | dict(skipped=skip, busiest_day=int(pd.Series(D[k.i.values]).value_counts().max())))
    s = {k: round(J[k]["2013-2021"][4] / max(J[k]["2013-2021"][5], 1), 2) for k in J}; say("PROFIT FOR EACH DOLLAR OF WORST DROP, 2013 to 2021", s); say("CHOSEN between 2 and 3", max([k for k in J if k[0] in "23"], key=s.get))


if __name__ == "__main__":
    main(*sys.argv[1:])
