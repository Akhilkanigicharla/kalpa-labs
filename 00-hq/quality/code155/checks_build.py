"""The other measured checks: half-built parts, habits of AI-written code, customers' real lives, money, data and shipping."""
import json
import re
from pathlib import Path

from checks_safe import Look, Na, check
from checks_pages import legal
from facts import run

BIG_LINES, COPIED = 300, 3.0


@check(23)
def half_built(x):
    return x.grep(r"\b(TODO|FIXME|XXX|HACK)\b(?!-)|not implemented|coming soon", x.code + x.pages, note=None, skip_comments=False) + x.js("empty-handler")


@check(24)
def silent(x):
    return x.js("silent-catch") + x.py("S110", "S112", "E722")


@check(25)
def waits_for_ever(x):
    urlopen = x.grep(r"urlopen\((?!.*timeout)", [f for f in x.code if f.endswith(".py")], note="urlopen with no timeout")
    return x.js("no-timeout") + x.py("S113") + urlopen


@check(26)
def unchecked(x):
    return x.js("unchecked-reply")


@check(28)
def real_names(x):
    return x.grep(r"(?i)^(?=.*name).*\[(?:a-z|A-Z){1,2}(?: |\\s)*\][+*{]", x.code, note="only a to z may be in a name")


@check(29)
def one_email(x):
    asks = [f for f in x.code if re.search(r"(?i)\bemail\b", x.text(f)) and re.search(r"email=eq\.|\.eq\(\s*['\"]email|WHERE\s+email\s*=|[=!]==\s*\w*\.?email\b", x.text(f), re.I)]
    out = [[f, 1, "an email is compared as typed, not in lower case"] for f in asks if not re.search(r"toLowerCase\(\)|\.lower\(\)|lower\(", x.text(f))]
    return out + x.grep(r"(?i)privaterelay|\\\.\[a-z\]\{2,[34]\}\$|\\\.\[A-Za-z\]\{2,[34]\}\$", x.code, note="long or relay addresses are refused")


@check(30)
def iphone_photos(x):
    inputs = [[f, x.text(f)[:m.start()].count("\n") + 1, m[0][:110]] for f in x.pages for m in re.finditer(r"<input[^>]+type=\"?file[^>]*>", x.text(f)) if "image" in m[0]]
    shut = [i for i in inputs if "image/*" not in i[2] and "hei" not in i[2].lower()]
    if not inputs:
        return Na("takes no photos")
    return shut + ([] if any(re.search(r"(?i)hei[cf]", x.text(f)) for f in x.code) else [[inputs[0][0], inputs[0][1], "an iPhone photo (HEIC) gets no message of its own"]])


@check(31)
def wrong_day(x):
    from facts import ENG
    naive = [[f, n, "a time without its zone"] for f in x.code if f.endswith(".py") for n, r in [(n, r) for r, n in ENG.py_safety_hits(x.root / f)] if r == "NAIVE-DATETIME"]
    return x.js("utc-today") + naive


def packages(x):
    """[(package.json path, declared names, folder)]"""
    return [(p, json.loads(x.text(p) or "{}"), str(Path(p).parent)) for p in x.p.get("pkg", [])]


@check(35)
def real_packages(x):
    out, folders = [], sorted((str(Path(f).parent) for f in x.tracked if f.endswith("package.json")), key=len, reverse=True)
    for path, d, folder in packages(x):
        has = {**d.get("dependencies", {}), **d.get("devDependencies", {})}
        if has and not any(f in x.tracked for f in (f"{folder}/package-lock.json", f"{folder}/pnpm-lock.yaml")):
            out.append([path, 1, "no lock file, so the version can change by itself"])
        known = set(has) | set(d.get("peerDependencies", {})) | {"wxt", "node", d.get("name")}
        for f in x.code:
            if next((d for d in folders if f.startswith(d + "/")), None) == folder:
                for spec in x.tree["stats"]["imports"].get(f, []):
                    name = "/".join(spec.split("/")[:2 if spec.startswith("@") else 1])
                    if not spec.startswith((".", "node:", "/", "#", "@/", "~", "http")) and name not in known and name not in NODE and not name.startswith("virtual"):
                        out.append([f, 1, f"uses {name}, which is in no package list"])
    return out


NODE = set("assert buffer child_process cluster crypto dns events fs http https net os path perf_hooks process querystring readline stream string_decoder timers tls url util v8 vm worker_threads zlib".split())


@check(36)
def unused_packages(x):
    out = []
    for path, d, folder in packages(x):
        words = "\n".join(x.text(f) for f in x.under([folder]) if not re.search(r"package(-lock)?\.json$|\.(md|txt|csv)$", f) and Path(f).suffix in (".js", ".mjs", ".cjs", ".ts", ".tsx", ".html", ".css", ".json", ".py", ".sh"))
        used = {n for n in {**d.get("dependencies", {}), **d.get("devDependencies", {})} if n in words or n == "typescript" and "tsc" in json.dumps(d)}
        scripts = json.dumps(d.get("scripts", {})) + "".join(x.text(f) for f in x.tracked if f.startswith(folder) and re.search(r"\.config\.\w+$|biome\.json$|tsconfig\.json$", f)) + "".join(x.text(f) for f in x.tracked if f.startswith(".github/workflows/"))
        out += [[path, 1, f"{n} is not used by any file"] for n in d.get("dependencies", {}) if n not in used and n not in scripts]
        out += [[path, 1, f"{n} is not used by any file"] for n in d.get("devDependencies", {}) if n not in used and n.split("/")[-1] not in scripts and not n.startswith("@types")]
    return out


@check(37)
def known_holes(x):
    out = []
    for path, d, folder in packages(x):
        if f"{folder}/package-lock.json" in x.tracked and (d.get("dependencies") or d.get("devDependencies")):
            r = run(["npm", "audit", "--omit=dev", "--audit-level=high", "--json"], cwd=x.root / folder)
            try:
                bad = json.loads(r.stdout)["vulnerabilities"]
            except (ValueError, KeyError):
                return Look([[path, 1, "npm gave no answer"]])
            out += [[path, 1, f"{n}: {v['severity']} hole"] for n, v in bad.items() if v["severity"] in ("high", "critical")]
    return out


@check(38)
def copied(x):
    share, rows = x.copies
    return [[r[0], r[1], r[2] + f" (in all {share:.1f}% of the code)"] for r in rows[:8]] if share > COPIED else []


@check(39)
def dead(x):
    lost = []
    everything = "\n".join(x.text(f) for f in x.everything if f.endswith((".js", ".mjs", ".ts", ".tsx", ".html", ".json", ".toml", ".py", ".webmanifest", ".css")))
    for f in x.shipped:
        if f.endswith((".js", ".mjs", ".ts")) and "entrypoints/" not in f and not re.search(rf"[/'\"]{re.escape(Path(f).stem)}(\.\w+)?[\"'?]", everything) and f"{Path(f).name}" not in everything:
            lost.append([f, 1, "no file uses this one"])
    names = lambda h: (re.findall(r"'(\w+)'", h[2]) or ["-"])[0]
    elsewhere = lambda h: any(re.search(rf"\b{names(h)}\b", x.text(f)) for f in x.shipped if f != h[0] and f.endswith((".js", ".html")))
    unused = [h for h in x.ox("no-unused-vars", "eslint(no-unused-vars)", "no-unreachable", "eslint(no-unreachable)") if not (h[2].startswith("Variable") and elsewhere(h))]
    return unused + x.py("F401", "F811", "F841") + lost


@check(40)
def old_code(x):
    return x.js("old-code") + x.py("ERA001")


@check(41)
def giant(x):
    return [[f, 1, f"{n} lines"] for f in x.code for n in [x.text(f).count("\n") + 1] if n > BIG_LINES + 1 and "/locales/" not in f]


@check(42)
def filler(x):
    rx = r"(?i)(//|#|\*)\s*(this (function|method|class|component|file|code) (will |is used to |simply |basically )?(get|set|handle|return|create|render|check|update|call)s?\b|(updated|changed|fixed|added|modified) (to|by|as per|per your)\b|(get|set|return|increment|loop through|iterate over|initialize|define|declare|import) (the |a |an |all )?\w+\s*$|as requested|here('s| is) the|step \d+:)"
    return x.grep(rx, x.code, skip_comments=False)


@check(48)
def sunny(x):
    names = [m[2] for f in x.tests for m in re.finditer(r"\b(?:test|it)\(\s*(['\"`])(.+?)\1|", x.text(f)) if m[2]] + [m[1].replace("_", " ") for f in x.tests if f.endswith(".py") for m in re.finditer(r"def test_(\w+)", x.text(f))]
    names += [m[2] for f in x.tests for m in re.finditer(r"\b(?:ok|eq|check|assert\w*)\([^\n]*?,\s*(['\"`])([^'\"`\n]{8,})\1\s*\)", x.text(f)) if f.endswith("js")] if len(names) < 10 else []
    if not names:
        return [[x.p["home"], 1, "no tests"]]
    bad = [n for n in names if re.search(r"(?i)refus|reject|fail|wrong|bad|empty|late|twice|repeat|again|offline|invalid|missing|expire|too |error|broken|damaged|corrupt|cancel|\bno\b|\bnot\b|never|without|unknown|forged|only|limit|429|40\d|old|odd|zero|huge|long|hostile|attack|retry|down|slow|double|block|deny|denied|closed|lost|stale|safe|escap", n)]
    share = 100 * len(bad) / len(names)
    return [[x.p["home"], 1, f"{len(bad)} of {len(names)} tests name a bad day ({share:.0f}%, want 25% or more)"]] if share < 25 else []


@check(77)
def fractions(x):
    hits = x.grep(r"(?i)\b(price|amount|total|paid|fee|cost|refund)\w*\s*(\*|\+|-|/)=?\s*\d*\.\d+|parseFloat\([^)]*(price|amount|total|paid)", x.code)
    return Look(hits) if hits else []


@check(80)
def grows_at_checkout(x):
    return legal(x, {10})


@check(82)
def no_way_back(x):
    sql = [f for f in x.under(x.p.get("sql", [])) if f.endswith(".sql") and "test" not in f and "seed" not in f]
    out = x.grep(r"(?i)^\s*create\s+(unlogged\s+)?table\s+(?!if not exists)", sql, note="fails when it is run a second time")
    return (out + x.grep(r"(?i)^\s*drop\s+(table|column)(?!\s+if exists)", sql)) if sql else [[x.p["home"], 1, "the database is not described by any file in git"]]


@check(84)
def slow_lookups(x):
    sql = "\n".join(x.text(f) for f in x.under(x.p.get("sql", [])) if f.endswith(".sql") and "test" not in f)
    indexed = " ".join(re.findall(r"(?is)create\s+(?:unique\s+)?index.*?;", sql)) + " ".join(re.findall(r"(?i)(?:primary key|unique)\s*\([^)]*\)", sql))
    keys = re.findall(r"(?im)^\s*(\w+)\s+\w+[^,\n]*\breferences\s+", sql)
    return [[x.p["sql"][0], 1, f"{k} points to another table and has no index"] for k in sorted(set(keys)) if not re.search(rf"\b{k}\b", indexed) and not re.search(rf"(?im)^\s*{k}\s+[^,\n]*(primary key|unique)", sql)]


@check(85)
def everything_at_once(x):
    from facts import ENG
    sql = x.grep(r"(?i)\bselect\b(?!.*\b(limit|count\(|where\s+(\w+\.)?(id|code|token|account_id|slug)\s*=)).*\bfrom\b.*[`'\"]\s*\)\.?.*\.all\(", x.server, note="reads every row, with no top limit")
    return [[f, 1, b] for f in x.code for b in ENG.unpaged(x.root / f)] + sql


@check(86)
def database_lines(x):
    return x.grep(r"(require\(|from )\s*['\"](pg|mysql2?|postgres)['\"]|psycopg", x.server, note="its own line to the database")


@check(91)
def outside_scripts(x):
    out = [[f, x.text(f)[:m.start()].count("\n") + 1, f"{m[1]} is loaded from outside{'' if 'integrity' in m[0] else ', not fixed to one version'}"] for f in x.pages for m in re.finditer(r"<(?:script|link)[^>]+(?:src|href)=\"(https?://(?!kalpalabs|kalpa-)[^\"]+)\"[^>]*>", x.text(f)) if re.search(r"<script|stylesheet", m[0])]
    return out


@check(93)
def all_down(x):
    calls = [f for f in x.shipped if f.endswith((".js", ".mjs", ".ts")) and re.search(r"\bfetch\(", x.text(f))]
    out = [[f, 1, "calls a service and nothing catches a failure"] for f in calls if not re.search(r"\.catch\(|catch\s*[({]", x.text(f))]
    from facts import ENG
    ai = [f for f in x.server if ENG.LLM.search(x.text(f)) and not re.search(r"(?i)fallback|MODELS|models\.json|next model|for \(const (m|model) of|for \w+ in", x.text(f))]
    return out + [[f, 1, "asks one AI model and has no second way"] for f in ai]


@check(95)
def memory(x):
    return x.js("grows")


@check(97)
def forgotten(x):
    lost = x.js("lost-promise") + x.py("RUF006")
    return Look(lost) if lost else []


@check(101)
def old_files(x):
    workers = [f for f in x.shipped if re.search(r"(^|/)(sw|owner-sw)\.js$", f)]
    out = [[f, 1, "the offline copy has no version, so an update may never reach the phone"] for f in workers if not re.search(r"(?i)(cache|version|ver|name)\w*\s*=\s*(\w+\s*\+\s*)?[`'\"][^`'\"]*(v?\d|\$\{|__)", x.text(f))]
    return out


@check(102)
def telling_logs(x):
    kept = []
    for f in x.server:
        for n, ln in enumerate(x.text(f).splitlines(), 1):
            m = re.search(r"(console\.\w+|\blog(ger)?\.\w+|\bprint)\((.*)", ln)
            words = re.split(r"\);|\s//\s", m[3])[0] if m else ""
            values = re.sub(r"\"[^\"]*\"|'[^']*'", "", words)  # the words of the message itself are fine; its values are looked at
            if re.search(r"\b(email|phone|mobile|address|password|token|api_?key|(message|msg)\.text|customer\.name)\b(?!\s*\?)", values, re.I) and not re.search(r"\.length|mask|redact|hash|scrub", values):
                kept.append([f, n, ln.strip()[:120]])
    return x.eng({"LOG-SECRET"}, x.server, True) + (Look(kept) if kept else [])


@check(106)
def tests_nobody_runs(x):
    ci = "\n".join(x.text(f) for f in x.tracked if f.startswith(".github/workflows/") or f.endswith(("test-all.sh", "package.json", "build.sh", "vitest.config.ts")))
    if not x.tests:
        return [[x.p["home"], 1, "no tests"]]
    out = []
    for f in x.tests:
        name, folder = Path(f).name, str(Path(f).parent)
        helper = not re.search(r"(^test_|\.test\.|\.e2e\.|\.browser\.|_test\.|\.spec\.|^test\.)", name)
        whole = re.search(r"(pytest[^\n]*|--test[^\n]*|vitest run)", ci) and (re.search(rf"--test\s+[^\n]*{re.escape(Path(folder).name)}/\*", ci) and folder.startswith(x.p["home"]) or f.endswith(".ts") and "vitest run" in ci or re.search(rf"pytest[^\n]*({re.escape(folder)}|{re.escape(Path(folder).name)}/)(\s|$|/)", ci))
        if not helper and name not in ci and not re.search(rf"\b{re.escape(Path(f).stem)}\b", ci) and not whole:
            out.append([f, 1, "no automatic run ever starts this test"])
    return out


@check(108)
def way_back(x):
    t = x.text("00-hq/launch/ROLLBACK.md")
    names = [x.p["name"].split(" and ")[0]] + ([x.p["home"].split("/")[-1]] if x.p["id"] != "site" else ["Company site"])
    return [] if any(re.search(rf"(?i)\b{re.escape(n)}\b", t) for n in names) else [["00-hq/launch/ROLLBACK.md", 1, f"{x.p['name']} has no steps to go back"]]


@check(109)
def version(x):
    out = [[p, 1, "no version number"] for p, d, _ in packages(x) if not d.get("version")]
    told = [f for f in x.tracked if f.startswith(x.p["home"]) and re.search(r"(?i)change.?log|release|whats?-?new", Path(f).name)]
    return out if told or any(re.search(r"(?i)what('s| is) new", x.text(f)) for f in x.shipped if f.endswith((".html", ".ts", ".js"))) else out + [[x.p["home"], 1, "nothing tells a customer what changed in a version"]]


@check(110)
def settings_in_files(x):
    has = [f for f in x.tracked if (f.startswith(x.p["home"]) or f in x.p.get("conf", [])) and re.search(r"(netlify|wrangler)\.toml$|Dockerfile$", f)]
    return [] if has or any(f.startswith("00-hq/site/netlify") for f in x.server) else [[x.p["home"], 1, "no file describes its server settings"]]
