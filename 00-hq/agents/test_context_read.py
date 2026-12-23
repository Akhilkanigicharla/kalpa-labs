#!/usr/bin/env python3
"""Checks for context_read.py. Run: python3 00-hq/agents/test_context_read.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import context_read as C

fails = 0
def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name); fails += 0 if cond else 1

root = tempfile.mkdtemp()
open(os.path.join(root, "plan.md"), "w").write("HEAD " + "x" * 20000 + " NEWEST-ENTRY")
open(os.path.join(root, "small.md"), "w").write("small file")
open(os.path.join(root, "other.md"), "w").write("other file")
out = C.read_context(["plan.md", "small.md", "other.md"], root, 3000)
check("a long file keeps its head and its newest end", "HEAD" in out and "NEWEST-ENTRY" in out)
check("the cut is marked with what was left out", "characters of this file not shown" in out and "plan.md#L1-L80" in out)
check("the budget is kept", len(out) <= 3000 + 200)
check("files that no longer fit are named, not dropped", "not shown (over this task's context budget): small.md, other.md" in out)
check("a short file is untouched", C.read_context(["small.md"], root, 3000) == "--- small.md ---\nsmall file")
check("clip never grows the text", all(len(C.clip("y" * 5000, r, "p")) <= r for r in (50, 300, 1000, 4999)))
check("missing and outside paths say not found", C.read_context(["../x", "nope.md"], root, 3000).count("(not found)") == 2)
sys.exit(1 if fails else 0)
