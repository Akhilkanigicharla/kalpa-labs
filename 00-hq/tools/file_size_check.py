"""Tidy-code check (Akhil's reel, 23 Dec 2026: "give every file one job, and keep each one under 300 lines").
New code files must stay at or under 300 lines. Files that were already longer on 23 Dec 2026 are listed in
file_size_baseline.json and may shrink but never grow; when one drops to 300 or less, `--tighten` removes it.
Adding a file to the baseline by hand needs a "why" (a reason it cannot be split yet).
Run: python3 00-hq/tools/file_size_check.py [--md] [--tighten]"""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BASELINE = pathlib.Path(__file__).resolve().parent / "file_size_baseline.json"
LIMIT = 300
CODE = (".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".mq5", ".mqh", ".gs")
SKIP_PARTS = {"node_modules", "vendor", "archive", "dist", "build", "graft"}


def is_code(rel):
    p = pathlib.PurePosixPath(rel)
    if not rel.endswith(CODE) or ".min." in p.name:
        return False
    if set(p.parts) & SKIP_PARTS or rel.startswith(".claude/skills/"):
        return False
    return True


def tracked_files(root):
    out = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def count_lines(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f)


def load_baseline(path):
    path = pathlib.Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def sizes(root, files):
    root = pathlib.Path(root)
    return {f: count_lines(root / f) for f in files if is_code(f) and (root / f).is_file()}


def check(root, files, baseline):
    now, fail, tighten = sizes(root, files), [], []
    for f, n in sorted(now.items()):
        known = baseline.get(f)
        if known is None:
            if n > LIMIT:
                fail.append(f"{f}: {n} lines (new code files stay at or under {LIMIT}; split it by job)")
            continue
        if not str(known.get("why", "")).strip():
            fail.append(f"{f}: baseline entry has no reason (\"why\")")
        if n > known["lines"]:
            fail.append(f"{f}: grew from {known['lines']} to {n} lines (over-{LIMIT} files may only shrink)")
        elif n < known["lines"]:
            tighten.append(f"{f}: {known['lines']} -> {n}")
    return {"fail": fail, "tighten": tighten, "big": sum(1 for n in now.values() if n > LIMIT), "files": len(now)}


def tighten(baseline, now):
    """Lower or remove entries only; never raise a number or add a file."""
    out = {}
    for f, e in baseline.items():
        n = now.get(f)
        if n is None or n <= LIMIT:
            continue
        out[f] = {"lines": min(n, e["lines"]), "why": e["why"]}
    return out


def main(argv):
    files = tracked_files(ROOT)
    base = load_baseline(BASELINE)
    if "--tighten" in argv:
        new = tighten(base, sizes(ROOT, files))
        BASELINE.write_text(json.dumps(new, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"baseline: {len(base)} -> {len(new)} files")
        return 0
    out = check(ROOT, files, base)
    head = f"File size: {out['files']} code files, {out['big']} over {LIMIT} lines (all known), {len(out['fail'])} FAIL"
    if "--md" in argv:
        print(f"### {head}")
    else:
        print(head)
    for line in out["fail"]:
        print(f"- FAIL {line}")
    if out["tighten"]:
        print(f"- {len(out['tighten'])} known big files shrank: run `python3 00-hq/tools/file_size_check.py --tighten`")
    return 1 if out["fail"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
