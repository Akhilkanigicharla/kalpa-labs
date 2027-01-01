"""code_lookup.py: the order of the tools, the hand-over when one fails, the switch, and what counts as a lookup word.
No network and no real tool: every command is answered by a stand-in."""
import os, sys, tempfile, time, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_lookup as L


class Fake:
    """Stands in for sh(): records each command and answers from a table keyed by the tool's name."""

    def __init__(self, **answers):
        self.answers, self.calls = answers, []

    def __call__(self, cmd, timeout=120, root=None):
        self.calls.append(cmd)
        if cmd[:2] == ["git", "ls-files"]:
            return 0, "00-hq/crew/open_work.py\n00-hq/crew/test_open_work.py\n00-hq/tools/deep/open_work_notes.md\nREADME.md\n"
        if cmd[0] == "git":
            return 0, self.answers.get("head", "abc") + "\n" if "rev-parse" in cmd else self.answers.get("dirty", "")
        tool = "memory" if "codebase-memory-mcp@0.13.0" in cmd else "codegraph" if cmd[:3] == L.CODEGRAPH else "graft" if cmd[:3] == L.GRAFT else "grep"
        if tool == "memory" and "list_projects" in cmd:
            return 0, '{"projects":[{"name":"kalpa","root_path":"%s"}]}' % self.root if "memory" in self.answers else "{}"
        if cmd[-1] in ("build", "sync") or "init" in cmd or "index_repository" in cmd:
            return (0, "ok") if tool in self.answers else (1, "")
        return (0, self.answers[tool]) if tool in self.answers else (1, "")

    def tools(self):
        return [("memory" if "codebase-memory-mcp@0.13.0" in c else "codegraph" if c[:3] == L.CODEGRAPH else "graft" if c[:3] == L.GRAFT else c[0]) for c in self.calls]


class Lookup(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = self.dir.name
        self.keep = (tempfile.tempdir, os.environ.pop("KL_CODE_LOOKUP", None))
        tempfile.tempdir = self.root  # the index stamp goes to the throw-away folder

    def tearDown(self):
        tempfile.tempdir = self.keep[0]
        if self.keep[1] is not None:
            os.environ["KL_CODE_LOOKUP"] = self.keep[1]
        self.dir.cleanup()

    def go(self, word="open_work", mode=None, **answers):
        fake = Fake(**answers)
        fake.root = self.root
        return L.lookup(word, 10, mode, fake, self.root), fake

    def test_the_winner_answers_first_with_the_file_names_on_top(self):
        (tool, text), fake = self.go(memory="results: 1  (cols: qn label file lines in out)\n  kalpa.save Function 00-hq/crew/open_work.py 10-20 1 2\ntotal: 1\nreturned: 1\nhas_more: false\ntruncated: false\n")
        self.assertEqual(tool, "memory")
        self.assertTrue(text.startswith("FILES named like it:\n00-hq/crew/open_work.py\n00-hq/crew/test_open_work.py\n"))
        self.assertIn("kalpa.save Function", text)
        for noise in ("total: 1", "returned: 1", "has_more", "truncated"):
            self.assertNotIn(noise, text)
        self.assertNotIn("codegraph", fake.tools())

    def test_each_tool_hands_over_to_the_next_when_it_cannot_run(self):
        self.assertEqual(self.go(codegraph="function open_work\n  a.py:1")[0][0], "codegraph")
        self.assertEqual(self.go(graft="a.py: open_work")[0][0], "graft")
        (tool, text), _ = self.go(grep="./a.py\n")
        self.assertEqual((tool, "./a.py" in text), ("grep", True))

    def test_a_tool_that_finds_nothing_hands_over_too(self):
        (tool, _), _ = self.go(memory="results: 0\ntotal: 0\n", codegraph='[i] No results found for "open_work"', graft="x.py: open_work")
        self.assertEqual(tool, "graft")

    def test_nothing_anywhere_still_gives_the_file_names_and_never_fails(self):
        (tool, text), _ = self.go()
        self.assertEqual((tool, text.splitlines()[1]), ("files", "00-hq/crew/open_work.py"))
        self.assertEqual(self.go("zz_nothing_here")[0], ("none", ""))

    def test_the_switch(self):
        all_on = dict(memory="results: 1\n  m", codegraph="c", graft="g", grep="./r")
        self.assertEqual([self.go(mode=m, **all_on)[0][0] for m in ("memory", "codegraph", "graft", "grep", "nonsense")],
                         ["memory", "codegraph", "graft", "grep", "memory"])
        os.environ["KL_CODE_LOOKUP"] = "grep"
        (tool, _), fake = self.go(**all_on)
        self.assertEqual((tool, [t for t in fake.tools() if t in ("memory", "codegraph", "graft")]), ("grep", []))  # off = no outside tool is started

    def test_codegraph_explore_is_never_called_and_its_usage_reports_are_off(self):
        _, fake = self.go(mode="codegraph", codegraph="c")
        self.assertFalse(any("explore" in c for c in fake.calls))
        self.assertEqual((L.QUIET["CODEGRAPH_TELEMETRY"], L.QUIET["DO_NOT_TRACK"]), ("0", "1"))

    def test_only_plain_words_are_looked_up(self):
        for bad in ("", "a", "-rf", "--help", ".env", "two words", "a;b", "$(x)", "x" * 81):
            with self.assertRaises(ValueError, msg=bad):
                L.lookup(bad, 10, "grep", Fake(), self.root)
        self.assertEqual(L.main(["code_lookup.py"]), 2)

    def test_file_names_put_the_closest_match_first_and_stop_at_ten(self):
        self.assertEqual(L.files("open_work", Fake())[:2], ["00-hq/crew/open_work.py", "00-hq/crew/test_open_work.py"])
        self.assertEqual(L.files("README", Fake()), ["README.md"])

    def test_the_index_is_rebuilt_on_a_new_commit_and_on_edits_only_after_a_while(self):
        stamp = os.path.join(self.root, "stamp")
        self.assertTrue(L.stale(stamp, Fake()))
        L.mark(stamp, Fake(), "kalpa")
        self.assertFalse(L.stale(stamp, Fake()))
        self.assertTrue(L.stale(stamp, Fake(head="new")))
        self.assertFalse(L.stale(stamp, Fake(dirty=" M a.py")))  # an edit a minute ago: no 30 second rebuild for every lookup
        self.assertTrue(L.stale(stamp, Fake(dirty=" M a.py"), now=time.time() + L.REFRESH + 1))


if __name__ == "__main__":
    unittest.main()
