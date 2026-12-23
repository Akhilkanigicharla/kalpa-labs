"""Join the scorecard tool outputs into one ranked report (no tool output, no score: every number below comes from a tool).

  python3 report.py RESULTS_DIR > SCORECARD.md      (RESULTS_DIR holds live/, build/, security.json, zap.json, testssl.json, lychee.json)
"""
import json
import sys
from pathlib import Path

R = Path(sys.argv[1])
SEV = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def load_pages(target):
    rows = []
    for f in sorted((R / target).glob("pages-*.json")):
        rows += json.loads(f.read_text())
    return sorted(rows, key=lambda r: r["path"])


def axe_count(row, impacts):
    seen = {}
    for vs in row.get("axe", {}).values():
        for v in vs:
            if v["impact"] in impacts:
                seen[v["id"]] = max(seen.get(v["id"], 0), v["n"])
    return seen


LEGAL = ("/privacy", "/terms", "/cookies", "/refunds", "/shipping")
SKIP_BUILD = ("/kits/pay/",)  # served by a function on Netlify, so a static build has no such page


def page_findings(row, target):
    f = []
    if target == "build" and row["path"].startswith(SKIP_BUILD):
        return f
    is404 = "does-not-exist" in row["path"]
    add = lambda s, t: f.append((s, f"[{target}] {row['path']}: {t}"))  # noqa: E731
    if row.get("errors"):
        add("high", "page did not load in the scan: " + "; ".join(row["errors"])[:160])
    lm, ld = row.get("lh_mobile", {}), row.get("lh_desktop", {})
    sc = dict(lm.get("scores", {}))
    if "noindex" in ((row.get("page") or {}).get("robots") or "") or row["path"] in ("/kits/app/",):
        sc.pop("seo", None)  # private on purpose (pay page, tracker): not meant for search
    for cat, lim, sev in (("accessibility", 90, "high"), ("seo", 90, "high"), ("best-practices", 90, "high"), ("performance", 70, "medium")):
        if sc.get(cat) is not None and sc[cat] < lim:
            add(sev, f"Lighthouse mobile {cat} {sc[cat]} (needs {lim}+); failing audits: {', '.join(lm.get('failing', [])[:6])}")
    if ld.get("scores", {}).get("performance") is not None and ld["scores"]["performance"] < 85:
        add("medium", f"Lighthouse desktop performance {ld['scores']['performance']}")
    for k, n in axe_count(row, ("critical",)).items():
        add("critical", f"axe {k} critical ({n} elements)")
    for k, n in axe_count(row, ("serious",)).items():
        add("high", f"axe {k} serious ({n} elements)")
    h = row.get("html") or {}
    if h.get("errors"):
        add("medium", f"{h['errors']} HTML errors (W3C Nu), e.g. {h['examples'][0] if h.get('examples') else ''}")
    p = row.get("page") or {}
    if p.get("sideways"):
        add("high", "page scrolls sideways at 390 px")
    if p.get("small_taps", 0) > 0:
        add("medium", f"{p['small_taps']} tap targets under 44x44 px, e.g. {'; '.join(p.get('small_tap_examples', []))}")
    if p.get("text_under_12px", 0) > 0:
        add("medium", f"{p['text_under_12px']} text blocks under 12 px")
    fams = [k for k in p.get("font_families", {}) if k]
    if len(fams) > 3:
        add("medium", f"{len(fams)} font families in use: {', '.join(fams)}")
    if len(p.get("font_sizes", {})) > 10:
        add("low", f"{len(p['font_sizes'])} different font sizes (type scale is loose)")
    failed_fonts = [x["family"] for x in p.get("fonts", []) if x["status"] == "error"]
    if failed_fonts:
        add("high", f"fonts failed to load: {', '.join(sorted(set(failed_fonts)))}")
    if row.get("status") and row["status"] >= 400 and "does-not-exist" not in row["path"]:
        add("critical", f"page answers HTTP {row['status']}")
    noindex = "noindex" in (p.get("robots") or "")
    if not noindex and "does-not-exist" not in row["path"]:
        for k, label in (("description", "meta description"), ("canonical", "canonical link"), ("og_image", "og:image")):
            if not p.get(k):
                add("medium", f"no {label}")
        if p.get("h1") != 1:
            add("medium", f"{p.get('h1')} H1 headings (needs exactly 1)")
        if not p.get("jsonld"):
            add("low", "no schema.org JSON-LD")
    if p.get("imgs_no_alt"):
        add("high", f"{p['imgs_no_alt']} images without alt text")
    if p and not p.get("tap_feedback"):
        add("medium", "no tap/touch animation script on this page (owner rule)")
    if p.get("owner_repo_link"):
        add("critical", "code repository link shown on the page (owner rule)")
    if p.get("owner_address_like"):
        add("high", f"text that looks like a street address: {p['owner_address_like']} (check; owner rule)")
    words = [w for w in p.get("internal_words", []) if not (w == "claude" and "story" in row["path"])]  # Map/Chart Story are Claude skills
    if row["path"].startswith(LEGAL):
        words = []  # privacy law needs the processors named
    if words:
        add("medium", f"internal words on a customer page: {', '.join(words)} (owner rule: client pages carry only what a client needs)")
    cons = [] if is404 else sorted({c for v in (row.get("console_errors") or {}).values() for c in v})
    if cons:
        add("high", f"{len(cons)} console errors, e.g. {cons[0][:120]}")
    failed = [] if is404 else sorted({c for v in (row.get("failed_requests") or {}).values() for c in v})
    why = lm.get("why") or {}
    if why.get("console") and not is404:
        add("high", f"Lighthouse saw console errors: {'; '.join(why['console'][:2])}")
    tail = (row.get("html_tail") or "").strip()
    if tail and not tail.lower().endswith("</html>"):
        add("medium", f"something follows </html> on the served page: {tail[-160:]!r}")
    if failed:
        add("high", f"{len(failed)} failed/4xx/5xx requests, e.g. {failed[0][:120]}")
    return f


def table(rows, target):
    out = [f"\n### {target} pages ({len(rows)})\n",
           "| Page | Mob perf | Mob a11y | Mob best | Mob SEO | Desk perf | axe crit/serious | HTML err | small taps | font fams | console err |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        m = r.get("lh_mobile", {}).get("scores", {})
        d = r.get("lh_desktop", {}).get("scores", {})
        p = r.get("page") or {}
        cons = len({c for v in (r.get("console_errors") or {}).values() for c in v})
        out.append(f"| {r['path']} | {m.get('performance', '-')} | {m.get('accessibility', '-')} | {m.get('best-practices', '-')} | "
                   f"{m.get('seo', '-')} | {d.get('performance', '-')} | {len(axe_count(r, ('critical',)))}/{len(axe_count(r, ('serious',)))} | "
                   f"{(r.get('html') or {}).get('errors', '-')} | {p.get('small_taps', '-')} | {len([k for k in p.get('font_families', {}) if k])} | {cons} |")
    return out


def avg(rows, form, cat):
    v = [r.get(f"lh_{form}", {}).get("scores", {}).get(cat) for r in rows]
    v = [x for x in v if x is not None]
    return round(sum(v) / len(v)) if v else None


def main():
    lines, finds = ["# Kalpa site scorecard (tool output only)\n"], []
    targets = [t for t in ("live", "build") if (R / t).exists()]
    lines.append("| Target | pages | avg mobile perf | a11y | best practices | SEO | avg desktop perf |")
    lines.append("|---|---|---|---|---|---|---|")
    for t in targets:
        rows = load_pages(t)
        lines.append(f"| {t} | {len(rows)} | {avg(rows, 'mobile', 'performance')} | {avg(rows, 'mobile', 'accessibility')} | "
                     f"{avg(rows, 'mobile', 'best-practices')} | {avg(rows, 'mobile', 'seo')} | {avg(rows, 'desktop', 'performance')} |")
        for r in rows:
            finds += page_findings(r, t)
    s = R / "security.json"
    if s.exists():
        sec = json.loads(s.read_text())
        for h in sec["headers"]:
            if h["missing_or_weak"]:
                finds.append(("high", f"[live] {h['path']}: security headers missing or weak: {', '.join(h['missing_or_weak'])}"))
            if h["server_tells"]:
                finds.append(("low", f"[live] {h['path']}: server reveals {h['server_tells']}"))
        for x in sec["leaky_paths"]:
            if x["served"]:
                finds.append(("critical", f"[live] private file served: {x['path']}"))
        for fn in sec["functions"]:
            for k in ("get", "bad_json", "huge"):
                r = fn[k]
                if r["stack_or_secret_leak"]:
                    finds.append(("critical", f"[live] function {fn['fn']} ({k}) leaks a stack trace or internals"))
                if r["server_error"]:
                    finds.append(("high", f"[live] function {fn['fn']} answers {r['status']} to {k} input (should be 4xx)"))
                if r["cors"] == "*" and k != "get":
                    finds.append(("medium", f"[live] function {fn['fn']} allows any origin (CORS *)"))
            if fn["huge"]["status"] and fn["huge"]["status"] < 400:
                finds.append(("high", f"[live] function {fn['fn']} accepted a 120 KB body (needs an input cap)"))
    z = R / "zap.json"
    if z.exists():
        for site in json.loads(z.read_text()).get("site", []):
            for al in site.get("alerts", []):
                rc = int(al.get("riskcode", 0))
                if rc >= 1:
                    finds.append((["low", "low", "medium", "high"][rc], f"[live] OWASP ZAP: {al['name']} ({al.get('count', '?')} URLs)"))
    t = R / "testssl.json"
    if t.exists():
        for x in json.loads(t.read_text()):
            sev = x.get("severity", "")
            if sev in ("CRITICAL", "HIGH", "MEDIUM"):
                finds.append(({"CRITICAL": "critical", "HIGH": "high", "MEDIUM": "medium"}[sev], f"[live] TLS (testssl.sh): {x['id']}: {x.get('finding', '')[:100]}"))
    lj = R / "lychee.json"
    if lj.exists():
        d = json.loads(lj.read_text())
        for src, errs in (d.get("error_map") or d.get("fail_map") or {}).items():
            for e in errs:
                finds.append(("high", f"[live] broken link on {src.replace('https://kalpalabs.dpdns.org', '')}: {e.get('url', '')} ({str(e.get('status', ''))[:60]})"))
    finds.sort(key=lambda x: SEV[x[0]])
    cnt = {k: sum(1 for f in finds if f[0] == k) for k in SEV}
    lines.append(f"\n**Findings:** {cnt['critical']} critical, {cnt['high']} high, {cnt['medium']} medium, {cnt['low']} low\n")
    lines.append("## Findings, worst first\n")
    lines += [f"- **{s}** {t}" for s, t in finds]
    for t in targets:
        lines += table(load_pages(t), t)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
