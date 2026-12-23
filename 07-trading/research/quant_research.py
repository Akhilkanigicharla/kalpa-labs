"""A559b research agent for the daily quant loop: what the big players hold and what new research says (23 Dec 2026).

Akhil: "use one agent to check the copy trading setup ... read white papers and competition ... big whales institution
everything". Free, public sources only, read on a GitHub runner:
  big players  CFTC Commitments of Traders (disaggregated, COMEX gold 088691): hedge funds' (managed money) net long as a
               share of open interest, its rank in the last 3 years and its 13-week change. Published each Friday for the
               Tuesday before; read from the Saturday after.
  papers       the newest arXiv papers on gold price forecasting and trading (export.arxiv.org API).
Every finding is turned into a rule that can be tested: the COT rules are trials T0097-T0098 (research/whale_positioning.py)
and each new paper is added to reports/quant-daily/research-queue.csv as "to read" with the rule it suggests, if any,
so the next walk-forward run can pick it up. Copy-trading leaderboards (MQL5 Signals, Myfxbook) are not read by the
robot: their terms limit automated collection, and a leaderboard shows past profit, not a rule; they stay a manual check.
Research only, not investment advice."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ATOM = "{http://www.w3.org/2005/Atom}"
RULE_WORDS = {"sentiment": "news sentiment as a trade filter", "volatility": "volatility regime as a size or skip rule",
              "lstm": "deep sequence model in the forecast benchmark", "transformer": "transformer model in the forecast benchmark",
              "reinforcement": "reinforcement-learning exit rule", "macro": "macro driver as an input", "dollar": "dollar index as an input",
              "yield": "real yield as an input", "etf": "ETF flows as a filter", "central bank": "central-bank buying as a slow regime input"}


def cot_now(csv: str | None) -> dict:
    if not csv or not Path(csv).exists():
        return dict(available=False)
    import whale_positioning as W
    c = W.cot_frame(csv).dropna(subset=["mm_net_share"])
    if not len(c):
        return dict(available=False)
    last = c.iloc[-1]; pct = last.pct3y
    reading = ("crowded long: hedge funds hold near their most in 3 years" if pct >= 0.9 else
               "crowded short: hedge funds hold near their least in 3 years" if pct <= 0.1 else "not crowded")
    return dict(available=True, usable_from_utc=str(c.index[-1]), funds_net_long_share=round(float(last.mm_net_share), 3),
                rank_3y=round(float(pct), 2) if pd.notna(pct) else None,
                change_13w=round(float(last.chg13), 3) if pd.notna(last.chg13) else None, reading=reading,
                rules=["T0097 skip buys when crowded long, sells when crowded short", "T0098 skip trades against a strong 13-week change"])


def papers(xml: str | None, n: int = 5) -> list:
    if not xml or not Path(xml).exists():
        return []
    try:
        root = ET.parse(xml).getroot()
    except ET.ParseError:
        return []
    out = []
    for e in root.findall(ATOM + "entry")[:n]:
        title = re.sub(r"\s+", " ", (e.findtext(ATOM + "title") or "").strip())
        summ = (e.findtext(ATOM + "summary") or "").lower()
        link = (e.findtext(ATOM + "id") or "").strip()
        rule = next((v for k, v in RULE_WORDS.items() if k in (title.lower() + " " + summ)), "")
        out.append(dict(title=title, published=(e.findtext(ATOM + "published") or "")[:10], link=link, rule_to_test=rule))
    return out


def queue(items: list, path: Path) -> int:
    """Append new papers to the research queue (status 'to read'); returns how many were new."""
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["added", "title", "link", "rule_to_test", "status"])
    new = [dict(added=str(pd.Timestamp.now("UTC").date()), title=p["title"], link=p["link"], rule_to_test=p["rule_to_test"], status="to read")
           for p in items if p["link"] and p["link"] not in set(old.link.astype(str))]
    if new:
        pd.concat([old, pd.DataFrame(new)], ignore_index=True).to_csv(path, index=False)
    return len(new)


def lines(cot: dict, pp: list) -> list:
    out = []
    if cot.get("available"):
        out.append(f"Big players (CFTC, from {cot['usable_from_utc'][:10]}): hedge funds net long {cot['funds_net_long_share']:.0%} of open interest, "
                   f"rank {cot['rank_3y']} in 3 years, 13-week change {cot['change_13w']:+.1%}: {cot['reading']}.")
    if pp:
        out.append("New research to read: " + "; ".join(f"{p['title']} ({p['published']})" for p in pp[:3]) + ".")
    return out
