"""Python dependency audit (A504, ENGINEERING-CHECKS row 33; Akhil's 19 Dec 2026 reel "10 things to tell
Claude before you ship", item 9 "Update risky dependencies").

dep_audit.py covers every package-lock.json; this covers the Python side, which had no check:
  1. every requirements*.txt in a world folder: resolved to its full tree (pip --dry-run --report,
     metadata only, nothing installed), so a hole in a sub-dependency (e.g. starlette under fastapi) counts;
  2. every exact `pip install name==version` pin in .github/workflows/*.yml.
Each exact pin is checked with pip-audit (Apache-2.0, PyPA) `--no-deps --disable-pip`.
Any known vulnerability fails, unless py_dep_allow.json lists that package + version for that source
with a reason and an `until` date (an expired entry fails again). Errors fail closed.
Usage: python3 00-hq/tools/py_dep_audit.py [repo root]   (needs pip-audit on PATH)
"""
import datetime, glob, json, os, re, subprocess, sys, tempfile

SKIP = {"node_modules", ".claude", "vendor", ".git", "graft", "archive", ".venv", "venv"}
PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?==([0-9][^\s;#]*)$")
NOT_RESOLVED = {"01-botbhai/botbhai/voice/requirements-parler.txt":
                "git-pinned parler-tts; resolving it builds the package and pulls torch (~800 MB). Its torch pin is "
                "audited as a workflow pin (telugu-voice.yml)."}


def find_reqs(root):
    out = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP and not x.startswith("."))
        out += [os.path.relpath(os.path.join(dirpath, f), root).replace(os.sep, "/")
                for f in sorted(files) if f.startswith("requirements") and f.endswith(".txt")]
    return sorted(out)


def workflow_pins(root):
    """{(name, version): [workflow files]} for exact pins on `pip install` lines (comments dropped)."""
    pins = {}
    for path in sorted(glob.glob(os.path.join(root, ".github", "workflows", "*.y*ml"))):
        for line in open(path, encoding="utf-8"):
            line = line.split("#", 1)[0]
            m = re.search(r"pip3? install (.*)", line)
            if not m:
                continue
            for tok in re.split(r"\s+|&&|;|\|", m.group(1)):
                p = PIN.match(tok.strip("'\""))
                if p:
                    key = (p.group(1).lower().replace("_", "-"), p.group(2))
                    pins.setdefault(key, []).append(os.path.basename(path))
    return pins


def resolve(path):
    """Full dependency tree of a requirements file as (name, version) pairs; nothing is installed."""
    with tempfile.TemporaryDirectory() as t:
        rep = os.path.join(t, "r.json")
        subprocess.run([sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed", "--quiet",
                        "--report", rep, "-r", path], check=True, capture_output=True, timeout=600)
        items = json.load(open(rep))["install"]
    return sorted((i["metadata"]["name"].lower().replace("_", "-"), i["metadata"]["version"]) for i in items)


def pip_audit(pairs):
    """{(name, version): [vuln ids]} via pip-audit on exact pins. Several versions of one package
    are split into rounds, because pip-audit refuses duplicate names in one file."""
    found, rounds = {}, []
    for n, v in pairs:
        for r in rounds:
            if n not in r:
                r[n] = v
                break
        else:
            rounds.append({n: v})
    for r in rounds:
        with tempfile.TemporaryDirectory() as t:
            req, out = os.path.join(t, "pins.txt"), os.path.join(t, "out.json")
            open(req, "w").write("".join(f"{n}=={v}\n" for n, v in sorted(r.items())))
            subprocess.run(["pip-audit", "--no-deps", "--disable-pip", "--progress-spinner", "off",
                            "-r", req, "-f", "json", "-o", out], capture_output=True, timeout=600)
            for d in json.load(open(out))["dependencies"]:
                ids = sorted({x["id"] for x in d.get("vulns") or []})
                fixes = sorted({f for x in d.get("vulns") or [] for f in x.get("fix_versions", [])},
                               key=lambda s: [(int(p), "") if p.isdigit() else (-1, p) for p in s.split(".")])
                if ids:
                    found[(d["name"].lower().replace("_", "-"), d["version"])] = (ids, fixes[-1] if fixes else "")
    return found


def allowed(allow, source, name, version, today):
    for a in allow:
        if a["package"] == name and a["version"] == version and a["source"] == source:
            return a if a["until"] >= today else None
    return None


def audit(sources, audit_fn, allow, today):
    """sources: {source label: [(name, version)]} or {label: Exception}. Returns rows, failing count."""
    rows, bad = [], 0
    every = sorted({p for s in sources.values() if not isinstance(s, Exception) for p in s})
    try:
        found = audit_fn(every)
    except Exception as e:  # pip-audit missing, network down, bad JSON: never a pass
        return [{"source": "pip-audit", "pkg": "-", "ids": "-", "fix": "-", "result": f"FAIL ({type(e).__name__})"}], 1
    for src, pairs in sources.items():
        if isinstance(pairs, Exception):
            rows.append({"source": src, "pkg": "-", "ids": "-", "fix": "-", "result": f"FAIL (resolve: {type(pairs).__name__})"})
            bad += 1
            continue
        hits = [(n, v) for n, v in pairs if (n, v) in found]
        for n, v in hits:
            ids, fix = found[(n, v)]
            a = allowed(allow, src, n, v, today)
            res = f"ALLOWED until {a['until']} ({a['roadmap']})" if a else "FAIL"
            bad += not a
            rows.append({"source": src, "pkg": f"{n} {v}", "ids": f"{len(ids)} ({ids[0]}…)", "fix": fix, "result": res})
        if not hits:
            rows.append({"source": src, "pkg": f"{len(pairs)} packages", "ids": "0", "fix": "-", "result": "PASS"})
    return rows, bad


def markdown(rows, skipped):
    lines = ["### Dependency audit (Python: requirements trees + workflow pins, pip-audit)", "",
             "| Source | Package | Known holes | Fixed in | Result |", "|---|---|---|---|---|"]
    lines += [f"| {r['source']} | {r['pkg']} | {r['ids']} | {r['fix']} | {r['result']} |" for r in rows]
    lines += [f"| {k} | - | - | - | NOT RESOLVED: {v} |" for k, v in skipped.items()]
    return "\n".join(lines)


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    allow = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "py_dep_allow.json")))["allow"]
    sources, skipped = {}, {}
    for r in find_reqs(root):
        if r in NOT_RESOLVED:
            skipped[r] = NOT_RESOLVED[r]
            continue
        try:
            sources[r] = resolve(os.path.join(root, r))
        except Exception as e:
            sources[r] = e
    pins = workflow_pins(root)
    sources["workflow pins"] = sorted(pins)
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    rows, bad = audit(sources, pip_audit, allow, today)
    print(markdown(rows, skipped))
    print(f"\n{len(sources)} sources, {bad} failing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
