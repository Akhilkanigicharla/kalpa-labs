"""A385: more-trades variants use only inputs the live EA has, and more trades alone never passes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "validation"))
import more_trades as M  # noqa: E402

B = dict(trades=17791, r_h1=-0.029, r_h2=-0.009)


def test_variants_are_the_five_registered_ones():
    assert list(M.VARIANTS) == ["B now", "M1 more strategies", "M2 news block 30 min", "M3 no spike filter", "M4 all three"]
    assert M.VARIANTS["B now"]["streams"] == list(M.L.WEIGHTS) and len(M.VARIANTS["M4 all three"]["streams"]) == 10
    assert M.VARIANTS["M4 all three"]["news_min"] == 30 and M.VARIANTS["M4 all three"]["spike"] is False


def test_more_trades_with_a_negative_result_does_not_pass():
    assert not M.passes(dict(trades=20865, r_h1=-0.017, r_h2=-0.025), B)          # M4 as measured
    assert not M.passes(dict(trades=20000, r_h1=0.01, r_h2=-0.001), B)
    assert not M.passes(dict(trades=17000, r_h1=0.02, r_h2=0.02), B)              # better but fewer trades
    assert M.passes(dict(trades=20000, r_h1=0.01, r_h2=0.02), B)
