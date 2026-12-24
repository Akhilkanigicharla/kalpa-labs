"""A618: minify.py shrinks a built app's shipped scripts (store-legal: spaces + private names only, nothing hidden).
Skips when terser is not installed, so the ordinary build and every other test run the readable source."""
import pathlib, re, shutil, subprocess, sys
import pytest

HERE = pathlib.Path(__file__).resolve().parents[1]


def _terser():
    local = HERE / "node_modules" / ".bin" / "terser"
    return str(local) if local.exists() else shutil.which("terser")


def _build(out):
    r = subprocess.run([sys.executable, str(HERE / "build.py"), "--only", "ssc-cgl", "--out", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


@pytest.mark.skipif(not _terser(), reason="terser not installed")
def test_minify_shrinks_scripts_and_keeps_keys(tmp_path):
    out = tmp_path / "d"
    _build(out)
    app = out / "ssc-cgl" / "app.js"
    plain = app.read_text(encoding="utf-8")
    r = subprocess.run([sys.executable, str(HERE / "minify.py"), str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    mini = app.read_text(encoding="utf-8")
    assert len(mini.encode()) < len(plain.encode()), "app.js was not shrunk"
    assert subprocess.run(["node", "--check", str(app)]).returncode == 0, "minified app.js does not parse"
    # terser renames the local t() function, but the label-key string literals must survive untouched
    src_keys = set(re.findall(r"\bt\(['\"](\w+)['\"]", plain))
    assert src_keys, "no t() keys in source?"
    missing = src_keys - set(re.findall(r"['\"](\w+)['\"]", mini))
    assert not missing, f"label keys lost in minify: {sorted(missing)[:5]}"


def test_source_stays_readable():
    src = (HERE / "web" / "app.js").read_text(encoding="utf-8")
    assert "//" in src or "/*" in src, "web/ source should keep comments (readable)"


def test_missing_terser_is_graceful(tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("minify_mod", HERE / "minify.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    monkeypatch.setattr(m, "terser", lambda: None)
    (tmp_path / "a.js").write_text("const x = 1;\n", encoding="utf-8")
    assert m.minify_dir(tmp_path) == 0  # no terser -> 0 saved, no crash
