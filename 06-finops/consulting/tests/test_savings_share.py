"""Savings-share statement (p1_cost_audit/savings_share.py). Synthetic data only. No network."""
import os
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

os.environ.setdefault("LP_ALLOW_DEV_SALT", "1")
KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "p1_cost_audit"))
import savings_share as ss  # noqa: E402

HEAD = "date,feature,model,requests,input_tokens,output_tokens,cost,status,units"
GO = date(2027, 1, 1)


def _write(tmp_path, name, rows, synthetic=True):
    lines = (["# SYNTHETIC test data"] if synthetic else []) + [HEAD] + rows
    p = tmp_path / name
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def _days(start, n, feature, model, req, cost, status="ok", units=""):
    return [f"{start + timedelta(days=i)},{feature},{model},{req},1000,200,{cost},{status},{units}" for i in range(n)]


@pytest.fixture
def files(tmp_path):
    # baseline: 30 days, "chat" 100 calls/day costing 10/day (0.10 per call)
    base = _write(tmp_path, "b.csv", _days(GO - timedelta(days=30), 30, "chat", "gpt-4o", 100, "10"))
    # after go-live: traffic doubles (200 calls/day) but cost only rises to 12/day (0.06 per call)
    rep = _write(tmp_path, "r.csv", _days(GO, 90, "chat", "gpt-4o-mini", 200, "12"))
    return base, rep


def _run(base, rep, **kw):
    b_rows, _, _ = ss.load(base)
    r_rows, _, _ = ss.load(rep)
    mode = ss.volume_mode(b_rows, r_rows)
    baseline, warnings = ss.build_baseline(b_rows, GO, mode)
    return baseline, warnings, ss.measure(baseline, r_rows, GO, mode=mode, **kw)


def test_traffic_growth_is_not_counted_and_saving_is_per_unit(files):
    baseline, warnings, res = _run(*files)
    assert not warnings and res.blocks_seen == 3 and not res.excluded
    # each block: 30 days x 200 calls x 0.10 = 600 without fixes; billed 30 x 12 = 360; saving 240
    assert [ln.saving for ln in res.lines] == [Decimal("240.00")] * 3
    assert res.net == Decimal("720.00") and ss.is_final(res, GO, 3)
    assert ss.fee(res.net) == Decimal("144.0000")          # 20% approved share
    assert ss.fee(res.net, cap=Decimal(100)) == Decimal(100)
    with pytest.raises(ValueError):
        ss.fee(res.net, cap=Decimal(-5))


def test_agreed_units_beat_calls_when_fixes_change_call_counts(tmp_path):
    # 100 conversations/day. Baseline: 150 calls (50 retries) cost 15/day.
    base = _write(tmp_path, "b.csv", _days(GO - timedelta(days=30), 30, "chat", "m", 150, "15", units=100))
    # Retries removed: 100 calls cost 10/day for the same 100 conversations.
    rep = _write(tmp_path, "r.csv", _days(GO, 30, "chat", "m", 100, "10", units=100))
    _, _, res = _run(base, rep, months=1)
    assert res.net == Decimal("150")                       # 30 x (15 - 10), seen with units
    # Without units, per-call cost is flat (0.10) and the real saving disappears: the statement warns.
    base2 = _write(tmp_path, "b2.csv", _days(GO - timedelta(days=30), 30, "chat", "m", 150, "15"))
    rep2 = _write(tmp_path, "r2.csv", _days(GO, 30, "chat", "m", 100, "10"))
    _, _, res2 = _run(base2, rep2, months=1)
    assert res2.net == 0
    out = tmp_path / "s.md"
    ss.main([str(base2), str(rep2), "--go-live", str(GO), "--months", "1", "--out", str(out)])
    assert "Volume is API calls" in out.read_text()
    ss.main([str(base), str(rep), "--go-live", str(GO), "--months", "1", "--out", str(out)])
    assert "Volume is API calls" not in out.read_text() and "Volume (units)" in out.read_text()


def test_provider_price_cut_on_baseline_model_is_not_our_saving(files):
    _, _, res = _run(*files, price_changes=[ss.PriceChange("gpt-4o", Decimal("0.5"))])
    # provider halved its own price: baseline 0.05 per call -> 300 per block, billed 360: we saved nothing
    assert res.net == Decimal("-180.00") and ss.fee(res.net) == 0


def test_dated_price_change_applies_from_its_block_and_typos_are_flagged(files):
    _, _, res = _run(*files, price_changes=[ss.PriceChange("gpt-4o", Decimal("0.5"), GO + timedelta(days=45)),
                                            ss.PriceChange("gpt4o-typo", Decimal("0.5"))])
    assert [ln.saving for ln in res.lines] == [Decimal("240.00"), Decimal("-60.00"), Decimal("-60.00")]
    assert any("gpt4o-typo" in x for x in res.excluded)
    assert ss.parse_price_change("m=0.8@2027-02-01").since == date(2027, 2, 1)
    for bad in ("m=0", "=0.5", "m=abc", "m=0.5@notadate"):
        with pytest.raises(ValueError):
            ss.parse_price_change(bad)


def test_quality_guard_drops_savings_when_failures_rise(tmp_path):
    base = _write(tmp_path, "b.csv", _days(GO - timedelta(days=30), 30, "chat", "m", 100, "10"))
    rows = _days(GO, 30, "chat", "m", 100, "5") + _days(GO, 30, "chat", "m", 10, "0", status="error")
    _, _, res = _run(base, _write(tmp_path, "r.csv", rows), months=1)
    (ln,) = res.lines
    assert ln.saving > 0 and ln.counted == 0 and "failure rate" in ln.note
    assert res.net == 0


def test_cost_increase_still_counts_against_the_fee_and_nets(tmp_path):
    base = _write(tmp_path, "b.csv", _days(GO - timedelta(days=30), 30, "chat", "m", 100, "10"))
    rows = _days(GO, 30, "chat", "m", 100, "8") + _days(GO + timedelta(days=30), 30, "chat", "m", 100, "13")
    _, _, res = _run(base, _write(tmp_path, "r.csv", rows), months=2)
    assert [ln.counted for ln in res.lines] == [Decimal("60"), Decimal("-90")]
    assert res.net == Decimal("-30") and ss.fee(res.net) == 0


def test_new_thin_and_out_of_window_rows_are_left_out_with_reasons(tmp_path):
    base_rows = (_days(GO - timedelta(days=30), 30, "chat", "m", 100, "10")
                 + [f"{GO - timedelta(days=3)},rare,m,5,1,1,1,ok,"])
    base = _write(tmp_path, "b.csv", base_rows)
    rep_rows = (_days(GO, 30, "chat", "m", 100, "8") + [f"{GO},rare,m,5,1,1,0,ok,", f"{GO},newbot,m,50,1,1,7,ok,",
                f"{GO + timedelta(days=200)},chat,m,100,1,1,1,ok,", f"{GO - timedelta(days=1)},chat,m,1,1,1,1,ok,"])
    _, _, res = _run(base, _write(tmp_path, "r.csv", rep_rows), months=1)
    text = " | ".join(res.excluded)
    assert "'rare'" in text and "too few" in text
    assert "'newbot'" in text and "7" in text
    assert "2 row(s) outside" in text
    assert {ln.feature for ln in res.lines} == {"chat"}


def test_baseline_checks(tmp_path):
    late = _write(tmp_path, "b.csv", _days(GO - timedelta(days=5), 10, "chat", "m", 100, "10"))
    with pytest.raises(ValueError, match="before the fixes"):
        ss.build_baseline(ss.load(late)[0], GO)
    # two rows 29 days apart span 29 days but only 2 days of data
    sparse = _write(tmp_path, "s.csv", [f"{GO - timedelta(days=30)},chat,m,500,1,1,5,ok,",
                                        f"{GO - timedelta(days=2)},chat,m,500,1,1,5,ok,"])
    _, w = ss.build_baseline(ss.load(sparse)[0], GO)
    assert w and "only 2 days" in w[0]
    early = _write(tmp_path, "e.csv", _days(GO - timedelta(days=60), 30, "chat", "m", 100, "10"))
    _, w = ss.build_baseline(ss.load(early)[0], GO)
    assert any("days before go-live" in x for x in w)


def test_final_only_when_last_block_is_covered_and_warnings_block_final(files, tmp_path):
    base, rep = files
    out = tmp_path / "s.md"
    assert ss.main([str(base), str(rep), "--go-live", str(GO), "--client", "Demo", "--currency", "USD",
                    "--fx", "95", "--out", str(out)]) == 0
    md = out.read_text()
    for s in ("Final statement", "SYNTHETIC DATA", "720.00 USD", "144.00 USD", "₹13,680.00",
              "## 2. How it was measured", "Provider list-price changes: none entered", "not a promise"):
        assert s in md, s
    short = tmp_path / "short.csv"                       # data only to day 61: block 3 has begun, not ended
    short.write_text("\n".join(rep.read_text().splitlines()[:64]) + "\n")
    assert ss.main([str(base), str(short), "--go-live", str(GO), "--out", str(out)]) == 0
    assert "Interim statement" in out.read_text() and "not invoiced" in out.read_text()
    dup = tmp_path / "dup.csv"                           # an exact duplicate row is a warning, so no "Final"
    lines = rep.read_text().splitlines()
    dup.write_text("\n".join(lines + [lines[-1]]) + "\n")
    assert ss.main([str(base), str(dup), "--go-live", str(GO), "--out", str(out)]) == 0
    assert "Interim statement" in out.read_text() and "1 exact duplicate" in out.read_text()


def test_cli_rejects_bad_inputs(files):
    base, rep = files
    assert ss.main([str(base), str(rep), "--go-live", str(GO), "--price-change", "gpt-4o=-1"]) == 1
    assert ss.main([str(base), str(rep), "--go-live", str(GO - timedelta(days=10))]) == 1
    for bad in (["--share", "1.5"], ["--cap", "-1"], ["--fx", "0"]):
        with pytest.raises(SystemExit):
            ss.main([str(base), str(rep), "--go-live", str(GO), *bad])
