#!/usr/bin/env python3
"""One code lookup for every builder (1 Jan 2027, Akhil: "Install code graph like find similar product which is free").

    python3 00-hq/tools/code_lookup.py <word> [--limit 10]

Answers "where is <word>?" with the least text that still holds the answer: the files named like it, then the symbols a
code index finds (name, kind, file, lines). Five free tools were tried on 10 real Kalpa code questions with a known answer
file (00-hq/research/token-savers.md). Text returned, answers found, on GitHub's machines:
  plain grep 28,048 tokens 10/10 · code-review-graph 8,245 10/10 · Graft 7,578 10/10 · CodeGraph query 1,702 9/10
  codebase-memory-mcp 1,052 10/10 · ctags 463 7/10 · CodeGraph "explore" 62,413 2/10: never use explore.
Through this command, in a cloud session: codebase-memory-mcp 1,018 10/10, CodeGraph 1,359 10/10, grep 3,534 10/10.

So the order is: codebase-memory-mcp 0.13.0 (MIT, no usage reports, index in ~/.cache, a checksum-checked program from its
own GitHub release), then CodeGraph 1.6.7 query (MIT, index in the git-ignored .codegraph/, its anonymous usage reports
switched off here on every call), then Graft (in use since 9 Nov 2026), then plain grep. A tool that can't run or finds
nothing hands over to the next, so a lookup never fails a build. No key, no account, nothing sent anywhere.

Switch: KL_CODE_LOOKUP=memory (default) | codegraph | graft | grep (grep = off, the way it worked before)."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODEGRAPH = ["npx", "-y", "@colbymchenry/codegraph@1.6.7"]
MEMORY = ["npx", "-y", "codebase-memory-mcp@0.13.0", "cli"]
GRAFT = ["npx", "-y", "@nanonets/graft@0.10.1"]
NOISE = re.compile(r"^(total|returned): \d+$|^(has_more|truncated): false$")
QUIET = {"CODEGRAPH_TELEMETRY": "0", "DO_NOT_TRACK": "1"}
REFRESH = 900  # seconds: edits that are not committed yet are picked up at most this late, so a build never waits 30 s a lookup
WORD = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.\-]{1,79}")
SKIP = ["--exclude-dir=node_modules", "--exclude-dir=.git", "--exclude-dir=graft", "--exclude-dir=.codegraph"]


def sh(cmd, timeout=120, root=ROOT):
    """(exit code, text). Never raises: a missing tool or a slow one is just a failed try."""
    try:
        p = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=timeout, errors="replace", env={**os.environ, **QUIET})
        return p.returncode, p.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 99, ""


def files(word, run=sh, limit=10):
    """Tracked files whose path holds the word: the cheapest answer to "which file is X"."""
    rows = [f for f in run(["git", "ls-files"])[1].splitlines() if word.lower() in f.lower()]
    return sorted(rows, key=lambda f: (word.lower() not in os.path.basename(f).lower(), len(f)))[:limit]


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def state(run=sh):
    """[commit, edited files]: what the code looked like when an index was last built."""
    return [run(["git", "rev-parse", "HEAD"])[1].strip(), hashlib.sha1(run(["git", "status", "--porcelain"])[1].encode()).hexdigest()]


def stale(stamp, run=sh, now=None):
    """True when the index must be refreshed: a new commit, or edits and an index older than REFRESH seconds."""
    try:
        seen, age = read(stamp).split("\n"), (now or time.time()) - os.path.getmtime(stamp)
    except OSError:
        return True
    cur = state(run)
    return seen[0] != cur[0] or (seen[1:2] != cur[1:] and age > REFRESH)


def mark(stamp, run=sh, extra=""):
    try:
        with open(stamp, "w") as fh:
            fh.write("\n".join(state(run) + [extra]))
    except OSError:
        pass  # no place to keep the note: the next lookup refreshes again, nothing breaks


def codegraph(word, limit, run=sh, root=ROOT):
    box = os.path.join(root, ".codegraph")
    stamp = os.path.join(box, "kalpa-state")
    if not os.path.isfile(os.path.join(box, "codegraph.db")):
        if run(CODEGRAPH + ["init", "--local-only"], 900)[0] != 0:
            return ""
        mark(stamp, run)
    elif stale(stamp, run):
        run(CODEGRAPH + ["sync"], 300)  # the command line does not refresh by itself; a query on an old index misses new code
        mark(stamp, run)
    rc, out = run(CODEGRAPH + ["query", word, "--limit", str(limit)])
    return out.strip() if rc == 0 and "No results found" not in out else ""


def memory(word, limit, run=sh, root=ROOT):
    """codebase-memory-mcp: one line a symbol (name, kind, file, lines). Its index lives in ~/.cache, outside the repo."""
    def project():
        try:
            rows = json.loads(run(MEMORY + ["--quiet", "list_projects", "--format", "json"])[1]).get("projects", [])
        except ValueError:
            return ""
        return next((p["name"] for p in rows if os.path.realpath(p.get("root_path", "")) == os.path.realpath(root)), "")
    stamp = os.path.join(tempfile.gettempdir(), "kalpa-lookup-" + hashlib.sha1(root.encode()).hexdigest()[:12])
    if stale(stamp, run):
        if run(MEMORY + ["index_repository", "--repo-path", root], 900)[0] != 0 or not project():
            return ""
        mark(stamp, run, project())
    try:
        name = read(stamp).split("\n")[-1]
    except OSError:
        name = project()
    either = "".join(f"[{c.lower()}{c.upper()}]" if c.isalpha() else re.escape(c) for c in word)  # its regex has no ignore-case flag
    for ask in (["--name-pattern", f".*{either}.*"], ["--query", word]):
        rc, out = run(MEMORY + ["search_graph", "--project", name, "--limit", str(limit)] + ask)
        if rc == 0 and not re.search(r"^(results|total): 0\b", out, re.M) and out.strip():
            return "\n".join(ln for ln in out.strip().splitlines() if not NOISE.match(ln))
    return ""


def graft(word, limit, run=sh, root=ROOT):
    if not os.path.isdir(os.path.join(root, "graft")) and run(GRAFT + ["build"], 600)[0] != 0:
        return ""
    rc, out = run(GRAFT + ["grep", word])
    return out.strip() if rc == 0 else ""


def grep(word, limit, run=sh, root=ROOT):
    return run(["grep", "-rIl", "-i"] + SKIP + [word, "."])[1].strip()


LAST = [("graft", graft), ("grep", grep)]
ORDER = {"memory": [("memory", memory), ("codegraph", codegraph)] + LAST, "codegraph": [("codegraph", codegraph), ("memory", memory)] + LAST,
         "graft": LAST, "grep": LAST[1:]}


def lookup(word, limit=10, mode=None, run=sh, root=ROOT):
    """(tool that answered, text to read). Empty text means nothing in the repo matches."""
    if not WORD.fullmatch(word or ""):
        raise ValueError("a lookup word is 2 to 80 letters, digits, _ . or -, and does not start with - or .")
    mode = (mode or os.environ.get("KL_CODE_LOOKUP") or "memory").strip().lower()
    named = files(word, run)
    head = ("FILES named like it:\n" + "\n".join(named) + "\n\n") if named else ""
    for name, tool in ORDER.get(mode, ORDER["memory"]):
        out = tool(word, limit, run, root)
        if out:
            return name, head + out
    return ("files" if named else "none"), head.strip()


def main(argv):
    limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv[:-1] and argv[argv.index("--limit") + 1].isdigit() else 10
    words = [a for i, a in enumerate(argv[1:], 1) if a != "--limit" and argv[i - 1] != "--limit"]
    if len(words) != 1:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    try:
        tool, text = lookup(words[0], limit)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    print(text or f"nothing in the repo matches {words[0]}")
    print(f"[code lookup: {tool}]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
