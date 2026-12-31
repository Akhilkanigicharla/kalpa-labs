"""A522 part 3 (from A520 and the 23 Dec reel, A546): is vercel-labs/agent-browser cheaper than Playwright for a
390 px tap sweep? Serves 00-hq/site locally (nothing deployed, never logged in, CLAUDE.md rule 12), opens each page at
390 x 844 in both tools and compares what an agent would have to read: agent-browser `snapshot -i` (its recommended
mode) and `snapshot` (full tree) against Playwright's ARIA snapshot of the same page (what @playwright/mcp shows).
Tokens are estimated as characters / 4, the same for both. Keep rule (ROADMAP A522): keep agent-browser only if
`snapshot -i` needs at least 30% fewer tokens than Playwright over all pages.

Runs in GitHub Actions only (.github/workflows/agent-browser-trial.yml), never on Akhil's PC (rule 2).
Run: python3 00-hq/tools/agent_browser_trial.py [--md out.md]"""
import functools, http.server, json, pathlib, subprocess, sys, threading

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "00-hq/site"
PAGES = ["/", "/kits/", "/botbhai/", "/chat-vault/", "/privacy.html", "/refunds.html"]
KEEP_IF_SAVING = 0.30


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def ab(*args):
    """One agent-browser command; returns its stdout (what the agent would read)."""
    r = subprocess.run(["agent-browser", *args], capture_output=True, text=True, timeout=90)
    if r.returncode != 0:
        raise RuntimeError(f"agent-browser {' '.join(args)} failed: {r.stderr.strip()[:300]}")
    return r.stdout


def tokens(text):
    return (len(text) + 3) // 4


def verdict(rows):
    pw = sum(r["playwright"] for r in rows)
    abi = sum(r["ab_interactive"] for r in rows)
    saving = 1 - abi / pw if pw else 0.0
    return saving, saving >= KEEP_IF_SAVING


def measure(base):
    from playwright.sync_api import sync_playwright
    rows = []
    ab("set", "viewport", "390", "844")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        for path in PAGES:
            url = base + path
            ab("open", url)
            ab_i, ab_full = ab("snapshot", "-i"), ab("snapshot")
            page.goto(url, wait_until="load")
            pw = page.locator("body").aria_snapshot()
            rows.append({"page": path, "ab_interactive": tokens(ab_i), "ab_full": tokens(ab_full), "playwright": tokens(pw)})
        browser.close()
    ab("close")
    return rows


def report(rows):
    saving, keep = verdict(rows)
    out = ["| Page | agent-browser `snapshot -i` | agent-browser full | Playwright ARIA |", "|---|---|---|---|"]
    out += [f"| {r['page']} | {r['ab_interactive']} | {r['ab_full']} | {r['playwright']} |" for r in rows]
    out.append(f"| **All** | {sum(r['ab_interactive'] for r in rows)} | {sum(r['ab_full'] for r in rows)} | "
               f"{sum(r['playwright'] for r in rows)} |")
    out.append("")
    out.append(f"Tokens are characters / 4. `snapshot -i` saving vs Playwright: {saving:.0%}. "
               f"Keep rule {KEEP_IF_SAVING:.0%}: **{'KEEP' if keep else 'DROP'}**.")
    return "\n".join(out)


def _self_test():
    rows = [{"page": "/", "ab_interactive": 60, "ab_full": 200, "playwright": 100}]
    assert verdict(rows) == (0.4, True)
    rows[0]["ab_interactive"] = 80
    s, keep = verdict(rows)
    assert abs(s - 0.2) < 1e-9 and not keep
    assert tokens("abcd") == 1 and tokens("abcde") == 2
    assert "DROP" in report(rows)


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        _self_test(); print("agent_browser_trial: self-test ok"); sys.exit(0)
    srv, base = serve()
    try:
        rows = measure(base)
    finally:
        srv.shutdown()
    text = report(rows)
    print(text)
    print(json.dumps(rows))
    if "--md" in sys.argv:
        pathlib.Path(sys.argv[sys.argv.index("--md") + 1]).write_text(text + "\n", encoding="utf-8")
