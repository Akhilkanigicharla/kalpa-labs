"""The measured half of "a skilled human developer": size, paths, order, tests that hold, a README that works."""
import re
from pathlib import Path

from checks_safe import Look, check
from facts import JS

LONG_LINE, LONG_SHARE = 160, 2.0


def rate(hits, many, per, what):
    """A few slips are human: a miss only when more than `per` in 100 functions break the rule. The worst places are named either way."""
    share = 100 * len(hits) / max(1, many)
    return [[h[0], h[1], f"{h[2]} ({len(hits)} of {many} {what})"] for h in sorted(hits, key=lambda h: -int((re.findall(r"\d+", h[2]) or [0])[0]))] if share > per else []


def functions(x):
    return x.tree["stats"]["functions"] + sum(len(re.findall(r"^\s*(async )?def ", x.text(f), re.M)) for f in x.code if f.endswith(".py"))


@check(118)
def short(x):
    long_py = []
    for f in x.code:
        if f.endswith(".py"):
            lines = x.text(f).splitlines()
            starts = [(n, m[1], m[2]) for n, ln in enumerate(lines) for m in [re.match(r"(\s*)(?:async )?def (\w+)", ln)] if m]
            for n, pad, name in starts:
                end = next((k for k in range(n + 1, len(lines)) if lines[k].strip() and len(lines[k]) - len(lines[k].lstrip()) <= len(pad) and not lines[k].lstrip().startswith((")", "#"))), len(lines))
                if end - n > 60:
                    long_py.append([f, n + 1, f"{name}: {end - n} lines"])
    return x.js("long-function") + long_py


@check(119)
def paths(x):
    return rate(x.js("many-paths") + [[f, n, re.sub(r".*`(\w+)` is too complex \((\d+).*", r"\1: \2 ways through it", m)] for f, n, m in x.py("C901")], functions(x), 1, "functions")


@check(120)
def nesting(x):
    return x.js("deep")


@check(121)
def inputs(x):
    return rate(x.js("many-inputs") + x.py("PLR0913"), functions(x), 1, "functions")


@check(125)
def clever(x):
    return x.js("nested-choice")


@check(127)
def one_style(x):
    rows, total, long_ = [], 0, 0
    for f in (c for c in x.code if not re.search(r"/locales/|i18n", c)):
        lines = x.text(f).splitlines()
        far = [n for n, ln in enumerate(lines, 1) if len(ln) > LONG_LINE and not re.match(r"\s*(//|\*|#|['\"`<]|d=)", ln) and "data:" not in ln]
        total, long_ = total + len(lines), long_ + len(far)
        if far:
            rows.append([f, far[0], f"{len(far)} lines longer than {LONG_LINE} characters"])
    return sorted(rows, key=lambda r: -int(r[2].split()[0])) if total and 100 * long_ / total > LONG_SHARE else []


@check(129)
def one_home(x):
    """The same price written in more than one code file. Every place is listed: with only the first three, taking the price out of one
    file brought the next one up as if it were new (31 Dec 2026)."""
    seen = {}
    for f in x.code + [c for c in x.server if c.endswith("catalog.json")]:
        if "/locales/" in f or "i18n" in f:
            continue
        for n, ln in enumerate(x.text(f).splitlines(), 1):
            for m in re.finditer(r"(₹\s?\d[\d,]*\d{2}|\$\d+\.\d\d|\$\d{2,}(?![\w{]))", ln):
                seen.setdefault(m[1].replace(" ", ""), {}).setdefault(f, n)
    return [[f, n, f"{price} is written in {len(where)} files"] for price, where in seen.items() if len(where) > 1 for f, n in where.items()]


@check(131)
def circles(x):
    return x.ox("import/no-cycle", "eslint-plugin-import(no-cycle)", "no-cycle")


@check(133)
def shapes(x):
    ts = [f for f in x.code if f.endswith((".ts", ".tsx"))]
    out = []
    if ts:
        conf = next((c for c in x.tracked if c == x.p["home"] + "/tsconfig.json"), None)
        text = x.text(conf) if conf else ""
        if '"strict": false' in text:
            out.append([conf, 1, "the type check is not strict"])
        out += x.js("any") + x.grep(r"@ts-(ignore|nocheck)", ts, skip_comments=False)
    else:
        out += rate(x.js("no-note"), max(1, x.tree["stats"]["exported"]), 30, "shared functions have no note on what goes in and comes out")
    return out


@check(139)
def really_fail(x):
    return measured(x, "caught", 60, "of the small breaks made on purpose were caught by the tests")


@check(141)
def covered(x):
    return measured(x, "covered", 80, "of the lines that take money, unlock or keep customer data run in a test")


def measured(x, what, want, words):
    """Numbers from breaker.py, which runs the product's own tests; kept in measured.json."""
    rows = [(f, v) for f, v in x.p.get("measured", {}).items() if v.get(what) is not None]
    if not rows:
        return Look([[x.p["home"], 1, "not measured yet (breaker.py)"]])
    return [[f, v.get("line", 1), f"{v[what]:.0f}% {words} (want {want}%)"] for f, v in rows if v[what] < want]


@check(143)
def steady(x):
    py, js = [f for f in x.tests if f.endswith(".py")], [f for f in x.tests if f.endswith(JS)]
    nap = x.grep(r"wait_for_timeout\(\s*([2-9]\d{3}|\d{5,})|(?<!\w)sleep\(\s*([2-9]|\d{2,})\s*\)", py, note="a test that waits two seconds or more")
    nap += x.grep(r"await (sleep|wait|\w+\.waitForTimeout)\(\s*([2-9]\d{3}|\d{5,})\s*\)", js, note="a test that waits two seconds or more")
    live = x.grep(r"(goto|fetch|urlopen|requests\.\w+)\(\s*[fr]?['\"`]https?://(?!localhost|127\.|[\w.-]*(example|invalid|test)\b|x\b|kalpa)", [f for f in x.tests if not re.search(r"\.route\(|intercept|mock", x.text(f))], note="a test that needs the internet")
    return nap + live


@check(145)
def ten_minutes(x):
    home = x.p["home"]
    readme = next((f for f in (home + "/README.md", home + "/SOURCE-README.md", str(Path(home).parent) + "/README.md") if f in x.tracked), None)
    if not readme:
        return [[home, 1, "no README"]]
    t = x.text(readme)
    out = [] if re.search(r"(?i)```|`(npm|node|python3?|bash|npx) ", t) else [[readme, 1, "does not say how to run it"]]
    if not re.search(r"(?i)\btest", t):
        out.append([readme, 1, "does not say how to test it"])
    for m in re.finditer(r"`(?:node|python3?|bash) ([\w./-]+\.(?:js|mjs|py|sh))", t):
        if not any(c in x.tracked for c in (m[1], f"{home}/{m[1]}", f"{Path(readme).parent}/{m[1]}")) and m[1].count("/"):
            out.append([readme, t[:m.start()].count("\n") + 1, f"names {m[1]}, which is not there"])
    return out


@check(154)
def papers(x):
    out = []
    bad = re.compile(r"\b(AGPL|GPL-|SSPL|BUSL|CC-BY-NC|UNLICENSED|Commons-Clause)", re.I)
    import json
    for p in x.p.get("pkg", []):
        lock = str(Path(p).parent) + "/package-lock.json"
        direct = json.loads(x.text(p) or "{}").get("dependencies", {})
        for name, v in (json.loads(x.text(lock) or "{}").get("packages", {}) if lock in x.tracked else {}).items():
            lic = str(v.get("license", ""))
            if name and not v.get("dev") and (bad.search(lic) and " OR " not in lic):
                out.append([lock, 1, f"{name.split('node_modules/')[-1]}: {lic}"])
            elif name and not v.get("dev") and not lic and name.split("node_modules/")[-1] in direct:
                out.append([lock, 1, f"{name.split('node_modules/')[-1]}: no licence named"])
    papers_ = "\n".join(x.text(f) for f in x.tracked if re.search(r"(?i)(ASSET-LICENCES|THIRD.?PARTY|LICEN[CS]E|NOTICE|OFL)[^/]*$", f))
    for folder in sorted({"/".join(f.split("/")[:-1]) for f in x.under([x.p["home"]]) if re.search(r"(^|/)vendor/", f) and f.endswith((".js", ".mjs", ".wasm", ".onnx", ".tflite"))}):
        near = [f for f in x.tracked if f.startswith(folder.split("/vendor")[0] + "/vendor") and re.search(r"(?i)licen[cs]e|notice|\.md$", f)]
        if not near and Path(folder).name not in papers_:
            out.append([folder, 1, "borrowed code with no licence beside it"])
    return out


@check(155)
def cleaner(x):
    n = len(x.oxlint) + len(x.ruff)
    lines = sum(x.text(f).count("\n") for f in x.code)
    per = 1000 * n / max(1, lines)
    return [[f, line, msg[:110] + f" ({n} warnings in all, {per:.1f} in 1,000 lines; want 2 or fewer)"] for _, f, line, msg in (x.oxlint + x.ruff)[:6]] if per > 2 else []
