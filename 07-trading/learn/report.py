"""A630: one plain page a day about what the gold brain read, built, tested, kept and dropped. Simulated and real never mix."""
from __future__ import annotations

import pandas as pd

from .luckbar import luck_bar


def day_rows(d: pd.DataFrame, day: str) -> pd.DataFrame:
    return d[d["at"].astype(str).str[:10] == day] if len(d) else d


def write(st, day: str | None = None) -> str:
    from .loop import now
    day = day or str(now().date()); src, tr = day_rows(st.frame("sources.csv"), day), day_rows(st.frame("trials.csv"), day); allt = st.frame("trials.csv"); tried = st.state["tried"]
    before = st.state.setdefault("day_start", {}); start = before.get(day, st.state.get("tried_seen", 0)); st.state["day_start"] = {day: start}; st.state["tried_seen"] = tried
    lad = st.ladder; n = {k: sum(v["stage"] == k for v in lad.values()) for k in ("shadow", "ready", "demo", "dropped")}; looks = tr[tr["look"].notna()] if len(tr) else tr
    kinds = ", ".join(f"{c} {k}{'s' if c > 1 else ''}" for k, c in src.kind.value_counts().items()) if len(src) else "nothing new"
    head = f"Read {kinds}; {int(src.new_rules.sum()) if len(src) else 0} new rules from them, {tried - start} rules tested in all, {len(looks)} reached the unseen years, {int((looks.verdict == 'pass').sum()) if len(looks) else 0} passed."
    bar = luck_bar(tried, 8)
    out = [f"# Gold brain, what it learned on {day}", "", head, "", f"In the shadow run {n['shadow']}, ready for the demo {n['ready']}, on the demo {n['demo']}, dropped {n['dropped']}. Tested since the start: {tried} rules, {st.state['looks']} looks at the unseen years.",
           "", f"If all {tried} rules were worthless and unrelated, the best of them would still show a t-value near {bar['best_t_by_luck']} in the 8 learning years by luck alone (yearly Sharpe {bar['best_sharpe_by_luck']}). Many rules are close relatives, so the true figure is a little lower.",
           "", "Test and shadow results are simulated. Only the demo line is a real demo record. No result promises a profit.", "", "## Read", ""]
    out += [f"- [{r.title}]({r.url}) ({r.kind}, {r.licence}, {r.read}): " + ("no free model answered" if not r.answered else f"{r.rules} rules, {r.new_rules} new") for r in src.itertuples()] or ["- nothing new"]
    out += ["", "## Tested from what was read", "", "| Rule | From | 2010-2017, after double costs | Result |", "|---|---|---|---|"]
    rd = tr[tr.source != "the machine's own mix"] if len(tr) else tr
    out += [f"| {r.rule} | {str(r.source)[:60]} | {r.learn_net_r:+.1f}R in {r.learn_trades} trades | {r.verdict}: {r.why if isinstance(r.why, str) else ''} |" for r in rd.itertuples()] or ["| none | | | |"]
    if len(looks):
        out += ["", "## Looks at the unseen years 2018-2024 (one each)", "", "| Rule | Trades | Net | Chance it is luck | Mark to beat | Result |", "|---|---|---|---|---|---|"]
        out += [f"| {r.rule} | {int(float(r.unseen_trades))} | {float(r.unseen_net_r):+.1f}R | {float(r.unseen_luck):.2%} | {float(r.pass_mark):.2%} | {r.verdict}: {r.why if isinstance(r.why, str) else ''} |" for r in looks.itertuples()]
    out += ["", "## Rules being followed", ""] + ([f"- **{v['stage']}** {v['rule']} (from {v['source'][:60]}): {v['why']}" for v in lad.values() if v["stage"] != "dropped"] or ["- none yet"])
    drop = [v for v in lad.values() if v["stage"] == "dropped"]; out += ["", "## Dropped after the shadow run or the demo", ""] + ([f"- {v['rule']}: {v['why']}" for v in drop[-10:]] or ["- none"])
    why = allt[allt.verdict != "pass"].why.dropna().astype(str) if len(allt) else allt
    if len(why):
        out += ["", "## Why rules fail most", ""] + [f"- {k}: {c}" for k, c in why.str.split("; ").explode().value_counts().head(6).items()]
    mis = st.root / "mistakes.md"; out += ["", mis.read_text().strip()] if mis.exists() else []
    (st.root / "days").mkdir(exist_ok=True); text = "\n".join(out) + "\n"; (st.root / "days" / f"{day}.md").write_text(text); (st.root / "latest.md").write_text(text); (st.root / "headline.txt").write_text(head + "\n"); st.save(); return head
