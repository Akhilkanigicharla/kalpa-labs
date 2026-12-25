"""Collects the facts one product's checks need: its files, what the syntax-tree readers and the free linters say. Reads only;
runs none of the product's code. Tools: typescript and jscpd and oxlint (npm, folder in CODE155_TOOLS), ruff (PATH)."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from functools import cached_property
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = Path(os.environ.get("CODE155_TOOLS", HERE / "tools"))
JS, PY = (".js", ".mjs", ".cjs", ".ts", ".tsx"), (".py",)
NOT_OURS = re.compile(r"(^|/)(node_modules|vendor|dist|_dist|fonts|research|screens|\.output|archive|fixtures|__pycache__|kui)/|\.min\.|\.(d|gen)\.ts$|(^|/)(tap|motion|theme)\.js$")
TESTS = re.compile(r"(^|/)(tests?|e2e|__tests__|qa|attacks|security)/|\.(test|spec|e2e|browser)\.\w+$|(^|/)test_\w+\.py$|_test\.py$|conftest\.py$|(^|/)(test\.m?js|_?fake\w*(-\w+)?\.m?js)$")
WORKSHOP = re.compile(r"(^|/)(tools|scripts|dev|examples?|design|docs|shots\.py)(/|$)")
NAMED = ("00-hq/site/netlify/functions/", "00-hq/site/tests/")  # here a prefix is the start of a file name, not a folder
WAIVED = re.compile(r"(eng-check|eng-audit|code155):\s*ok\s+\S{3,}", re.I)


def load_eng_check():
    """The company's older checker; its line rules are reused, not written twice."""
    spec = importlib.util.spec_from_file_location("eng_check", HERE.parents[1] / "tools" / "eng_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ENG = load_eng_check()


def run(cmd, cwd=None, stdin=None, timeout=240):
    return subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout)


class Facts:
    """Everything the checks may ask about one product in one checkout."""

    def __init__(self, product, root):
        self.p, self.root = product, Path(root)
        self.tracked = run(["git", "-C", str(root), "ls-files", "-z"]).stdout.split("\0")

    def under(self, prefixes):
        """Tracked files whose path starts with one of the prefixes (a folder, a file, or the start of a file name)."""
        starts = lambda x: x if x.endswith(("-", "/")) or "/" in x and x.startswith(NAMED) and "/_" not in x else x + "/"
        return [f for f in self.tracked if f and any(f == x or f.startswith(starts(x)) for x in prefixes)]

    def made(self, f):
        """A file a build tool wrote (a few very long lines); its source is checked instead."""
        if Path(f).suffix not in JS:
            return False
        t = self.text(f)
        return len(t) > 20000 and len(t) / (t.count("\n") + 1) > 400

    @cached_property
    def shipped(self):
        """What a customer gets: no tests, no workshop files, no packages of others."""
        return [f for f in self.under(self.p["src"]) if not NOT_OURS.search(f) and not TESTS.search(f) and not WORKSHOP.search(f) and f not in self.server and not self.made(f)]

    @cached_property
    def server(self):
        return [f for f in self.under(self.p["server"]) if not NOT_OURS.search(f) and not TESTS.search(f) and not WORKSHOP.search(f)]

    @cached_property
    def tests(self):
        return [f for f in self.under(self.p["tests"]) if TESTS.search(f) and not NOT_OURS.search(f) and Path(f).suffix in JS + PY]

    @cached_property
    def everything(self):
        return self.under([self.p["home"]] + self.p["src"] + self.p["server"])

    @cached_property
    def code(self):
        return [f for f in dict.fromkeys(self.shipped + self.server) if Path(f).suffix in JS + PY]

    def text(self, f):
        try:
            return (self.root / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    @cached_property
    def pages(self):
        return [f for f in self.shipped if f.endswith((".html", ".astro"))]

    @cached_property
    def conf(self):
        return "\n".join(self.text(c) for c in self.p.get("conf", []))

    def grep(self, pattern, files, flags=0, note=None, skip_comments=True):
        """[[file, line, note]] for every line that matches, except waived lines and comments."""
        rx, out = re.compile(pattern, flags), []
        for f in files:
            for n, ln in enumerate(self.text(f).splitlines(), 1):
                if skip_comments and ln.strip().startswith(("//", "#", "*", "/*", "<!--")) or WAIVED.search(ln):
                    continue
                m = rx.search(ln)
                if m:
                    out.append([f, n, note or ln.strip()[:120]])
        return out

    @cached_property
    def tree(self):
        """Findings of the JavaScript/TypeScript reader."""
        files = [{"path": f, "server": f in self.server} for f in self.code if f.endswith(JS)]
        r = run(["node", str(HERE / "jsread.mjs")], stdin=json.dumps({"root": str(self.root), "files": files}))
        if r.returncode:
            raise RuntimeError("jsread.mjs: " + r.stderr[-400:])
        return json.loads(r.stdout)

    @cached_property
    def test_tree(self):
        files = [{"path": f, "server": False} for f in self.tests if f.endswith(JS)]
        return json.loads(run(["node", str(HERE / "jsread.mjs")], stdin=json.dumps({"root": str(self.root), "files": files})).stdout or '{"hits":{},"stats":{}}')

    def js(self, key):
        return self.tree["hits"].get(key, [])

    @cached_property
    def ruff(self):
        files = [f for f in self.code if f.endswith(PY)]
        if not files:
            return []
        want = "S110,S112,S113,S307,S324,S602,S605,S608,F401,F811,F841,ERA001,C901,PLR0913,RUF006,E722"
        r = run(["ruff", "check", "--isolated", "--no-cache", "--exit-zero", "--output-format=json", f"--select={want}", "--config=lint.mccabe.max-complexity=15", *files], cwd=self.root)
        rows = json.loads(r.stdout or "[]")
        return [(x["code"], str(Path(x["filename"]).relative_to(self.root.resolve())), x["location"]["row"], x["message"]) for x in rows
                if not WAIVED.search((self.text(str(Path(x["filename"]).relative_to(self.root.resolve()))).splitlines() or [""])[x["location"]["row"] - 1])]

    def py(self, *codes):
        return [[f, n, msg[:120]] for c, f, n, msg in self.ruff if c in codes]

    @cached_property
    def oxlint(self):
        files = [f for f in self.code if f.endswith(JS)]
        if not files:
            return []
        rules = ["no-unused-vars", "no-eval", "no-debugger", "no-self-compare", "no-dupe-keys", "no-unreachable", "import/no-cycle", "no-cond-assign", "no-constant-condition"]
        r = run([str(TOOLS / "node_modules/.bin/oxlint"), "-A", "all", *sum([["-D", x] for x in rules], []), "--import-plugin", "--format=json", *files], cwd=self.root)
        try:
            rows = json.loads(r.stdout)["diagnostics"]
        except (ValueError, KeyError):
            raise RuntimeError("oxlint gave no answer: " + (r.stderr or r.stdout)[-300:]) from None
        out = [(re.sub(r".*\((.*)\)", r"\1", x.get("code") or ""), x["filename"], x["labels"][0]["span"]["line"] if x.get("labels") else 1, x["message"]) for x in rows]
        return [r for r in out if not re.match(r"Catch parameter|Parameter", r[3])]  # an unused input is a habit, not a fault

    def ox(self, *rules):
        return [[f, n, msg[:120]] for c, f, n, msg in self.oxlint if c in rules]

    @cached_property
    def copies(self):
        """(share of copied lines in %, [[file, line, note]]) from jscpd, blocks of 12 lines or more."""
        with tempfile.TemporaryDirectory(prefix="code155-") as tmp:
            for f in self.code:
                to = Path(tmp, "src", f)
                to.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(self.root / f, to)
            run([str(TOOLS / "node_modules/.bin/jscpd"), "src", "--min-lines", "12", "--min-tokens", "70", "--reporters", "json", "--output", "out", "--silent"], cwd=tmp)
            out = Path(tmp, "out", "jscpd-report.json")
            if not out.exists():
                return 0.0, []
            d = json.loads(out.read_text(encoding="utf-8"))
        cut = lambda name: re.sub(r"^.*?src/", "", name, count=1)
        rows = [[cut(x["firstFile"]["name"]), x["firstFile"]["start"], f"{x['lines']} lines also in {cut(x['secondFile']['name'])}:{x['secondFile']['start']}"] for x in d["duplicates"]]
        return d["statistics"]["total"]["percentage"], sorted(rows, key=lambda r: -int(r[2].split()[0]))

    def eng(self, rules, files, server):
        """Line rules of eng_check.py by name, on these files."""
        table = {".py": ENG.INJ_PY + ENG.PENTEST_PY, "js": ENG.WEB + ENG.INJ + ENG.PENTEST}
        out = []
        for f in files:
            path = self.root / f
            if path.suffix not in JS + PY or not path.is_file():
                continue
            hits = ENG.web_hits(path, server, table[".py" if path.suffix == ".py" else "js"]) + ENG.login_hits(path, server) + (ENG.pentest_file_hits(path) if server else [])
            out += [[f, n, r] for r, n in hits if r in rules]
        return out


if __name__ == "__main__":
    prods = {p["id"]: p for p in json.loads((HERE / "products.json").read_text(encoding="utf-8"))["products"]}
    x = Facts(prods[sys.argv[1]], sys.argv[2])
    print(len(x.shipped), "shipped", len(x.server), "server", len(x.code), "code", len(x.tests), "tests", x.copies[0], "% copied")
    print({k: len(v) for k, v in x.tree["hits"].items()}, len(x.ruff), "ruff", len(x.oxlint), "oxlint")
