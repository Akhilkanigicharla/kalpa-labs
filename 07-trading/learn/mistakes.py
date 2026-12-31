"""A630: every closed demo trade with its result and what was true when it opened, so losses teach something.

Reads the copy of the EA's log that research/advisor.py already reads (read-only). Writes mistakes.csv (R only, no account
number, no dollars), mistakes.md (which kinds of trade lose) and learned.json (R of each learned rule on the demo, by its
key: the EA names those setups "learn <key>"). A group is only named once it has 5 trades, and a small group proves nothing."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
LEARNED = re.compile(r"^learn ([0-9a-f]{12})\b")


def reasons(t, adv: dict) -> list:
    """Plain facts at entry, from the advisory desk's own reading of closed bars."""
    out = ["buy" if t.side > 0 else "sell", {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri"}.get(t.t_in.weekday(), "Sun")]
    h = t.t_in.hour; out.append("Asia hours" if h < 7 else "London hours" if h < 12 else "New York hours" if h < 21 else "after New York")
    if "top-down" in adv: out.append("with the 4-hour trend" if adv["top-down"][2].startswith("4H EMA50 with") else "against the 4-hour trend")
    if "forecast" in adv: out.append("forecast agreed" if adv["forecast"][0] == "take" else "forecast disagreed")
    if "regime" in adv: out.append("calm market" if adv["regime"][0] == "take" else "wild market")
    return out


def groups(d: pd.DataFrame) -> pd.DataFrame:
    e = d.assign(why=d.why.str.split("; ")).explode("why"); e = pd.concat([e, d.assign(why="setup " + d.setup)]); g = e.groupby("why").r.agg(["count", "sum", lambda x: int((x < 0).sum())]); g.columns = ["trades", "net_r", "losers"]
    return g[g.trades >= 5].sort_values("net_r")


def page(d: pd.DataFrame) -> str:
    if not len(d):
        return "## Demo trades (real demo record)\n\nNo closed trades in the log yet.\n"
    g = groups(d); out = ["## Demo trades (real demo record)", "", f"{len(d)} closed trades since {d.t_in.min()[:10]}: {int((d.r > 0).sum())} winners, {int((d.r < 0).sum())} losers, net {d.r.sum():+.2f}R. Few trades: a hint, not a proof.", ""]
    for k, r in g.head(4).iterrows():
        if r.net_r < 0: out.append(f"- Lost most: {k}, {r.net_r:+.2f}R in {int(r.trades)} trades, {int(r.losers)} losers")
    return "\n".join(out) + "\n"


def main(argv):
    import advisor as A
    log, hours, out = argv[:3]; tr, _ = A.trades_from_log(Path(log).read_text(errors="ignore")); h = A.read_bars(hours); out = Path(out); rows, learned = [], {}
    models = A.p_up_by_day(h, tr.t_in.dt.normalize()) if len(tr) else {}
    for t in tr.itertuples():
        rows.append(dict(t_in=str(t.t_in), t_out=str(t.t_out), setup=t.setup, side="buy" if t.side > 0 else "sell", r=round(float(t.r), 3), result="won" if t.r > 0 else "lost" if t.r < 0 else "even", why="; ".join(reasons(t, A.advise(pd.Series(t._asdict()), h, models)))))
        m = LEARNED.match(str(t.setup))
        if m: learned.setdefault(m.group(1), []).append(round(float(t.r), 3))
    d = pd.DataFrame(rows, columns=["t_in", "t_out", "setup", "side", "r", "result", "why"]); old = pd.read_csv(out / "mistakes.csv") if (out / "mistakes.csv").exists() else d.iloc[:0]
    d = pd.concat([old, d], ignore_index=True).drop_duplicates(["t_in", "setup", "side"], keep="last").sort_values("t_in"); d.to_csv(out / "mistakes.csv", index=False)
    (out / "mistakes.md").write_text(page(d)); (out / "learned.json").write_text(json.dumps(learned) + "\n"); print("MISTAKES", len(d), "trades,", len(learned), "learned rules"); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
