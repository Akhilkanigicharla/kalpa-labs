#!/usr/bin/env python3
"""Runs every brain test on its own and stops at the end with an error if any failed (2 Jan 2027).

    python3 00-hq/brain/run_tests.py 00-hq/brain 00-hq/record

Why not a list of `a && b && c` in the workflow: bash -e ignores a failure in the middle of it, so the run stayed green with a
failing test and the tests after it never ran. Three more ways a failure can hide are closed here (Antigravity found the first):
  - an error inside a thread: unittest prints it and still says OK;
  - a unittest file that never starts its tests (no unittest.main());
  - a test that hangs.
Standard library only; no network, no model."""
import glob, os, re, runpy, subprocess, sys, threading

LIMIT = 240  # seconds for one file


def one(path):
    """The child: runs one test file as if it were started directly, and fails on an error in any thread."""
    bad = []
    show = threading.excepthook

    def hook(args):
        if args.exc_type is not SystemExit:
            bad.append(args)
        show(args)
    threading.excepthook = hook
    sys.argv, sys.path[0], code = [path], os.path.dirname(os.path.abspath(path)), 0
    try:
        runpy.run_path(path, run_name="__main__")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 0 if e.code is None else 1
    for t in threading.enumerate():
        if t is not threading.current_thread() and not t.daemon:
            t.join(10)
    if bad:
        print(f"{len(bad)} error(s) inside a thread", file=sys.stderr)
    sys.stdout.flush(); sys.stderr.flush()
    return code or (1 if bad else 0)


def check(path):
    """(None, output) when the file passed, else (why, output)."""
    try:
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", path], capture_output=True, text=True, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return f"not finished after {LIMIT} s", ""
    out = r.stdout + r.stderr
    if r.returncode:
        return f"exit {r.returncode}", out
    with open(path, encoding="utf-8") as f:
        if re.search(r"^class \w+\(.*TestCase\)", f.read(), re.M) and not re.search(r"^Ran [1-9]\d* test", out, re.M):
            return "has tests but ran none", out
    return None, out


def main(folders):
    files = [f for d in folders for f in sorted(glob.glob(os.path.join(d, "test_*.py")))]
    failed = []
    for f in files:
        why, out = check(f)
        print(f"{'FAIL' if why else 'ok  '} {f}{': ' + why if why else ''}", flush=True)
        if why:
            failed.append(f)
            print("\n".join(out.splitlines()[-40:]), flush=True)
    if not files:
        print("::error::no test files found")
    if failed:
        print("::error::failed: " + " ".join(failed))
    return 1 if failed or not files else 0


if __name__ == "__main__":
    sys.exit(one(sys.argv[2]) if sys.argv[1:2] == ["--one"] else main(sys.argv[1:]))
