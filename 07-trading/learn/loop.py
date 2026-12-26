"""A630: the gold learning loop, run by .github/workflows/gold-learn.yml on free GitHub machines without Claude.

  python3 -m learn.loop fetch STATE ITEMS     read new things (network, no keys)
  python3 -m learn.loop build STATE ITEMS     free models turn them into rules (model keys, no price work)
  python3 -m learn.loop test  STATE M1        judge the rules and the machine's own mixes (no keys)
  python3 -m learn.loop shadow STATE M1 M5    run the rules in the shadow on live prices, move rules up or down
  python3 -m learn.loop report STATE          write today's page
STATE is a checkout of the branch gold-learn: queue.json, sources.csv, trials.csv, ladder.json, shadow-trades.csv,
demo-candidates.json, state.json, days/. Nothing here places an order."""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import pandas as pd

from . import ladder as L
from . import spec as S

WANT = {"arxiv": 5, "books": 3, "github": 3, "hugging": 2}
MIX_A_RUN, MIX_SECONDS = 1500, 300                       # the machine's own rules, and the most time they may take


class State:
    def __init__(self, root):
        self.root = Path(root); self.root.mkdir(parents=True, exist_ok=True)
        self.state = self.load("state.json", {"looks": 0, "looks_day": {}, "cursor": {}, "mix_seed": 1, "tried": 0}); self.queue = self.load("queue.json", []); self.ladder = self.load("ladder.json", {})

    def load(self, name, empty):
        p = self.root / name; return json.loads(p.read_text()) if p.exists() else empty

    def frame(self, name):
        p = self.root / name; return pd.read_csv(p) if p.exists() and p.stat().st_size > 5 else pd.DataFrame()

    def add(self, name, rows):
        if rows:
            old = self.frame(name); new = pd.DataFrame(rows); (pd.concat([old, new], ignore_index=True) if len(old) else new).to_csv(self.root / name, index=False)

    def save(self):
        for n, v in (("state.json", self.state), ("queue.json", self.queue), ("ladder.json", self.ladder)):
            (self.root / n).write_text(json.dumps(v, indent=1, sort_keys=True) + "\n")


def now():
    return pd.Timestamp.now("UTC").tz_localize(None).floor("s")


def fetch(st: State, out: str) -> dict:
    """Read new things. Their text goes to a file on this machine only, never to the branch."""
    from . import reader as RD
    src = st.frame("sources.csv"); items, bad = RD.read_all(st.state["cursor"], set(src.id.astype(str)) if len(src) else set(), WANT)
    Path(out).write_text(json.dumps(items)); st.save(); return dict(found=len(items), problems=bad)


def build(st: State, path: str, ask=None, last=False) -> dict:
    """Free models turn the texts into rules. Texts nobody answered for stay in the file for the model on this machine (last=True)."""
    from . import builder as B
    items = json.loads(Path(path).read_text()); items = [dict(i, text=i["text"][:6000]) for i in items] if last else items; tr = st.frame("trials.csv"); known = {q["key"] for q in st.queue} | (set(tr.key.astype(str)) if len(tr) else set()); rows, left = [], []
    for it, a in zip(items, (ask or B.ask)(items, B.feedback(tr)) if items else []):
        if not a["answered"] and not last:
            left.append(it); continue
        fresh = [(s, w) for s, w in a["rules"] if S.key(s) not in known]
        for s, w in fresh:
            known.add(S.key(s)); st.queue.append(dict(key=S.key(s), spec=s, why=w, source=it["title"], url=it["url"], model=a["model"], added=str(now())))
        if not a["answered"]:                             # not read: it is not marked as read, and a book goes back to this page
            b = st.state["cursor"].get("books", {}); left.append(it)
            if it["kind"] == "book" and b.get("url") == it["url"]:
                b["at"] = min(b["at"], int(it["id"].rsplit("#", 1)[1]))
            continue
        rows.append(dict(at=str(now()), id=it["id"], kind=it["kind"], title=it["title"], url=it["url"], licence=it["licence"], read=it["read"], answered=a["answered"], model=a["model"] or "", rules=len(a["rules"]), new_rules=len(fresh)))
    Path(path).write_text(json.dumps(left)); st.add("sources.csv", rows); st.save()
    return dict(read=len(rows), left=len(left), rules=sum(r["new_rules"] for r in rows))


def judge_one(st: State, m, q: dict, read_from: bool, t=None) -> dict:
    from . import judge as J
    s = q["spec"]; a = J.look1(m, s, read_from, t); st.state["tried"] += 1
    row = dict(at=str(now()), key=q["key"], source=q["source"], url=q.get("url", ""), trigger=s["trigger"]["type"], rule=S.words(s), learn_trades=a["trades"], learn_net_r=a["net_r"], learn_t=a["t"], learn=("passed" if a["passed"] else a["why"]),
               unseen_trades="", unseen_net_r="", unseen_luck="", pass_mark="", look="", verdict="dropped" if not a["passed"] else "waiting", why=a["why"], spec=json.dumps(s, sort_keys=True))
    if a["passed"]:
        st.queue.append(dict(q, passed_learn=dict(net_r=a["net_r"], t=a["t"], beats=a.get("beats"), near=a.get("near"))))
    return row


def second_looks(st: State, m) -> list:
    """The unseen years: the best waiting rules first, at most MAX_LOOKS_DAY a day, one look each, for ever."""
    from . import judge as J
    day = str(now().date()); used = st.state["looks_day"].get(day, 0); tr = st.frame("trials.csv"); done = set(tr[tr["look"].notna()].key.astype(str)) if len(tr) and "look" in tr else set(); out = []
    wait = sorted((q for q in st.queue if "passed_learn" in q and q["key"] not in done), key=lambda q: -q["passed_learn"]["t"])
    for q in wait[: max(0, J.MAX_LOOKS_DAY - used)]:
        st.state["looks"] += 1; v = J.look2(m, q["spec"], st.state["looks"]); used += 1; st.queue = [x for x in st.queue if x["key"] != q["key"]]
        out.append(dict(key=q["key"], unseen_trades=v["trades"], unseen_net_r=v["net_r"], unseen_luck=round(v["luck"], 5), pass_mark=round(v["pass_mark"], 5), look=st.state["looks"], verdict=v["verdict"], why=v["why"]))
        if v["verdict"] in ("pass", "watch"):
            st.ladder[q["key"]] = dict(stage="shadow", since=str(now()), verdict=v["verdict"], spec=q["spec"], rule=S.words(q["spec"]), source=q["source"], idea=q.get("why", ""), url=q.get("url", ""),
                                       learn=q["passed_learn"], unseen={k: v[k] for k in ("trades", "net_r", "mean_r", "pf", "winners", "losers", "good_years", "drop_r", "luck", "pass_mark", "weak")}, shadow_net_r=0.0, why="starts its shadow run")
    st.state["looks_day"] = {day: used}; return out


def test(st: State, m, mixes=MIX_A_RUN, seconds=MIX_SECONDS) -> dict:
    from . import judge as J
    from . import rules as R
    fresh = [q for q in st.queue if "passed_learn" not in q]; st.queue = [q for q in st.queue if "passed_learn" in q]; rows = [judge_one(st, m, q, True) for q in fresh]; tr = st.frame("trials.csv")
    known = set(tr.key.astype(str)) if len(tr) else set(); rng = random.Random(st.state["mix_seed"]); st.state["mix_seed"] += 1; t0 = time.time(); n = 0; learn = J.LEARN
    while n < mixes and time.time() - t0 < seconds:       # the machine's own search: all counted, only the ones that pass the learning years are written down
        s = S.mixed(rng); k = S.key(s); n += 1
        if k in known:
            continue
        known.add(k); t = R.trades(m, s); v = J.numbers(J.part(t, learn), learn)
        if v["trades"] >= J.MARKS["learn"]["trades"] and v["t"] >= J.MARKS["learn"]["t_mixed"]:
            rows.append(judge_one(st, m, dict(key=k, spec=s, source="the machine's own mix", why=""), False, t))
        else:
            st.state["tried"] += 1
    st.add("trials.csv", rows); looks = second_looks(st, m)
    if looks:
        tr = st.frame("trials.csv").astype(object).set_index("key")
        for r in looks:
            for c, x in r.items():
                if c != "key":
                    tr.loc[r["key"], c] = x
        tr.reset_index()[["at", "key"] + [c for c in tr.columns if c != "at"]].to_csv(st.root / "trials.csv", index=False)
    st.save(); return dict(read_rules=len(fresh), mixes=n, passed_learning=sum(r["verdict"] == "waiting" for r in rows), looks=len(looks), verdicts={k: sum(r["verdict"] == k for r in looks) for k in ("pass", "watch", "fail")})


def shadow(st: State, m5, demo: dict | None = None) -> dict:
    """m5: long history plus live 5-minute bars. Counts only trades a rule opened after it entered the shadow run, at normal costs."""
    from . import rules as R
    from .market import to_server
    old = st.frame("shadow-trades.csv"); old = old[~old.key.isin(st.ladder)] if len(old) else old; rows, moves = [], []
    for k, v in st.ladder.items():
        if v["stage"] not in ("shadow", "ready"):
            if v["stage"] == "demo":
                stage, why = L.demo_step((demo or {}).get(k, [])); moves += [(k, stage)] if stage != "demo" else []; v.update(stage=stage, why=why)
            continue
        since = to_server([pd.Timestamp(v["since"])])[0]; t = R.trades(m5, v["spec"], double=False); t = t[t.t_in > since] if len(t) else t; end = len(m5.idx) - 1; closed = t[t.kind != 5] if len(t) else t
        rows += [dict(key=k, t_in=x.t_in, t_out=x.t_out, side="buy" if x.side > 0 else "sell", risk=round(x.risk, 2), net_r=round(x.r, 3), open=bool(x.kind == 5 or x.e >= end)) for x in t.itertuples()]
        stage, why = L.shadow_step(v["verdict"], list(closed.r) if len(closed) else [], (now() - pd.Timestamp(v["since"])).days)
        moves += [(k, stage)] if stage != v["stage"] else []; v.update(stage=stage, why=why, shadow_trades=int(len(closed)), shadow_net_r=round(float(closed.r.sum()), 2) if len(closed) else 0.0)
    pd.concat([old, pd.DataFrame(rows)], ignore_index=True).to_csv(st.root / "shadow-trades.csv", index=False)
    pick = L.pick_for_demo(st.ladder)
    (st.root / "demo-candidates.json").write_text(json.dumps(dict(format=1, made=str(now()), limits=L.LIMITS, rules=[dict(key=k, lot=L.LIMITS["demo_lot"], rule=st.ladder[k]["rule"], spec=st.ladder[k]["spec"], stage=st.ladder[k]["stage"]) for k in pick],
                                                                  dropped=[k for k, v in st.ladder.items() if v["stage"] == "dropped"]), indent=1) + "\n")
    st.save(); return dict(in_shadow=sum(v["stage"] == "shadow" for v in st.ladder.values()), ready=sum(v["stage"] == "ready" for v in st.ladder.values()), moves=moves, offered=len(pick))


def main(argv):
    st = State(argv[1])
    if argv[0] == "fetch":
        res = fetch(st, argv[2])
    elif argv[0] == "build":
        res = build(st, argv[2], last="--last" in argv)
    elif argv[0] in ("test", "shadow"):
        from .market import Market, load_parquet
        m1 = load_parquet(argv[2])
        res = test(st, Market(m1)) if argv[0] == "test" else shadow(st, live(m1, argv[3]), json.loads(Path(argv[4]).read_text()) if len(argv) > 4 and Path(argv[4]).exists() else None)
    else:
        from . import report
        print(report.write(st)); return 0
    (st.root / "last.json").write_text(json.dumps({**st.load("last.json", {}), argv[0]: dict(res, at=str(now()))}, indent=1, default=str) + "\n"); print(argv[0].upper(), json.dumps(res, default=str)); return 0


def live(m1: pd.DataFrame, csv: str):
    """Three years of history as 5-minute bars, then COMEX futures bars moved onto the spot price by the usual gap where both exist."""
    from .market import Market, to_server
    h = m1[m1.index >= m1.index.max() - pd.Timedelta("1100D")].resample("5min").agg(dict(open="first", high="max", low="min", close="last")).dropna()
    f = pd.read_csv(csv, index_col=0, parse_dates=True); f.columns = [c.lower() for c in f.columns]; f.index = to_server(pd.to_datetime(f.index, utc=True)); f = f[["open", "high", "low", "close"]].dropna().sort_index(); f = f[~f.index.duplicated()]
    both = h.close.reindex(f.index).dropna(); gap = float((f.close.reindex(both.index) - both).tail(1500).median()) if len(both) > 200 else 0.0
    return Market(pd.concat([h, (f - gap)[f.index > h.index.max()]]), step=5)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
