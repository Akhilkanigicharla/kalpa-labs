"""A427: the final release holds the EA and only the presets that passed; every preset line is a real EA input; the
README numbers come from the reports; the manifest matches the files."""
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REL = ROOT / "ea" / "release"
sys.path.insert(0, str(REL))
import make_release as R  # noqa: E402


def _inputs():
    src = "".join(p.read_text(errors="ignore") for p in R.EA.rglob("*.mq*"))
    return set(re.findall(r"^\s*(?:input|sinput)\s+[\w<>]+\s+(inp_\w+)", src, re.M))


def _kv(name):
    return dict(l.split("=", 1) for l in (R.PRESETS / name).read_text().splitlines() if "=" in l and not l.startswith(";"))


def test_every_preset_line_is_an_ea_input_and_risk_matches_the_table():
    inp = _inputs(); assert len(inp) > 100
    for name, (_, size, risk, sends) in R.FINAL.items():
        kv = _kv(name); assert set(kv) <= inp, set(kv) - inp
        assert float(kv["inp_AccountSize"]) == size and float(kv["inp_MixRiskPct"]) == risk and float(kv["inp_DailyProfitCapPct"]) == 2.0
        assert kv["inp_DryRun"] == ("false" if sends else "true") and (name.startswith("Demo_") == sends)
        on = sorted(k for k, v in kv.items() if k.startswith("inp_W_") and float(v) > 0)
        assert on == ["inp_W_DonchH4", "inp_W_FreshLongH12", "inp_W_NewsDrift"], (name, on)   # session brain only
        assert kv.get("inp_DonchLastEntryHour") == "15" and kv.get("inp_MixCushionSizing", "false") == "false"


def test_readme_numbers_are_the_report_numbers():
    n = R.numbers(); text = R.readme(n)
    assert (REL / f"README-v{R.VERSION}.md").read_text() == text            # committed README is current
    assert f"{n['backtest']['trades']:,} trades" in text and f"+{n['backtest']['r_a_year']}R a year" in text
    assert f"{n['funded_100k_050']['paid']} withdrew at least once" in text and f"${n['funded_100k_050']['mean_paid']:,.0f}" in text
    assert n["funded_100k_050"]["lost_share"] <= 0.10 and n["challenge_10k_030"]["failed"] == 0 == n["challenge_10k_050"]["failed"]


def test_demo_check_presets_are_the_e8_presets_except_dry_run():
    for size in ("10K", "100K"):
        a, b = _kv(f"E8_Pro_{size}_brain.set"), _kv(f"Demo_E8_{size}_check.set")
        assert set(a) == set(b) and {k for k in a if a[k] != b[k]} == {"inp_DryRun"} and a["inp_DryRun"] == "true"


def test_every_number_in_the_e8_headers_is_in_the_numbers_file():
    import json
    n = json.loads((R.REPORTS / f"release-v{R.VERSION}-numbers.json").read_text()); f100, f10, c3, c5 = n["funded_100k_050"], n["funded_10k_030"], n["challenge_10k_030"], n["challenge_10k_050"]
    h10 = (R.PRESETS / "E8_Pro_10K_brain.set").read_text(); h100 = (R.PRESETS / "E8_Pro_100K_brain.set").read_text()
    for s in (f"{c3['passed']} passed, {c3['failed']} failed, {c3['idle']} idle", f"{c5['passed']} passed, {c5['failed']} failed", f"mean paid ${f10['mean_paid']:,.0f}", f"+{n['backtest']['r_a_year']}R a year"):
        assert s in h10, s
    for s in (f"{f100['paid']} withdrew at least once", f"${f100['mean_paid']:,.0f} per start", f"{f100['lost']} lost with nothing withdrawn"):
        assert s in h100, s
    assert "$1,696" not in h100 and "+13.2R" not in h10                     # the superseded figures are gone


def test_manifest_matches_files_and_zip(tmp_path):
    z = tmp_path / "rel.zip"; subprocess.run([sys.executable, str(REL / "make_release.py"), str(z)], check=True, capture_output=True)
    man = (REL / f"MANIFEST-v{R.VERSION}.txt").read_text().split("\n")[:-1]
    with zipfile.ZipFile(z) as f:
        names = set(f.namelist())
        for line in man:
            h, a = line.split("  ", 1); assert hashlib.sha256(f.read(a)).hexdigest() == h
    assert {a.split("/", 1)[1] for a in names if a.startswith("presets/")} == set(R.FINAL)
    assert "EA_XAUUSD/EA_XAUUSD.mq5" in names and f"MANIFEST-v{R.VERSION}.txt" in names and len(man) == len(names) - 1
    z2 = tmp_path / "again.zip"; subprocess.run([sys.executable, str(REL / "make_release.py"), str(z2)], check=True, capture_output=True)
    assert z.read_bytes() == z2.read_bytes()                                 # same files -> same zip, byte for byte
