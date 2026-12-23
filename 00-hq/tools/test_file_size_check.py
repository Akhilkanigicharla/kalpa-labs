"""Tidy-code rule (Akhil's reel, 23 Dec 2026): one job per file, code files under 300 lines, big old files may not grow.
Run: python3 00-hq/tools/test_file_size_check.py"""
import json, pathlib, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import file_size_check as fsc  # noqa: E402


def make(tmp, files, baseline=None):
    for rel, n in files.items():
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x = 1\n" * n, encoding="utf-8")
    if baseline is not None:
        (tmp / "base.json").write_text(json.dumps(baseline), encoding="utf-8")
    return tmp / "base.json"


def run(files, baseline=None):
    with tempfile.TemporaryDirectory() as d:
        tmp = pathlib.Path(d)
        base = make(tmp, files, baseline)
        return fsc.check(tmp, list(files), fsc.load_baseline(base))


def test_small_new_file_passes():
    assert run({"01-botbhai/a.py": 300}, {})["fail"] == []


def test_new_file_over_limit_fails():
    out = run({"01-botbhai/a.py": 301}, {})
    assert out["fail"] and "a.py" in out["fail"][0]


def test_known_big_file_may_shrink_not_grow():
    base = {"01-botbhai/big.js": {"lines": 500, "why": "old"}}
    assert run({"01-botbhai/big.js": 480}, base)["fail"] == []
    assert run({"01-botbhai/big.js": 501}, base)["fail"]


def test_shrunk_below_limit_is_reported_for_removal():
    base = {"01-botbhai/big.js": {"lines": 500, "why": "old"}}
    out = run({"01-botbhai/big.js": 200}, base)
    assert out["fail"] == [] and out["tighten"]


def test_baseline_entry_needs_a_reason():
    base = {"01-botbhai/big.js": {"lines": 500, "why": ""}}
    assert run({"01-botbhai/big.js": 400}, base)["fail"]


def test_only_code_files_and_not_vendored():
    assert fsc.is_code("01-botbhai/a.py") and fsc.is_code("07-trading/ea/x.mqh") and fsc.is_code("03-kits/delivery/m.gs")
    for p in ("README.md", "a/data.json", "00-hq/vendor/x/big.py", "archive/old.js", ".claude/skills/s/x.mjs",
              "x/node_modules/y.js", "x/app.min.js", "x/dist/app.js"):
        assert not fsc.is_code(p), p


def test_tighten_never_raises_or_adds():
    base = {"a.py": {"lines": 500, "why": "old"}, "b.py": {"lines": 400, "why": "old"}}
    new = fsc.tighten(base, {"a.py": 450, "b.py": 120, "c.py": 900})
    assert new == {"a.py": {"lines": 450, "why": "old"}}


def test_repo_passes_today():
    root = pathlib.Path(__file__).resolve().parents[2]
    out = fsc.check(root, fsc.tracked_files(root), fsc.load_baseline(fsc.BASELINE))
    assert out["fail"] == [], out["fail"][:5]


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); n += 1
    print(f"{n} file-size checks passed")
