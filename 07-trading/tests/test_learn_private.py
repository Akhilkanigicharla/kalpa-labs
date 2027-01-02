"""The learning notebook is public: the job's own steps are run here with a made-up book, and no trade may reach the notebook, the log or a kept file."""
import os
import re
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")
T = Path(__file__).resolve().parents[1]
JOBS = yaml.safe_load((T.parent / ".github/workflows/gold-learn.yml").read_text())["jobs"]
STEPS = {s.get("name", ""): s for j in JOBS.values() for s in j["steps"]}
FAKE = 'import sys,pathlib\no=pathlib.Path(sys.argv[3])\n(o/"mistakes.csv").write_text("TRADE");(o/"mistakes.md").write_text("TOTAL\\n");(o/"learned.json").write_text("{}");print("TOTAL TRADE")\n'


@pytest.mark.parametrize("totals", ["", "demo", "real"])
def test_book_is_locked_on_its_way_to_the_notebook(tmp_path, totals):
    (tmp_path / "fake.py").write_text(FAKE); learn = tmp_path / "learn"; learn.mkdir(); (learn / "mistakes.csv").write_text("TRADE of last time")
    book = STEPS["Mistakes book (every closed demo trade and why)"]["run"]; book = book[book.index("mkdir -p /tmp/gold/book"):]
    judge = next(x for x in STEPS["Judge, shadow run, page"]["run"].splitlines() if "/tmp/gold/shown" in x)
    run = (book + "\n" + judge).replace("/tmp/", f"{tmp_path}/").replace("python3 -m learn.mistakes", f"python3 {tmp_path}/fake.py")
    r = subprocess.run(["bash", "-e", "-c", run], cwd=T, env={**os.environ, "KEY": "made up", "TOTALS": totals}, capture_output=True, text=True); assert r.returncode == 0, r.stderr
    seen = r.stdout + r.stderr + "".join(f.read_bytes().decode("latin1") for d in (learn, tmp_path / "gold/shown") for f in d.iterdir())
    assert "TRADE" not in seen and ("TOTAL" in seen) == (totals == "demo") and not (learn / "mistakes.csv").exists() and (learn / "learned.json").exists() and (learn / "mistakes.md").exists()
    o = subprocess.run(["bash", str(T / "ops/private_file.sh"), "open", str(learn / "mistakes.csv.enc"), str(tmp_path / "back")], env={**os.environ, "KEY": "made up"}); assert o.returncode == 0 and (tmp_path / "back").read_text() == "TRADE"


def test_the_open_copy_leaves_the_branch_and_no_open_book_is_kept():
    assert "git rm -q --ignore-unmatch mistakes.csv" in STEPS["Write the notebook to the branch gold-learn"]["run"]
    paths = [s["with"]["path"] for j in JOBS.values() for s in j["steps"] if "upload-artifact" in s.get("uses", "")]; assert not any(re.search(r"gold/book|demo\.log", p) for p in paths), paths
