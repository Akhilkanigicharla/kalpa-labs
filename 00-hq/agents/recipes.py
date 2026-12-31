"""Written jobs (31 Dec 2026, after the "Company Brain" reel Akhil sent: 36 jobs written down, not loose requests).

A recipe is one repeat job in recipes/<id>.json: when it runs, the files it reads, numbered steps, one finished
example, the check its answer must pass in code, where the result goes and what waits for Akhil's yes.
to_task() turns a recipe into a queue task; check() is the code check, which no judge can overrule."""
import json
import os
import re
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
