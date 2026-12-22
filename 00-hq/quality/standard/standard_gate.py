"""Kalpa standard gate: every product, against the one master list, every PR (Akhil, 22 Dec 2026: "if we put some as
standard it must be standard all the times to all the products").

  python3 00-hq/quality/standard/standard_gate.py            # scorecard table, exit 1 on any FAIL
  python3 00-hq/quality/standard/standard_gate.py --md FILE  # also write the scorecard as Markdown

What it does, per product in products.json:
  1. Applicable items: master.json items whose applies_to meets the product's types.
  2. Runs the tools that hold those items: eng_check.py (its world), launch20.py, polishcheck.mjs, test_seo.py, plus the
     owner-rule checks below. A product with no tool for an item counts that item as NOT CHECKED (a gap, shown, never
     counted as a pass).
  3. Owner-rule checks on shipped files: no code-repo link, no street-address-like text, no internal words (agents,
     models, build talk) on customer pages, tap/touch feedback on every customer HTML page, prefers-reduced-motion
     wherever CSS animates, only Kalpa fonts (tokens.css set), a README and tests in every product.
FAIL (blocks merge): repo link shipped, eng_check FAIL, launch20 FAIL, product folder missing from products.json,
master list stale. Everything else is a WARN with the file named, so a person can fix or waive it.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
MASTER = json.loads((HERE / "master.json").read_text())
PRODUCTS = json.loads((HERE / "products.json").read_text())["products"]
SKIP = re.compile(r"(node_modules|/dist/|/_dist/|/vendor/|/tests?/|\.test\.|/research/|/fixtures/|/_lh)")
REPO_LINK = re.compile(r"(github|gitlab)\.com/akhilkanigicharla(?!/akhilkanigicharla)", re.I)
ADDRESS = re.compile(r"\b(flat no|plot no|h\.?\s?no\.?|house no|door no|road no\.?)\s*[:#]?\s*\d", re.I)
INTERNAL = re.compile(r"\b(openrouter|groq|llama ?3|n8n|agent team|agent swarm|claude code|github actions|build status)\b", re.I)
FONT_OK = re.compile(r"^(anek[\w -]*|rozha one|system-ui|-apple-system|blinkmacsystemfont|segoe ui|roboto|helvetica( neue)?|arial|"
                     r"sans-serif|serif|monospace|ui-monospace|ui-sans-serif|sfmono-regular|menlo|consolas|liberation mono|courier new|"
                     r"noto sans( telugu| devanagari)?|inherit|initial|var\(.*\)|emoji|apple color emoji|segoe ui emoji|noto color emoji)$", re.I)
FAILS, WARNS = [], []


def run(cmd):
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=600)
        return p.returncode, p.stdout + p.stderr
    except FileNotFoundError as e:
        return 127, str(e)


def files(dirs, exts):
    for d in dirs:
        base = ROOT / d
        if base.is_file():
            yield base
            continue
        for f in base.rglob("*"):
            if f.suffix in exts and f.is_file() and not SKIP.search(str(f.relative_to(ROOT))):
                yield f


def owner_checks(p):
    res = {}
    shipped = list(files(p["web"] + ([d for d in p["dirs"] if "skill" in d] or []), {".html", ".css", ".js", ".mjs", ".md", ".json", ".astro", ".ts", ".tsx"}))
    if "digital-product" in p["types"]:
        shipped += [f for f in files(p["dirs"], {".md", ".html"}) if "/skill/" in str(f) or "/notes/" in str(f)]
    repo = [str(f.relative_to(ROOT)) for f in shipped if f.suffix != ".md" or "/skill/" in str(f)
            if REPO_LINK.search(f.read_text(errors="ignore"))]
    res["repo_link"] = repo
    html = [f for f in shipped if f.suffix in (".html", ".astro")]
    res["address_like"] = [str(f.relative_to(ROOT)) for f in html if ADDRESS.search(f.read_text(errors="ignore"))]
    res["internal_words"] = {str(f.relative_to(ROOT)): sorted({w.lower() for w in INTERNAL.findall(re.sub(r"<!--.*?-->|<script.*?</script>|AI models from [^.]{0,120}", "", f.read_text(errors="ignore"), flags=re.S))})
                             for f in html if not re.search(r"(privacy|dpa|terms|cookies|subprocessors|/legal/)", str(f))}  # legal pages must name processors
    res["internal_words"] = {k: v for k, v in res["internal_words"].items() if v}
    pages = [f for f in html if f.name not in ("404.html",) and "<body" in f.read_text(errors="ignore")]
    res["pages"] = len(pages)
    res["no_tap"] = [str(f.relative_to(ROOT)) for f in pages if not re.search(r"tap\.(js|css)|data-tap|tap-ripple|motion\.js", f.read_text(errors="ignore"))]
    css = [f for f in shipped if f.suffix in (".css", ".html", ".astro")]
    animates = [f for f in css if re.search(r"(animation|transition)\s*:", f.read_text(errors="ignore"))]
    rm = any("prefers-reduced-motion" in f.read_text(errors="ignore") for f in shipped)
    res["motion_without_reduced"] = bool(animates) and not rm
    fams = set()
    for f in css:
        for m in re.finditer(r"font-family\s*:\s*([^;}{\"]+)", f.read_text(errors="ignore")):
            for fam in m.group(1).split(","):
                fam = fam.strip().strip("'\"").strip()
                if fam and not FONT_OK.match(fam):
                    fams.add(fam)
    res["other_fonts"] = sorted(fams)
    res["readme"] = any((ROOT / d / "README.md").exists() or (ROOT / d).parent.joinpath("README.md").exists() for d in p["dirs"]) if p["dirs"] else False
    res["tests"] = sum(1 for d in p["dirs"] for f in (ROOT / d).rglob("*") if re.search(r"(^test_.*\.py$|\.test\.(m?js|ts)$|_test\.py$)", f.name)
                       and "node_modules" not in str(f)) if p["dirs"] else 0
    return res


def main():
    md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    rc, out = run([sys.executable, "00-hq/quality/standard/build_master.py", "--check"])
    if rc:
        FAILS.append(("all", out.strip()))
    registered = {d.split("/")[0] for p in PRODUCTS for d in p["dirs"]}
    for top in sorted(ROOT.glob("0[1-9]-*")):
        if top.is_dir() and top.name not in registered:
            FAILS.append(("all", f"product folder {top.name} is not in 00-hq/quality/standard/products.json"))
    # company-wide tools, run once
    rc_l, out_l = run([sys.executable, "00-hq/tools/launch20.py"])
    l20 = sorted(set(re.findall(r"^(FAIL|WARN)\s+\d+\s+(\S+?): (.*)$", out_l, re.M)))
    rc_p, out_p = run(["node", "00-hq/design/polishcheck.mjs"])
    if rc_p:
        FAILS.append(("all", "design polish check (polishcheck.mjs) has a FAIL"))
    polish_dirs = re.findall(r"'((?:0\d|00)-[^']+)'", (ROOT / "00-hq/design/polishcheck.mjs").read_text() + (ROOT / "00-hq/design/vibecheck.mjs").read_text())
    rows = []
    for p in PRODUCTS:
        types = set(p["types"])
        app = [i for i in MASTER if types & set(i["applies_to"])]
        tools = set()
        eng = {"pass": 0, "warn": 0, "fail": 0}
        if "finops-site" in p["eng"] and not (ROOT / "06-finops/site/_dist").exists():
            run([sys.executable, "06-finops/site/build.py"])  # finops-site is checked on its built output
        for w in p["eng"]:
            rc, o = run([sys.executable, "00-hq/tools/eng_check.py", w])
            m = re.search(rf"^{re.escape(w)}\s+(\d+) pass, (\d+) warn, (\d+) fail", o, re.M)
            if m:
                eng["pass"] += int(m[1]); eng["warn"] += int(m[2]); eng["fail"] += int(m[3])
                tools.add("eng_check")
            if m and int(m[3]):
                FAILS.append((p["name"], f"eng_check {w}: {m[3]} FAIL"))
        web = p["web"]
        elif_pages = [str(f.relative_to(ROOT)) for f in files(web, {".html"}) if "<body" in f.read_text(errors="ignore")] if web else []
        if web and elif_pages and not any(w.startswith(("00-hq/site", "02-jobcard/apps")) for w in web):
            # launch-exposure 20 on this product's own pages; WARN only until the product's own launch (the site's rows stay FAIL)
            tools.add("launch20")
            rc2, o2 = run([sys.executable, "00-hq/tools/launch20.py"] + elif_pages[:60])
            for kind, f, why in sorted(set(re.findall(r"^(FAIL|WARN)\s+\d+\s+(\S+?): (.*)$", o2, re.M))):
                if any(f.startswith(w) for w in web):
                    WARNS.append((p["name"], f"launch-exposure 20 {f}: {kind} {why[:100]}"))
        if any(w.startswith(("00-hq/site", "02-jobcard/apps")) for w in web):
            tools.add("launch20")
            for kind, f, why in l20:
                if any(f.startswith(w) for w in web):
                    (FAILS if kind == "FAIL" else WARNS).append((p["name"], f"launch-exposure 20 {f}: {why[:110]}"))
        if any(any(w.startswith(d) or d.startswith(w) for d in polish_dirs) for w in web):
            tools.add("polishcheck")
        if web:
            tools.add("owner")
        if "trading-bot" in types:
            tools.add("trading-tests")
        if p.get("seo"):
            tools.add("seo")
        o = owner_checks(p) if (p["dirs"] or web) else {}
        for f in o.get("repo_link", []):
            FAILS.append((p["name"], f"code repository link shipped in {f} (owner rule, 22 Dec)"))
        for f in o.get("address_like", []):
            WARNS.append((p["name"], f"text that looks like a street address in {f} (owner rule: never show it)"))
        for f, ws in o.get("internal_words", {}).items():
            WARNS.append((p["name"], f"internal words on a customer page {f}: {', '.join(ws)}"))
        if o.get("no_tap"):
            WARNS.append((p["name"], f"{len(o['no_tap'])} of {o['pages']} pages have no tap/touch feedback, e.g. {o['no_tap'][0]}"))
        if o.get("motion_without_reduced"):
            WARNS.append((p["name"], "CSS animates but nothing honours prefers-reduced-motion"))
        if o.get("other_fonts"):
            WARNS.append((p["name"], f"fonts outside the Kalpa set: {', '.join(o['other_fonts'][:6])}"))
        if p["dirs"] and not o.get("readme"):
            WARNS.append((p["name"], "no README.md (project docs standard)"))
        if p["dirs"] and not o.get("tests"):
            WARNS.append((p["name"], "no automated tests in the product folder"))
        if not p["dirs"]:
            WARNS.append((p["name"], "not in main yet (" + (p.get("branch") or p.get("outside_repo") or "?") + "): checked only when it lands"))
        # coverage: an applicable auto item counts as checked only if a tool that holds it ran for this product
        def held(i):
            h = " ".join(i["how"]).lower()
            return ((("eng_check" in h or "ci " in h) and "eng_check" in tools) or ("launch20" in h and "launch20" in tools)
                    or ("polishcheck" in h and "polishcheck" in tools) or ("test_seo" in h and "seo" in tools)
                    or (("scorecard" in h or "grep" in h or "vibecheck" in h) and "owner" in tools)
                    or ("07-trading/tests" in h and "trading-tests" in tools) or "test_project_docs" in h)
        checked = [i for i in app if i["check"] == "auto" and held(i)]
        mine = [x for x in FAILS + WARNS if x[0] == p["name"]]
        rows.append({"name": p["name"], "applicable": len(app), "tool_checked": len(checked),
                     "manual": sum(1 for i in app if i["check"] == "manual"),
                     "gap": sum(1 for i in app if i["check"] == "auto" and not held(i)),
                     "fails": sum(1 for x in FAILS if x[0] == p["name"]), "warns": sum(1 for x in WARNS if x[0] == p["name"]),
                     "eng": eng, "tools": sorted(tools)})
    lines = ["| Product | Items that apply | Checked by a tool | Not checked by any tool yet | Person checks at release | FAIL | WARN |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['name']} | {r['applicable']} | {r['tool_checked']} ({round(100 * r['tool_checked'] / max(r['applicable'], 1))}%) | "
                     f"{r['gap']} | {r['manual']} | {r['fails']} | {r['warns']} |")
    lines += ["", "## FAIL (blocks merge)"] + [f"- {n}: {t}" for n, t in FAILS] + ["", "## WARN"] + [f"- {n}: {t}" for n, t in WARNS]
    text = "\n".join(lines)
    print(text)
    if md:
        Path(md).write_text("# Kalpa standard gate (tool output)\n\n" + text + "\n")
        (Path(md).with_suffix(".json")).write_text(json.dumps(rows, indent=1))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
