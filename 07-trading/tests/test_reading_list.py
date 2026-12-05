"""A119: the reading list has 8 libraries + 5 strategies, each with a licence and a link, and no tips."""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "research" / "reading-list.md"
LICENCES = re.compile(r"\b(MIT|Apache-2\.0|BSD|GPL-3\.0|AGPL-3\.0|LGPL-3\.0)\b")


def _rows(section):
    text = DOC.read_text(encoding="utf-8")
    part = text.split(f"## {section}", 1)[1].split("\n## ", 1)[0]
    return [l for l in part.splitlines() if re.match(r"^\| \d+ \|", l)]


def test_eight_libraries_each_with_licence_and_link():
    rows = _rows("8 backtesting libraries")
    assert len(rows) == 8
    for r in rows:
        assert "https://github.com/" in r, r
        assert LICENCES.search(r), r


def test_five_strategies_each_with_licence_and_link():
    rows = _rows("5 simple strategies")
    assert len(rows) == 5
    for r in rows:
        assert "https://" in r, r
        assert LICENCES.search(r), r


def test_copyleft_never_marked_use():
    for r in _rows("8 backtesting libraries"):
        if re.search(r"AGPL|\bGPL-3|Commons Clause", r):
            assert "**Use.**" not in r, r


def test_no_tips_or_live_trade_advice():
    text = DOC.read_text(encoding="utf-8").lower()
    assert "no tips" in text and "sebi" in text
    for bad in ("buy now", "target price", "sure profit", "guaranteed", "live account"):
        assert bad not in text, bad
