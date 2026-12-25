"""A585: the result table of the quant-grade gold brain, in plain words."""
from __future__ import annotations

HEAD = "| Version | Profit | Worst drop | Losing years | Trades | Winners / losers | Avg win / loss | Reached +0.5R, then lost |\n|---|---|---|---|---|---|---|---|\n"


def usd(x):
    return "none" if x is None else f"-${-x:,}" if x < 0 else f"${x:,}"


def line(nm, r):
    return (f"| {nm} | {usd(r['profit'])} | {usd(r['worst_drop'])} | {r['losing_years']} | {r['trades']:,} | {r['winners']:,} / {r['losers']:,} | "
            f"{usd(r['avg_win'])} / {usd(r['avg_loss'])} | {r['reached_half_r_then_lost']} |\n")


def markdown(info: dict) -> str:
    R = info["results"]; ref = [k for k in R if "rules" not in R[k]]; ver = [k for k in R if "rules" in R[k]]
    rank = lambda k: (k != info["shown"].get(k.split()[1]), -R[k]["sel"]["profit"] / max(1, R[k]["sel"]["worst_drop"]))  # noqa: E731
    keeps = sorted([k for k in ver if k.split()[1] == "R"], key=rank); mixed = sorted([k for k in ver if k.split()[1] == "F"], key=rank)
    ver = [keeps[0], mixed[0]] + keeps[1:] + mixed[1:]; order = [keeps[0], mixed[0]] + ref + ver[2:]; tag = {k: k + (" (his rule on every trade)" if k in keeps else " (BREAKS his rule on some trades)") for k in ver}; tag.update({k: k for k in ref})
    o = ["# A585 results (simulated, fixed $10K, the bot's own lot and daily rules)\n\n"]
    o.append(f"Prices {info['prices'][0]} to {info['prices'][1]}; {info['trades']:,} entries; {len(info['inputs'])} inputs.\n\nLook-ahead test: {info['leak']['trades_compared']} trades compared, inputs that changed and were dropped: {info['leak']['changed'] or 'none'}.\n\n")
    o.append(f"Choice: {info['choice']}\n\n")
    for lab, key in (("2017-2024, double costs (used to choose)", "sel"), ("2025 to Dec 2026, double costs (weak check, seen before)", "weak"), ("2017-2024, normal costs", "sel_normal_cost"), ("2025 to Dec 2026, normal costs", "weak_normal_cost")):
        o.append(f"## {lab}\n" + HEAD + "".join(line(tag[k], R[k][key]) for k in order) + "\n")
    ys = list(range(2017, 2025)); o.append("## By year, double costs\n| Version | " + " | ".join(map(str, ys + [2025, 2026])) + " |\n|" + "---|" * 11 + "\n")
    g = lambda r, y: r["by_year"].get(y, r["by_year"].get(str(y), 0))  # noqa: E731
    for k in order:
        o.append(f"| {tag[k]} | " + " | ".join(f"{g(R[k]['sel'], y):,}" for y in ys) + f" | {g(R[k]['weak'], 2025):,} | {g(R[k]['weak'], 2026):,} |\n")
    o.append("\n## Choice rule\n| Version | Years better | Bootstrap | Beats shuffles | Deflated Sharpe | Failed checks |\n|---|---|---|---|---|---|\n")
    for k in ver:
        q = R[k]["rules"]; o.append(f"| {k} | {q['years_better']} of 8 | {q['boot']} | {q['beats_shuffles'] if q['beats_shuffles'] >= 0 else 'not run'} | {q['dsr']} | {', '.join(c[0] for c, v in q['checks'].items() if not v) or 'none'} |\n")
    o.append(f"\n## Random entries\n{info['random']}\n\n## Ideas tested on their own\n")
    o += [f"- {k}: {v}\n" for k, v in info["ideas"].items()]; o.append("\n## If trades in profit were closed on Fridays at 22:00 server\n"); o += [f"- {k}: 2017-2024 {usd(v['sel']['profit'])}, 2025-2026 {usd(v['weak']['profit'])}\n" for k, v in info["friday"].items()]
    return "".join(o)
