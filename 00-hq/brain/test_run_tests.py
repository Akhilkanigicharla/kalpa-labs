#!/usr/bin/env python3
"""run_tests.py must go red for every way a brain test can fail, the quiet ones too (2 Jan 2027)."""
import contextlib, io, os, tempfile, unittest
import run_tests

HEAD = "import threading, unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        "
MAIN = "\nif __name__ == '__main__':\n    unittest.main()\n"


class RunTests(unittest.TestCase):
    def run_files(self, **files):
        with tempfile.TemporaryDirectory() as d:
            for name, text in files.items():
                with open(os.path.join(d, f"test_{name}.py"), "w", encoding="utf-8") as f:
                    f.write(text)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = run_tests.main([d])
        return code, out.getvalue()

    def test_good_files_pass(self):
        code, out = self.run_files(unit=HEAD + "t = threading.Thread(target=int); t.start(); t.join()" + MAIN, script="assert 1 == 1\n")
        self.assertEqual((code, out.count("ok  ")), (0, 2), out)

    def test_each_quiet_failure_is_red(self):
        for name, text in {
            "plain": HEAD + "self.fail('x')" + MAIN,
            "script": "assert 1 == 2\n",
            "thread": HEAD + "t = threading.Thread(target=lambda: 1 / 0); t.start(); t.join()" + MAIN,
            "late_thread": HEAD + "threading.Timer(0.2, lambda: 1 / 0).start()" + MAIN,
            "never_started": HEAD + "self.fail('x')\n",
        }.items():
            with self.subTest(name):
                code, out = self.run_files(**{name: text, "zz_after": "print('ran')\n"})
                self.assertEqual(code, 1, out)
                self.assertIn("FAIL", out)
                self.assertIn("test_zz_after.py", out)  # a failure never skips the files after it

    def test_a_hanging_file_and_an_empty_folder_are_red(self):
        old, run_tests.LIMIT = run_tests.LIMIT, 1
        try:
            self.assertEqual(self.run_files(hang="import time\ntime.sleep(20)\n")[0], 1)
        finally:
            run_tests.LIMIT = old
        self.assertEqual(self.run_files()[0], 1)


if __name__ == "__main__":
    unittest.main()
