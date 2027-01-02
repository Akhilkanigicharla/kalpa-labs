"""The adviser's public page and its kept files hold no trade: the job's own step is run here with made-up files."""
import os
import subprocess
from pathlib import Path

import pytest
yaml = pytest.importorskip("yaml")

T = Path(__file__).resolve().parents[1]
STEPS = {s.get("name", ""): s for s in yaml.safe_load((T.parent / ".github/workflows/gold-advisor-shadow.yml").read_text())["jobs"]["desk"]["steps"]}
FAKE = 'import sys,pathlib\no=pathlib.Path(sys.argv[4]);o.mkdir(exist_ok=True)\n(o/"advisor.json").write_text("TRADE");(o/"advisor.md").write_text("TOTAL +1 R\\n\\nLast trades:\\n- TRADE\\n");print("TOTAL TRADE")\n'


@pytest.mark.parametrize("totals", ["", "demo", "real", "DEMO"])
def test_page_log_and_files(tmp_path, totals):
    (tmp_path / "fake.py").write_text(FAKE); page = tmp_path / "page.md"
    run = STEPS["Advisory desk (shadow)"]["run"].replace("/tmp/", f"{tmp_path}/").replace("python3 research/advisor.py", f"python3 {tmp_path}/fake.py")
    r = subprocess.run(["bash", "-e", "-c", run], cwd=T, env={**os.environ, "KEY": "made up", "TOTALS": totals, "GITHUB_STEP_SUMMARY": str(page)}, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "TRADE" not in r.stdout + r.stderr + page.read_text() and ("TOTAL" in page.read_text()) == (totals == "demo") and "TOTAL" not in r.stdout
    locked = list((tmp_path / "locked").iterdir()); assert sorted(x.name for x in locked) == ["advisor.json.enc", "advisor.md.enc"] and all(b"TRADE" not in x.read_bytes() for x in locked)
    o = subprocess.run(["bash", str(T / "ops/private_file.sh"), "open", str(tmp_path / "locked/advisor.json.enc"), str(tmp_path / "back")], env={**os.environ, "KEY": "made up"}); assert o.returncode == 0 and (tmp_path / "back").read_text() == "TRADE"


def test_only_locked_files_are_kept():
    up = [s for s in STEPS.values() if "upload-artifact" in s.get("uses", "")]; assert [s["with"]["path"] for s in up] == ["/tmp/locked/*.enc"]
