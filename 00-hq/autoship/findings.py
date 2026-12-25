#!/usr/bin/env python3
"""Where autoship's evidence comes from: a tool's output lines, failing Lighthouse audits, top GitHub projects.
Split out of autoship.py (24 Dec 2026, one job per file). Standard library only."""
import datetime as dt, json, os, re, subprocess, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def run_lines(cmd, cwd=ROOT, timeout=300):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + "\n" + r.stderr).splitlines()
    except (OSError, subprocess.TimeoutExpired) as e:
        return [f"(could not run {cmd[1] if len(cmd) > 1 else cmd[0]}: {type(e).__name__})"]


def lighthouse_lines(path, limit=12, skip_categories=()):
    """Failing audits from one Lighthouse report (lhci collect on the live page, mobile): the strongest evidence we have.
    skip_categories: e.g. "seo" for a noindex app screen, whose SEO audits are wrong on purpose."""
    lhr = load(path)
    if not isinstance(lhr, dict) or "audits" not in lhr:
        return []
    skip = {r.get("id") for c in skip_categories for r in ((lhr.get("categories") or {}).get(c) or {}).get("auditRefs", [])}
    out = []
    for key, au in lhr["audits"].items():
        if key in skip:
            continue
        sc = au.get("score")
        if sc is None or sc >= 0.9 or au.get("scoreDisplayMode") not in ("binary", "numeric", "metricSavings"):
            continue
        where = []
        for item in ((au.get("details") or {}).get("items") or [])[:2]:
            node = item.get("node") if isinstance(item, dict) else None
            bit = (node or {}).get("snippet") or (item.get("url") if isinstance(item, dict) else "") or ""
            if bit:
                where.append(re.sub(r"\s+", " ", str(bit))[:90])
        line = f"lighthouse: {au.get('title', key)} (score {sc:.2f}) {au.get('displayValue', '')}".strip()
        out.append((sc, (line + (" at " + " ; ".join(where) if where else ""))[:260]))
    return [l for _, l in sorted(out)[:limit]]


def github_ideas(queries, token, fetch, n=3):
    """Top starred, recently active GitHub projects for a product (free search API; short queries, 2-3 words, find
    results). Returns 'owner/name (stars): description <url>' lines."""
    out = []
    for query in ([queries] if isinstance(queries, str) else queries):
        q = urllib.parse.quote(f"{query} stars:>200 pushed:>{(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=365)):%Y-%m-%d}")
        try:
            data = fetch(f"/search/repositories?q={q}&sort=stars&order=desc&per_page={n}", token)
        except Exception as e:  # search is a bonus; the checks still give evidence
            print(f"  github search skipped: {type(e).__name__}", file=sys.stderr)
            continue
        for r in (data or {}).get("items", [])[:n]:
            desc = re.sub(r"\s+", " ", (r.get("description") or "")[:140])
            line = f"{r['full_name']} ({r.get('stargazers_count', 0)} stars): {desc} {r['html_url']}"
            if line not in out:
                out.append(line)
    return out
