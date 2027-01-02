"""A real account's number and trades must never reach a public log: the filter itself, the locked files, and every gold job that holds the server's key."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

T = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(T / "ops"))
import public_log as P

JOBS = T.parent / ".github" / "workflows"
GOLD = sorted(f for f in JOBS.glob("*.yml") if re.match(r"(gold-|mt5-|oracle-inspect)", f.name) and "ORACLE_SSH_KEY" in f.read_text())


def test_only_public_lines_are_shown():
    s, hidden, held = P.public("'123456789': order #987654321 buy 0.01 XAUUSD\nPUBLIC service active\nbalance 10000\n\n public lower\n")
    assert s == ["service active"] and hidden == 3 and held == 0


@pytest.mark.parametrize("x", ["account=123456789", "deal #1 done", "balance fine", "made $5", "BUY now", "login ok", "order sent", "2 lots"])
def test_a_public_line_about_money_or_trades_is_held_back(x):
    assert P.public("PUBLIC " + x) == ([], 0, 1)


@pytest.mark.parametrize("x", ["id 123456789", "id 123 456 789", "id 12-34-56-78", "at 203.0.113.7", "x123456789y", "me@example.com", "2001:db8:0:1:2:3:4:5", "fe80::1", "A" * 40])
def test_numbers_and_addresses_are_cut(x):
    y = P.clean(x); assert not re.search(r"\d{6,}|203\.0|example|db8|fe80|A{20}|123 456|12-34", y), y


def test_what_an_install_needs_stays_readable():
    assert P.clean("sha256=" + "a1" * 32) == "sha256=" + "a1" * 6
    assert P.clean("2027.01.04 04:30 both brains loaded, 2 charts") == "2027.01.04 04:30 both brains loaded, 2 charts"


def test_a_line_cannot_give_the_runner_a_command():
    assert "::" not in P.clean("::set-output name=a::b")


def test_locked_files_open_only_with_the_key(tmp_path):
    a, b, c = tmp_path / "a.csv", tmp_path / "a.enc", tmp_path / "c.csv"; a.write_text("t,side\n1,buy\n"); sh = ["bash", str(T / "ops" / "private_file.sh")]
    run = lambda k, *z: subprocess.run([*sh, *map(str, z)], env={**os.environ, "KEY": k}, capture_output=True)
    assert run("one\ntwo", "lock", a, b).returncode == 0 and b"buy" not in b.read_bytes()
    assert run("one\ntwo", "open", b, c).returncode == 0 and c.read_text() == a.read_text()
    r = run("one\nthree", "open", b, c); assert r.returncode != 0 or c.read_bytes() != a.read_bytes()
    assert run("", "lock", a, b).returncode != 0


def steps(text):
    """The job's commands with continued lines joined, without comments and without what stands in a here-document (that runs on the server)."""
    out, end = [], None
    for x in text.replace("\\\n", " ").splitlines():
        if end: end = None if x.strip() == end else end; continue
        if x.strip().startswith("#"): continue
        out.append(x); m = re.search(r"<<-?\s*['\"]?(\w+)", x); end = m and m[1]
    return out


@pytest.mark.parametrize("f", GOLD, ids=lambda f: f.name)
def test_no_gold_job_prints_or_keeps_the_servers_answer(f):
    bad = []
    for x in steps(f.read_text()):
        if re.search(r"vars\.ORACLE_HOST", x) and "secrets.ORACLE_HOST || vars.ORACLE_HOST" not in x: bad.append("the address is not taken from the secret first: " + x.strip()[:90])
        if re.search(r"(^|[\s|(!;])ssh\s", x) and re.search(r"@\$\{?HOST", x):
            tail = re.sub(r"'[^']*'|\"[^\"]*\"", "", x[x.find("HOST") + 4:].lstrip("}").removeprefix('"'))   # what stands outside the quotes is this machine's part of the command
            if not re.search(r">\s*(/tmp/|/dev/null)|\|\s*python3 \S*public_log\.py", tail): bad.append("the server's answer is printed: " + x.strip()[:90])
        y = re.sub(r"\$\(wc -l < [^)]*\)|echo \"\w+=[^\"$]*\" >> \"\$GITHUB_ENV\"", "N", x)   # how many lines may be said
        if re.search(r"\b(cat|tail|head|tee|echo)\b.*(/tmp/(demo|answer|inspect|journal)|\$out\b)", y) and not re.search(r"public_log\.py|>\s*(/tmp/|/dev/null)", y): bad.append("a saved answer is printed: " + x.strip()[:90])
        if re.search(r"path:.*(/tmp/(demo|answer|inspect|journal|desk|gold/book)\b|reports/demo-daily)", x) and ".enc" not in x: bad.append("a file with trades is kept for download: " + x.strip()[:90])
    assert not bad, "\n".join(bad)
