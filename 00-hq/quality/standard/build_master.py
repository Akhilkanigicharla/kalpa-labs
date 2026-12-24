"""Build the ONE master list of every Kalpa standard (Akhil, 22 Dec 2026: "if we put some as standard it must be standard
all the times to all the products"). It reads the standard files themselves, so a row added to any of them shows up here
on the next run; nothing is typed twice.

  python3 00-hq/quality/standard/build_master.py            # writes master.json + MASTER-STANDARD.md next to this file
  python3 00-hq/quality/standard/build_master.py --check    # CI: fails if the written files are stale

Sources (each row keeps its source id, so duplicates stay traceable):
  ENG  00-hq/design/ENGINEERING-CHECKS.md       145 rows: the "vibe coders" reel (1-107) + scale (108-113) + normal-user and
                                                 SaaS-security (114-123) + 20 pen-test attacks (124-143) + anti-clone (144-145)
  PRA  00-hq/quality/ENGINEERING-CHECKLIST.md   114 practices from the same reel, merged into ENG rows by title (its AUTO rule ids
                                                 become the ENG row's automatic check)
  UX   00-hq/design/UX-PATTERNS.md               20 SaaS UX patterns
  SEO  00-hq/design/SEO-CHECKS.md                20 SEO checks
  POL  00-hq/design/DESIGN-POLISH.md             17 design polish checks
  FRM  00-hq/design/FORM-CHECKS.md               15 form checks (forms that do not lose customers), 24 Dec 2026
  L20  launch-exposure 20 (LAUNCH-20.md)         checked by 00-hq/tools/launch20.py
  ACL  anti-clone 16 (ENGINEERING-CHECKS 144-145 + mapped rows); only its rows with no ENG twin are added
  DOC  00-hq/PROJECT-DOCS.md                      15 project docs
  QNT  07-trading quant mistakes 20               trading products only
  MOT  .claude/skills/review-animations/STANDARDS.md + 00-hq/design/tap.js rule: motion and tap feedback
  OWN  Akhil's standing rules (no street address, no repo link, client-only wording, worldwide pricing, Razorpay+PayPal,
       phone test light+dark, show before live)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
TYPES = ["web-page", "web-app", "serverless-function", "browser-extension", "chat-bot", "trading-bot", "agent-system",
         "digital-product", "mobile-app"]
UI = ["web-page", "web-app", "browser-extension", "mobile-app"]
SERVER = ["serverless-function", "chat-bot", "agent-system", "web-app", "trading-bot"]

CAT_WORDS = [  # first match wins
    ("payments", r"pay|refund|price|checkout|invoice|razorpay|paypal|gst|fee"),
    ("trading", r"trad|overfit|leverage|stop-loss|drawdown|backtest|regime"),
    ("seo", r"seo|sitemap|robots|canonical|schema|og:|meta|search console|llms\.txt|h1"),
    ("accessibility", r"alt text|contrast|keyboard|aria|screen reader|focus|wcag"),
    ("fonts", r"font|typograph|type scale|line height|letter"),
    ("motion", r"animat|motion|transition|tap feedback|easing"),
    ("security", r"secur|csp|xss|csrf|inject|secret|jwt|oauth|saml|auth|password|bcrypt|cors|clickjack|smuggl|poison|"
                 r"spoof|redos|token|rls|oracle|pollution|xxe|websocket|hack|leak|ddos|rapid reset|header|debug|source map"),
    ("privacy-data", r"privacy|cookie|consent|data|gdpr|dpdp|delet|backup|pii|minimi"),
    ("legal-launch", r"terms|legal|grievance|licen|dark pattern|claim|review|copyright|trademark|age"),
    ("ops-reliability", r"log|monitor|alert|retry|backoff|timeout|queue|cache|cdn|load|scale|failover|degrad|health|"
                        r"uptime|incident|rollback|deploy|ci|test|version|migration|index|pagination|limit"),
    ("performance", r"speed|perf|lcp|cls|lazy|compress|bundle|image size|webp"),
    ("ux", r"loading|empty|skeleton|error|undo|onboard|form|search|toast|optimistic|confirm|404|offline|mobile"),
    ("design", r"design|colour|color|spacing|align|shadow|icon|layout|visual|brand"),
    ("docs", r"\.md|doc|readme|architecture|constraint"),
]


def cat_of(text, default="backend"):
    t = text.lower()
    for c, rx in CAT_WORDS:
        if re.search(rx, t):
            return c
    return default


def rows(path, first_col_num=True):
    """Yield the cells of markdown table rows whose first cell is a number."""
    for line in (ROOT / path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if first_col_num and not re.fullmatch(r"\d+", cells[0]):
            continue
        yield cells


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def applies_eng(n, title, where):
    w = (title + " " + where).lower()
    if n in range(124, 144) or re.search(r"auth|login|password|session|jwt|oauth|saml|2fa|rls|database|db |sql|index|migration", w):
        return SERVER + ["web-app"]
    if re.search(r"header|csp|clickjack|cookie|404|cdn|cache|html|page|browser|cors", w):
        return UI + ["serverless-function"]
    return TYPES[:7]


def build():
    items = []
    # practices (PRA) by normalised title -> AUTO rule ids
    pra = {}
    for c in rows("00-hq/quality/ENGINEERING-CHECKLIST.md"):
        auto = re.findall(r"AUTO `([A-Z0-9-]+)`", c[-1]) + re.findall(r"`([A-Z][A-Z0-9]+-[A-Z0-9-]+)`", c[-1])
        ci = re.findall(r"CI `([^`]+)`", c[-1])
        pra[norm(c[1])] = {"id": f"PRA-{int(c[0]):03d}", "auto": sorted(set(auto)), "ci": ci, "worlds": c[-2] if len(c) > 5 else ""}
    used_pra = set()
    # Check names eng_check.py writes under "## Automatic checks" in every world's eng-check*.md; eng_check maps a name to an
    # ENG row when the name starts with the row's first 14 letters, and so do we.
    auto_names = set()
    for f in sorted(ROOT.glob("0*/**/eng-check*.md")):
        if "vendor" in str(f) or "archive" in str(f):
            continue
        sect = ""
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                sect = line
            elif sect == "## Automatic checks" and line.startswith("| ") and not line.startswith(("| Check", "|---")):
                auto_names.add(line.split("|")[1].strip())
    for c in rows("00-hq/design/ENGINEERING-CHECKS.md"):
        n, title = int(c[0]), re.sub(r"\*\*", "", c[1])
        p = pra.get(norm(title))
        src = [f"ENG-{n:03d}"]
        auto = []
        if p:
            src.append(p["id"])
            used_pra.add(norm(title))
            auto = [f"eng_check {r}" for r in p["auto"]] + [f"CI {x}" for x in p["ci"]]
        hit = sorted(n2 for n2 in auto_names if n2.lower().startswith(title.lower()[:14]))
        if hit:
            auto = [f"eng_check: {h}" for h in hit[:3]] + auto
        status = c[-1].lower() if len(c) > 3 else ""
        items.append({"title": title, "detail": c[2][:240] if len(c) > 2 else "", "sources": src,
                      "category": cat_of(title + " " + (c[2] if len(c) > 2 else ""), "backend"),
                      "applies_to": applies_eng(n, title, c[2] if len(c) > 2 else ""),
                      "check": "auto" if auto else "manual", "how": auto or ["manual review (row text)"],
                      "site_status": status})
    for k, p in pra.items():  # practices with no ENG twin are still standards
        if k not in used_pra:
            items.append({"title": k.capitalize(), "detail": "", "sources": [p["id"]], "category": cat_of(k, "backend"),
                          "applies_to": TYPES[:7], "check": "auto" if p["auto"] or p["ci"] else "manual",
                          "how": [f"eng_check {r}" for r in p["auto"]] + [f"CI {x}" for x in p["ci"]] or ["manual review"]})
    ux_seen = set()
    for c in rows("00-hq/design/UX-PATTERNS.md"):
        n = int(c[0])
        if n > 20 or n in ux_seen or len(c) < 4:
            continue
        ux_seen.add(n)
        items.append({"title": c[1], "detail": c[3][:240], "sources": [f"UX-{n:02d}"], "category": "ux", "applies_to": UI,
                      "check": "auto" if n in (12, 17, 18) else "manual",
                      "how": ["test_form_ux.py / test_tap_sweep.py / site 404 check"] if n in (12, 17, 18) else ["world design/ux-check.md row"]})
    for c in rows("00-hq/design/SEO-CHECKS.md"):
        n = int(c[0])
        auto = "✅" in c[-1]
        items.append({"title": c[1], "detail": c[2][:240], "sources": [f"SEO-{n:02d}"], "category": "seo",
                      "applies_to": ["web-page", "web-app"], "check": "auto" if auto else "manual",
                      "how": ["00-hq/site/tests/test_seo.py", "lighthouse seo"] if auto else ["manual (Search Console etc.)"]})
    for c in rows("00-hq/design/DESIGN-POLISH.md"):
        n = int(c[0])
        auto = "manual" not in c[-1].lower()
        items.append({"title": c[1], "detail": c[2][:240], "sources": [f"POL-{n:02d}"], "category": cat_of(c[1] + " " + c[2], "design"),
                      "applies_to": UI, "check": "auto" if auto else "manual",
                      "how": ["00-hq/design/polishcheck.mjs " + c[-1][:60]] if auto else ["screenshot review 390 px light+dark"]})
    l20_rows = re.findall(r"^(\d+)\. (.+)$", (ROOT / "00-hq/design/LAUNCH-20.md").read_text(encoding="utf-8"), re.M)
    for n, t in l20_rows[:20]:
        items.append({"title": t.strip()[:120], "detail": t.strip()[:240], "sources": [f"L20-{int(n):02d}"],
                      "category": cat_of(t, "legal-launch"), "applies_to": UI + ["digital-product", "chat-bot"],
                      "check": "auto", "how": ["00-hq/tools/launch20.py"]})
    for c in rows("00-hq/PROJECT-DOCS.md"):
        items.append({"title": f"Project doc: {c[1]}", "detail": c[2][:200], "sources": [f"DOC-{int(c[0]):02d}"], "category": "docs",
                      "applies_to": TYPES, "check": "auto", "how": ["00-hq/tools/test_project_docs.py"]})
    for i, t in enumerate(["Overfitting", "Revenge trading", "Look-ahead bias", "FOMO entries", "Averaging down", "Over-leverage",
                           "Gambler's fallacy", "Ignoring costs", "Survivorship bias", "No stop-loss", "Small samples",
                           "Confirmation bias", "Recency bias", "Anchoring", "Sunk cost", "Correlation is not causation",
                           "Regime blindness", "Data snooping", "All-in on one", "Ignoring tail risk"], 1):
        items.append({"title": t, "detail": "quant mistakes 20 (07-trading/research/reel-quant-mistakes-2026-12-19.md)",
                      "sources": [f"QNT-{i:02d}"], "category": "trading", "applies_to": ["trading-bot"], "check": "auto",
                      "how": ["07-trading/tests/test_metrics_reel_checklist.py", "07-trading/tests/test_a247_gate_checklist.py"]})
    acl_only = {12: "Terms forbid copying and scraping", 13: "Copyright line in the footer of every customer page",
                14: "Dated commits on GitHub as proof of creation", 15: "Trademark decision (owner's call)"}
    for n, t in acl_only.items():
        items.append({"title": t, "detail": "anti-clone 16", "sources": [f"ACL-{n:02d}"], "category": "legal-launch",
                      "applies_to": UI + ["digital-product"], "check": "auto" if n in (12, 13) else "manual",
                      "how": ["00-hq/tools/launch20.py (copyright)", "grep terms page"] if n in (12, 13) else ["owner"]})
    motion = [("Tap/touch feedback wherever the page is touched", "tap.js/tap.css on every page (owner rule, Dec 2026)", "auto",
               ["scorecard tap_feedback", "00-hq/design/test_tap.py"]),
              ("No animation on actions done 100+ times a day", "frequency table", "manual", ["review-animations skill"]),
              ("Ease-out for entering, ease-in for leaving; no linear UI motion", "easing", "manual", ["review-animations skill"]),
              ("UI motion 150-300 ms; nothing over 500 ms blocks the user", "duration", "manual", ["review-animations skill"]),
              ("Respect prefers-reduced-motion everywhere", "reduced motion", "auto", ["grep @media (prefers-reduced-motion) per CSS"]),
              ("Animations are interruptible (no locked UI while animating)", "interruptibility", "manual", ["review-animations skill"]),
              ("Animate only transform/opacity (no layout jank, CLS under 0.1)", "physicality / CLS", "auto", ["lighthouse cls"])]
    for i, (t, d, ch, how) in enumerate(motion, 1):
        items.append({"title": t, "detail": d, "sources": [f"MOT-{i:02d}"], "category": "motion", "applies_to": UI,
                      "check": ch, "how": how})
    own = [("Never show the owner's street address anywhere", "17 Dec 2026", "auto", ["scorecard owner_address_like", "launch20.py row 16"], TYPES),
           ("Never show the code repository link publicly", "22 Dec 2026", "auto", ["scorecard owner_repo_link", "gate grep"], TYPES),
           ("Client pages carry only what a client needs (no agents, models, build status)", "Nov 2026", "auto", ["scorecard internal_words"], UI + ["digital-product"]),
           ("Built for the whole world: global prices/currencies, not India-only", "22 Dec 2026", "manual", ["region.js / pricing review"], UI + ["digital-product"]),
           ("Payments: Razorpay (India) + PayPal (abroad), live keys only in env", "18 Dec 2026", "manual", ["PAYMENTS.md review"], ["web-page", "web-app", "browser-extension", "digital-product"]),
           ("Tested like a real customer on a phone, 390 px light and dark", "Nov 2026", "auto", ["ui-audit.yml", "site-scorecard.yml"], UI),
           ("Shown to the owner before going live or demoed", "Nov 2026", "manual", ["owner"], TYPES),
           ("Free tools and free models only; agents use the best free model per task", "Dec 2026", "manual", ["MODELS.md review"], ["agent-system", "chat-bot"]),
           ("Kalpa design system: tokens.css, approved fonts and palette only", "CLAUDE.md rule 6", "auto", ["vibecheck.test.mjs", "scorecard font families"], UI),
           ("Every claim and number on a page has a source", "data rule, Nov 2026", "manual", ["facts-audit.yml"], UI + ["digital-product"]),
           ("Exam syllabus checked against the latest official notice + expert sources", "Dec 2026", "auto", ["kit-factcheck.yml"], ["digital-product"])]
    for i, (t, d, ch, how, ap) in enumerate(own, 1):
        items.append({"title": t, "detail": d, "sources": [f"OWN-{i:02d}"], "category": cat_of(t, "content-brand") if i > 3 else "content-brand",
                      "applies_to": ap, "check": ch, "how": how})
    for c in rows("00-hq/design/FORM-CHECKS.md"):   # last, so the M numbers above stay as they were
        auto = not c[3].lower().startswith("manual")
        items.append({"title": f"Form: {c[1]}", "detail": c[2][:240], "sources": [f"FRM-{int(c[0]):02d}"], "category": "ux", "applies_to": UI,
                      "check": "auto" if auto else "manual", "how": [re.sub(r"`", "", c[3])]})
    for i, it in enumerate(items, 1):
        it["id"] = f"M{i:03d}"
    return items


def render(items):
    from collections import Counter
    cats = Counter(i["category"] for i in items)
    auto = sum(1 for i in items if i["check"] == "auto")
    out = ["# Kalpa master standard (built by `00-hq/quality/standard/build_master.py`; do not edit by hand)", "",
           f"{len(items)} items, every one applies to every product of its type, every time (Akhil, 22 Dec 2026).",
           f"Checked by a tool: {auto}. Checked by a person at release (see RELEASE-CHECKLIST in the product): {len(items) - auto}.", "",
           "| Category | Items |", "|---|---|"] + [f"| {c} | {n} |" for c, n in cats.most_common()]
    for c, _ in cats.most_common():
        out += ["", f"## {c}", "", "| ID | Item | Applies to | Check | Sources |", "|---|---|---|---|---|"]
        for i in items:
            if i["category"] == c:
                out.append(f"| {i['id']} | {i['title'][:90]} | {', '.join(i['applies_to'])} | {i['check']}: {'; '.join(i['how'])[:90]} | {', '.join(i['sources'])} |")
    return "\n".join(out) + "\n"


def release(items):
    """The items no tool can check: a person ticks them for each release, with the product's types in mind."""
    man = [i for i in items if i["check"] == "manual"]
    out = ["# Kalpa release checklist (built by `build_master.py`; do not edit by hand)", "",
           f"{len(man)} items need a person before a product goes live or ships an update. Copy the rows for your product's types",
           "into its release note and mark each one done, not relevant (with why), or missing (with a task id).", ""]
    cats = []
    for i in man:
        if i["category"] not in cats:
            cats.append(i["category"])
    for c in cats:
        out += [f"## {c}", ""] + [f"- [ ] {i['id']} {i['title'][:100]} ({', '.join(i['applies_to'])})" for i in man if i["category"] == c] + [""]
    return "\n".join(out)


def main():
    items = build()
    j, m = json.dumps(items, indent=1, ensure_ascii=False) + "\n", render(items)
    r = release(items)
    if "--check" in sys.argv:
        stale = ((HERE / "master.json").read_text() != j or (HERE / "MASTER-STANDARD.md").read_text() != m
                 or not (HERE / "RELEASE-CHECKLIST.md").exists() or (HERE / "RELEASE-CHECKLIST.md").read_text() != r)
        print("master standard is stale: run build_master.py" if stale else f"master standard ok ({len(items)} items)")
        return 1 if stale else 0
    (HERE / "master.json").write_text(j)
    (HERE / "MASTER-STANDARD.md").write_text(m)
    (HERE / "RELEASE-CHECKLIST.md").write_text(r)
    print(f"{len(items)} items written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
