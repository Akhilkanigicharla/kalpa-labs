#!/usr/bin/env python3
"""Offline tests for seed_state.py. Run: python3 00-hq/oracle-coder/test_seed_state.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kalpa_coder as K
import seed_state as S

Q = "# queue\n\n- [ ] Fix the typo in README.md, top line\n- [ ] Add a test for x.py\n- [x] done already\n"
t1, t2 = "Fix the typo in README.md, top line", "Add a test for x.py"
prs = [{"head": {"ref": f"coder/20261218-{K.slug(t1)}"}, "title": "coder: something else", "body": "", "html_url": "u1"},
       {"head": {"ref": "feat/other"}, "title": t2, "body": t2, "html_url": "u2"}]
st = S.seed(prs, Q)
assert st["tasks"] == {K.task_id(t1): {"task": t1, "tries": 1, "pr": "u1"}}, st
assert K.pick_task(Q, st) == t2, "the backup coder skips the delivered task and takes the next one"
prs.append({"head": {"ref": "coder/20261219-x"}, "title": "coder: x", "body": "Task (from queue): Add a test for y.py", "html_url": "u3"})
assert K.pick_task(Q, S.seed(prs, Q)) == t2, "a different task text does not count as delivered"
prs[-1]["body"] = "Task (from queue): Add a test for x.py"
assert K.pick_task(Q, S.seed(prs, Q)) is None, "task text in a coder PR body counts"
print("PASS seed_state: 4 checks")
