"""SEO rows 22-25 (00-hq/design/SEO-CHECKS.md), from Akhil's "Fresh Website SEO Process" reel, 23 Dec 2026.

Called by test_seo.py's check_site(); kept in its own file so test_seo.py stays under the 300-line rule.
  22 unique titles and descriptions across public pages
  23 a site (brand) name: og:site_name on every public page, and on home equal to the WebSite schema name
  24 robots.txt does not shut out the search and AI-search crawlers (Googlebot, Bingbot, OAI-SearchBot, ...)
  25 every internal redirect in netlify.toml / _redirects lands on a page that exists (old URLs keep working)
"""
import json, re
from pathlib import Path

# Crawlers that put a site into search answers. Training-only bots (GPTBot, ClaudeBot, Google-Extended, CCBot) are
# left to each site's own choice; these ones decide whether people can find us at all.
SEARCH_BOTS = ("Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot",
               "Claude-User", "DuckDuckBot", "Applebot")


def robots_blocks(text, bot):
    """True when the robots.txt group that applies to `bot` disallows the whole site (`Disallow: /`)."""
    groups, agents, rules, last_was_agent = [], [], [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if not last_was_agent and agents:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(val.lower())
            last_was_agent = True
        elif key in ("allow", "disallow"):
            rules.append((key, val))
            last_was_agent = False
    if agents:
        groups.append((agents, rules))
    own = [r for a, r in groups if bot.lower() in a]
    chosen = own[0] if own else next((r for a, r in groups if "*" in a), [])
    whole = any(k == "disallow" and v == "/" for k, v in chosen)
    return whole and not any(k == "allow" and v == "/" for k, v in chosen)


def redirect_targets(folder):
    """(from, to, status) for internal redirects in netlify.toml and _redirects."""
    out = []
    toml = folder / "netlify.toml"
    if toml.exists():
        for block in toml.read_text(encoding="utf-8").split("[[redirects]]")[1:]:
            f = re.search(r'^\s*from\s*=\s*"([^"]+)"', block, re.M)
            t = re.search(r'^\s*to\s*=\s*"([^"]+)"', block, re.M)
            s = re.search(r'^\s*status\s*=\s*(\d+)', block, re.M)
            if f and t:
                out.append((f.group(1), t.group(1), int(s.group(1)) if s else 301))
    red = folder / "_redirects"
    if red.exists():
        for line in red.read_text(encoding="utf-8").splitlines():
            parts = line.split("#", 1)[0].split()
            if len(parts) >= 2:
                status = int(re.match(r"\d+", parts[2]).group()) if len(parts) > 2 and re.match(r"\d+", parts[2]) else 301
                out.append((parts[0], parts[1], status))
    return out


def target_exists(folder, to, route_ok):
    path = to.split("#")[0].split("?")[0]
    if not path.startswith("/") or path.startswith("//") or ":" in path or "*" in path:
        return True   # external, or a placeholder/splat rule: nothing on disk to check
    f = folder / path.lstrip("/")
    return path == "/" or f.exists() or f.with_suffix(".html").exists() or (f / "index.html").exists() or route_ok(path)


def check(folder, pages, route_ok=lambda p: False):
    """pages: {name: parsed Page} for PUBLIC pages only. Returns FAIL lines."""
    folder, out = Path(folder), []
    seen_t, seen_d = {}, {}
    for name, p in sorted(pages.items()):
        t, d = p.title.strip().lower(), p.meta.get("description", "").strip().lower()
        if t and t in seen_t:
            out.append(f"FAIL [22] {name}: same title as {seen_t[t]}")
        if d and d in seen_d:
            out.append(f"FAIL [22] {name}: same description as {seen_d[d]}")
        seen_t.setdefault(t, name)
        seen_d.setdefault(d, name)
    names = {n: p.meta.get("og:site_name", "").strip() for n, p in pages.items()}
    for n, s in sorted(names.items()):
        if not s:
            out.append(f"FAIL [23] {n}: missing og:site_name (the brand name search shows above the link)")
    # A product's own pages may carry its product name (Tab Lifeboat); the home page sets the site name below.
    home = pages.get("index.html")
    if home is not None and names.get("index.html"):
        site_names = []
        for block in home.ldjson:
            try:
                data = json.loads(block)
            except ValueError:
                continue   # row 10 already reports a broken block
            items = data.get("@graph", [data]) if isinstance(data, dict) else data
            site_names += [i.get("name") for i in items if isinstance(i, dict) and i.get("@type") == "WebSite"]
        if site_names and names["index.html"] not in site_names:
            out.append(f"FAIL [23] home WebSite name {site_names} should equal og:site_name {names['index.html']!r}")
    robots = folder / "robots.txt"
    if robots.exists():
        text = robots.read_text(encoding="utf-8")
        for bot in SEARCH_BOTS:
            if robots_blocks(text, bot):
                out.append(f"FAIL [24] robots.txt shuts out {bot} (people searching there can't find the site)")
    for frm, to, status in redirect_targets(folder):
        if status in (301, 302, 308) and not target_exists(folder, to, route_ok):
            out.append(f"FAIL [25] redirect {frm} -> {to} lands on a page that does not exist")
    return out
