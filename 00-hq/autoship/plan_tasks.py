#!/usr/bin/env python3
"""Keeps the free builder's list filled (24 Dec 2026): when fewer than `want` tasks wait, a free reasoning model turns open
00-hq/ROADMAP.md items into small, tested first steps. build_tasks.spec_problems() refuses anything out of scope, so a bad
plan costs nothing. No Claude. Run: python3 00-hq/autoship/plan_tasks.py [--dry-run] | merge FILE"""
import datetime as dt, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoship as A  # noqa: E402
import build_tasks as B  # noqa: E402
import runner  # noqa: E402

PLAN_SYS = """You plan work for a free coding model at Kalpa Labs. Turn ONE roadmap item into ONE small first step it can finish alone:
at most 4 files, about 250 lines, standard library only, with an automatic test. Choose the step that brings a paying customer
closest. Skip anything that needs a key, an account, a payment, a price, legal text, a public post, a message to a person, a
design decision by the owner, or a live website. Use only paths that appear in REPO FILES for "files"; new paths go in the same
folders. Answer ONLY JSON, or {} if nothing fits: {"item": "A123", "title": "...", "why": "...", "change": "exact behaviour,
inputs, outputs, edge cases, what the test must prove", "files": ["existing path"], "new_files": ["new path"],
"read": ["existing path the coder should see"], "check": ["python3 path/to/test_x.py" or "node --test path/x.test.mjs"]}"""


def open_items(text, worlds):
    """(id, line) of open ROADMAP items in worlds the builder may work in."""
    out = []
    for line in text.splitlines():
        m = re.match(r"- \[ \] \*\*(A\d+)\*\* (\w+)\b", line)
        if m and m.group(2) in worlds:
            out.append((m.group(1), line))
    return out


def plan(env, dry_run=False, want=3, call=None):
    pol, q = A.load(A.POLICY), A.load(A.QUEUE, {"items": []})
    data = B.load(B.SPECS, {"tasks": []})
    waiting = [s for s in data["tasks"] if s["id"] not in {i["id"] for i in q["items"]}] + \
              [i for i in q["items"] if i.get("kind") == B.KIND and i["status"] == "ready" and i.get("tries", 0) < 2]
    if len(waiting) >= want:
        print(f"plan: {len(waiting)} tasks waiting, nothing to add")
        return 0
    runner.load_usage("autoship")
    folders = pol["build"]["worlds"]
    done = {s.get("item") for s in data["tasks"]} | set(data.get("skipped", []))
    items = [i for i in open_items(open(os.path.join(A.ROOT, "00-hq/ROADMAP.md"), encoding="utf-8").read(), folders) if i[0] not in done]
    added, call = 0, call or (lambda msg: runner.call(runner.ROUTES["reasoning"], msg, env, runner.http_post))
    for aid, line in items[:want]:
        p = B.profile(pol, {"kind": B.KIND})
        world = re.match(r"- \[ \] \*\*A\d+\*\* (\w+)", line).group(1)
        files = [f for f in A.git("ls-files", "--", folders[world]).split("\n") if B.in_scope(f, p) and f.endswith((".py", ".mjs", ".js", ".md"))]
        text, m = call([{"role": "system", "content": PLAN_SYS},
                        {"role": "user", "content": f"ROADMAP ITEM:\n{line[:2500]}\n\nREPO FILES:\n" + "\n".join(files)[:9000]}])
        if not text:
            print("plan: no free model answered")
            break
        spec = A.parse_json(text) or {}
        bad = B.spec_problems(spec, pol)
        print(f"plan {aid} by {m}: {'ok: ' + spec['title'][:90] if not bad else 'skipped: ' + '; '.join(bad)[:200]}")
        if bad:
            data.setdefault("skipped", []).append(aid)
            continue
        data["tasks"].append({"id": f"T-{aid}-{dt.date.today():%m%d}", "item": aid, "world": world, "priority": "P2", "source": f"ROADMAP {aid}, planned by {m}",
                              **{k: spec.get(k) for k in ("title", "why", "change", "files", "new_files", "read", "check")}})
        added += 1
    if not dry_run:
        A.save(B.SPECS, data)
        runner.save_usage("autoship")
    print(f"plan: {added} new")
    return 0


def merge(mine_path):
    """Adds the tasks this run planned to main's list; what others added there in the meantime stays."""
    data, mine = B.load(B.SPECS, {"tasks": []}), B.load(mine_path, {"tasks": []})
    have = {t["id"] for t in data["tasks"]}
    data["tasks"] += [t for t in mine["tasks"] if t["id"] not in have]
    data["skipped"] = sorted(set(data.get("skipped", [])) | set(mine.get("skipped", [])))
    A.save(B.SPECS, data)


if __name__ == "__main__":
    if sys.argv[1:2] == ["merge"]:
        sys.exit(merge(sys.argv[2]))
    sys.exit(plan(dict(os.environ), "--dry-run" in sys.argv))
