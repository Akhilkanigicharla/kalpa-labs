"""Written jobs (31 Dec 2026, after the "Company Brain" reel Akhil sent: 36 jobs written down, not loose requests).

A recipe is one repeat job in recipes/<id>.json: when it runs, the files it reads, numbered steps, one finished
example, the check its answer must pass in code, where the result goes and what waits for Akhil's yes.
to_task() turns a recipe into a queue task; check() is the code check, which no judge can overrule."""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "recipes")
NEED = ("id", "title", "trigger", "world", "role", "checker", "kind", "read", "steps", "example", "check", "output_to", "needs_yes")
FILE = re.compile(r"[\w-]+(?:/[\w.-]+)+\.\w{2,5}\b")


def load_all(folder=DIR):
    """Every recipe by id. A recipe missing a field is skipped with a printed reason, never half-run."""
    out = {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else ():
        if not name.endswith(".json"):
            continue
        try:
            r = json.load(open(os.path.join(folder, name), encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"recipe {name}: unreadable ({type(e).__name__})")
            continue
        missing = [k for k in NEED if not r.get(k)]
        if missing:
            print(f"recipe {name}: missing {', '.join(missing)}")
            continue
        out[r["id"]] = r
    return out


def to_task(r, now=None, suffix=""):
    """The queue task for one run of a recipe. suffix (a date) keeps each run its own task."""
    now = now or datetime.now(timezone.utc)
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(r["steps"], 1))
    rules = "; ".join(describe(r["check"]))
    return {
        "id": r["id"] + (f"-{suffix}" if suffix else ""),
        "world": r["world"], "priority": "P1", "owner": r["role"], "role": r["role"], "checker": r["checker"],
        "kind": r["kind"], "status": "todo", "created": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": r["title"], "read": list(r["read"]), "recipe": r["id"], "check": r["check"],
        "details": (f"Written job {r['id']}. Read only the files given; every fact names the file path it comes from (a fact from the "
                    f"company facts is written as 00-hq/agents/company-facts.md).\n"
                    f"Steps:\n{steps}\n\nFinished example (the shape to follow, not facts to copy):\n{r['example']}\n\n"
                    f"The answer must pass: {rules}.\nWhere it goes: {r['output_to']}.\n"
                    f"Waits for Akhil's yes: {r['needs_yes']}. Draft it; never send, post, pay or change a live page."),
        "proof": "Passes the written job's check; each row or step names the file it comes from.",
    }


def describe(c):
    out = []
    if c.get("table_rows_min"):
        out.append(f"a table with at least {c['table_rows_min']} rows")
    if c.get("numbered_steps_min"):
        out.append(f"at least {c['numbered_steps_min']} numbered steps")
    if c.get("every_row_names_a_file"):
        out.append("every row or step names a file")
    for w in c.get("mentions", ()):
        out.append(f'says "{w}"')
    return out


def rows(text):
    """Table body rows (not the header or the |---| line) and numbered steps."""
    lines = [l.strip() for l in str(text).splitlines()]
    table = [l for l in lines if l.startswith("|") and l.count("|") >= 3 and not re.fullmatch(r"[|\s:-]+", l)]
    return table[1:] if table else [], [l for l in lines if re.match(r"\d{1,2}[.)]\s+\S", l)]


def check(draft, c, read=()):
    """"" when the answer meets the written job's check, else the reason. Plain code; a judge cannot pass it.
    A row names its file by path or by the file's own name. "COMPANY FACTS" is not accepted: the leak check
    cuts our prompt's labels from drafts, so the job tells the model to write 00-hq/agents/company-facts.md."""
    if not c:
        return ""
    text = str(draft or "")
    table, steps = rows(text)
    if c.get("table_rows_min") and len(table) < c["table_rows_min"]:
        return f"the written job needs a table with at least {c['table_rows_min']} rows; the answer has {len(table)}"
    if c.get("numbered_steps_min") and len(steps) < c["numbered_steps_min"]:
        return f"the written job needs at least {c['numbered_steps_min']} numbered steps; the answer has {len(steps)}"
    if c.get("every_row_names_a_file"):
        items = table or steps
        names = [n.lower() for f in read or () for n in (f, os.path.basename(f))]
        bare = [i for i in items if not FILE.search(i) and not any(n in i.lower() for n in names)]
        if not items or bare:
            return f"{len(bare) or 'all'} rows or steps name no file: give the file each one comes from"
    gone = [w for w in c.get("mentions", ()) if w.lower() not in text.lower()]
    if gone:
        return "the answer leaves out " + ", ".join(f'"{w}"' for w in gone)
    return ""


def due(r, queue, now):
    """True when the recipe should get a new task today: none open for it, and its last one is old enough."""
    mine = [t for t in queue if t.get("recipe") == r["id"]]
    if any(t.get("status") in ("todo", "review") for t in mine):
        return False
    last = max((t.get("created", "") for t in mine), default="")
    gap = {"day": 1, "week": 7, "once": 10**6}.get(r.get("every", "week"), 7)
    if not last:
        return True
    then = datetime.strptime(last[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return (now - then).days >= gap


def feed(queue_path, now=None, folder=DIR, root=os.path.dirname(os.path.dirname(HERE))):
    """Add today's due written jobs to their own queue, money jobs first. A recipe with "code" runs that script instead
    of a model and writes its table to 00-hq/knowledge/<id>-<date>.md. Returns the ids added or run."""
    now = now or datetime.now(timezone.utc)
    queue = json.load(open(queue_path, encoding="utf-8")) if os.path.exists(queue_path) else []
    done = []
    for r in sorted(load_all(folder).values(), key=lambda r: (-int(r.get("money", 0)), r["id"])):
        if not due(r, queue, now):
            continue
        t = to_task(r, now, now.strftime("%Y%m%d"))
        if r.get("code"):
            out = subprocess.run([sys.executable, os.path.join(root, r["code"])], capture_output=True, text=True, timeout=300)
            path = f"00-hq/knowledge/{t['id']}.md"
            with open(os.path.join(root, path), "w", encoding="utf-8") as f:
                f.write(f"# {t['id']} · {r['title']}\n\n_Plain code ({r['code']}), no model · {t['created']}_\n\n{out.stdout}")
            t.update(status="review" if out.returncode == 0 else "rejected", output=path,
                     vigil_notes="" if out.returncode == 0 else f"the script failed: {out.stderr[-200:]}")
        queue.append(t)
        done.append(t["id"])
    with open(queue_path, "w", encoding="utf-8") as f:
        json.dump(queue, f, indent=1, ensure_ascii=False)
        f.write("\n")
    return done


if __name__ == "__main__" and "--feed" in sys.argv:
    print("written jobs added or run:", feed(os.path.join(os.path.dirname(os.path.dirname(HERE)), "00-hq/tasks/recipes.json")) or "none due")
