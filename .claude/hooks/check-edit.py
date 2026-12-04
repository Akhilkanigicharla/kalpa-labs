#!/usr/bin/env python3
"""After-edit check (from Lydia Hallie's "Rethinking Claude Code Best Practices", Anthropic, Nov 2026).

Runs after every Edit/Write. If the edited file no longer parses, exit 2 sends Claude back to fix it
(exit 1 would let the task finish anyway). Cheap, deterministic, standard library only.
"""
import json, sys, ast, subprocess
from pathlib import Path

try:
    path = Path(json.load(sys.stdin).get("tool_input", {}).get("file_path", ""))
except Exception:
    sys.exit(0)
if not path.is_file() or path.stat().st_size > 2_000_000:
    sys.exit(0)

err = None
try:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".py":
        ast.parse(text, str(path))
    elif path.suffix == ".json":
        json.loads(text)
    elif path.suffix in (".js", ".mjs", ".cjs"):
        r = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True, timeout=20)
        if r.returncode:
            err = (r.stderr or r.stdout).strip().splitlines()[-1:]
            err = err[0] if err else "syntax error"
except FileNotFoundError:   # node missing: skip the JS check
    pass
except subprocess.TimeoutExpired:
    pass
except (SyntaxError, ValueError, UnicodeDecodeError) as e:
    err = str(e)

if err:
    print(f"{path.name} no longer parses: {err}. Fix it before moving on.", file=sys.stderr)
    sys.exit(2)
