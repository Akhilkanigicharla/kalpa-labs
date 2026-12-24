"""Acceptance test neither engine sees, for T-A113-fixlist: written from the task's text by a person."""
import importlib.util, json, subprocess, sys, tempfile

spec = importlib.util.spec_from_file_location("m", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
I = lambda text, stars=None, source="review": {"source": source, "text": text, "stars": stars, "at": "2026-12-20"}
got = []


def check(name, fn):
    try:
        got.append(bool(fn()))
    except Exception as e:  # noqa: BLE001 - any crash is a failed check
        got.append(False)
        name += f" ({type(e).__name__}: {str(e)[:80]})"
    print("pass" if got[-1] else "FAIL", name)


topic = lambda text: m.group([I(text)])[0]["topic"]
check("topics", lambda: [topic(t) for t in ("My tabs disappeared", "Backup failed", "It is so SLOW", "How do I use it", "Please add dark mode", "Nice")]
      == ["lost tabs", "sync or backup", "slow", "confusing", "wish", "other"])
check("first match wins", lambda: topic("lost my backup, very slow") == "lost tabs")
check("order by count, then lowest stars, none last, then name", lambda: [g["topic"] for g in m.group(
    [I("slow", 4), I("slow", 5), I("lost", 5), I("backup", 1), I("wish", None), I("difficult", None)])]
    == ["slow", "sync or backup", "lost tabs", "confusing", "wish"])
check("average to 1 decimal, None without stars", lambda: [m.group([I("slow", 1), I("slow", 2), I("slow", 2), I("slow")])[0]["avg_stars"],
                                                         m.group([I("slow")])[0]["avg_stars"]] == [1.7, None])
check("3 examples, 140 characters, one line", lambda: (lambda e: len(e) == 3 and all(len(x) <= 140 and "\n" not in x for x in e))(
    m.group([I("slow\nline " + "x" * 300) for _ in range(5)])[0]["examples"]))
check("e-mail and long numbers hidden", lambda: (lambda e: "[hidden]" in e and "asha@" not in e and "9876543" not in e)(
    m.group([I("slow, write asha@example.com or 9876543210")])[0]["examples"][0]))
check("short numbers stay", lambda: "123456" in m.group([I("slow since version 123456")])[0]["examples"][0])
check("bad items skipped", lambda: m.group([I(""), I(None), I("slow")])[0]["count"] == 1 and len(m.group([I(""), I(None), I("slow")])) == 1)
check("markdown heading and empty line", lambda: m.to_markdown([], "2026-W52").startswith("# Fix list, week 2026-W52")
      and "No feedback this week." in m.to_markdown([], "2026-W52"))
check("one line per group", lambda: sum("slow" in x or "wish" in x for x in m.to_markdown(m.group([I("slow"), I("wish")]), "w").splitlines()) == 2)
f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
json.dump([I("slow", 2)], f), f.close()
run = lambda path: subprocess.run([sys.executable, sys.argv[1], path, "2026-W52"], capture_output=True, text=True)
check("command line", lambda: run(f.name).returncode == 0 and "2026-W52" in run(f.name).stdout)
check("missing file: clear message, exit 1", lambda: run("/nope.json").returncode == 1 and "Traceback" not in run("/nope.json").stderr
      and (run("/nope.json").stderr + run("/nope.json").stdout).strip() != "")
print(f"HIDDEN {sum(got)}/{len(got)}")
