"""Offline tests for py_dep_audit.py (A504). Run: python3 00-hq/tools/test_py_dep_audit.py"""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
import py_dep_audit as d

HERE = os.path.dirname(os.path.abspath(__file__))


def write(root, rel, text):
    os.makedirs(os.path.join(root, os.path.dirname(rel)), exist_ok=True)
    open(os.path.join(root, rel), "w").write(text)


class T(unittest.TestCase):
    def test_find_reqs_skips_vendor_archive_venv(self):
        with tempfile.TemporaryDirectory() as r:
            for p in ["07-a/requirements.txt", "01-b/x/requirements-extra.txt", "00-hq/vendor/v/requirements.txt",
                      "archive/old/requirements.txt", "01-b/.venv/requirements.txt", "01-b/notes.txt"]:
                write(r, p, "x==1\n")
            self.assertEqual(d.find_reqs(r), ["01-b/x/requirements-extra.txt", "07-a/requirements.txt"])

    def test_workflow_pins_exact_only_and_comments_dropped(self):
        with tempfile.TemporaryDirectory() as r:
            write(r, ".github/workflows/a.yml",
                  "      - run: pip install playwright==1.56.0 pillow==13.0.0 && python -m playwright install\n"
                  "        run: python3 -m pip install -q pytest==9.1.1  # not pytest==8.3.3\n"
                  "          pip install torch==2.5.1 torchaudio==2.5.1 --index-url https://x\n"
                  "          pip install 'uvicorn[standard]==0.32.1' requests>=2 numpy\n"
                  "      - run: echo pillow==1.0.0\n")
            pins = d.workflow_pins(r)
            self.assertEqual(sorted(pins), [("pillow", "13.0.0"), ("playwright", "1.56.0"), ("pytest", "9.1.1"),
                                            ("torch", "2.5.1"), ("torchaudio", "2.5.1"), ("uvicorn", "0.32.1")])

    def test_clean_passes(self):
        rows, bad = d.audit({"a/requirements.txt": [("x", "1")]}, lambda pairs: {}, [], "2026-12-19")
        self.assertEqual(bad, 0)
        self.assertEqual(rows[0]["result"], "PASS")

    def test_hole_in_sub_dependency_fails(self):
        found = {("starlette", "0.41.3"): (["PYSEC-1", "PYSEC-2"], "1.3.1")}
        rows, bad = d.audit({"voice/requirements.txt": [("fastapi", "0.115.6"), ("starlette", "0.41.3")]},
                            lambda pairs: found, [], "2026-12-19")
        self.assertEqual(bad, 1)
        self.assertEqual((rows[0]["pkg"], rows[0]["fix"], rows[0]["result"]), ("starlette 0.41.3", "1.3.1", "FAIL"))

    def test_allow_needs_same_source_and_unexpired(self):
        found = {("pillow", "12.3.0"): (["CVE-1"], "13.0.0")}
        allow = [{"source": "voice/requirements.txt", "package": "pillow", "version": "12.3.0",
                  "reason": "r", "roadmap": "A505", "until": "2027-01-31"}]
        _, bad = d.audit({"voice/requirements.txt": [("pillow", "12.3.0")]}, lambda p: found, allow, "2026-12-19")
        self.assertEqual(bad, 0)
        _, bad = d.audit({"other/requirements.txt": [("pillow", "12.3.0")]}, lambda p: found, allow, "2026-12-19")
        self.assertEqual(bad, 1, "an allow entry covers one source only")
        _, bad = d.audit({"voice/requirements.txt": [("pillow", "12.3.0")]}, lambda p: found, allow, "2027-02-01")
        self.assertEqual(bad, 1, "an expired allow entry fails again")

    def test_failures_fail_closed(self):
        _, bad = d.audit({"a": [("x", "1")]}, lambda p: (_ for _ in ()).throw(FileNotFoundError()), [], "2026-12-19")
        self.assertEqual(bad, 1)
        rows, bad = d.audit({"a": ValueError("resolve")}, lambda p: {}, [], "2026-12-19")
        self.assertEqual(bad, 1)
        self.assertIn("resolve", rows[0]["result"])

    def test_allow_file_entries_are_complete(self):
        allow = json.load(open(os.path.join(HERE, "py_dep_allow.json")))["allow"]
        for a in allow:
            self.assertTrue(all(a.get(k) for k in ("source", "package", "version", "reason", "roadmap", "until")), a)
            self.assertLessEqual(a["until"], "2027-03-31", "allow entries last at most ~3 months")

    def test_markdown_table(self):
        rows, _ = d.audit({"a": [("x", "1")]}, lambda p: {("x", "1"): (["CVE-9"], "2")}, [], "2026-12-19")
        md = d.markdown(rows, {"p.txt": "why"})
        self.assertIn("| a | x 1 | 1 (CVE-9…) | 2 | FAIL |", md)
        self.assertIn("NOT RESOLVED: why", md)


if __name__ == "__main__":
    unittest.main(verbosity=1)
