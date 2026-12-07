"""A179: Nuclei (MIT, projectdiscovery/nuclei) scan of our OWN sites only.

  python3 00-hq/tools/nuclei_scan.py target <site name or url>   -> prints the URL, exit 2 if not allowed
  python3 00-hq/tools/nuclei_scan.py report <out.jsonl> <site> <url> <report.md>   -> exit 1 on medium+
  python3 00-hq/tools/nuclei_scan.py waitup <site or url>   -> waits (backoff, max ~12 min) until it answers; exit 1 if never

The allow-list (00-hq/audit/nuclei/allow-list.json) is the only place a scan target can come from.
Run by .github/workflows/nuclei.yml (manual, and before each Depth tick A87-A94).
"""
import html, json, os, sys
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
ALLOW_FILE = os.path.join(HERE, "..", "audit", "nuclei", "allow-list.json")
FAIL_AT = {"medium", "high", "critical"}
ORDER = ["critical", "high", "medium", "low", "info", "unknown"]


def load_allow(path=ALLOW_FILE):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["sites"]


def target(t, allow):
    """Return the URL to scan, or raise ValueError if it is not one of our allow-listed sites."""
    t = (t or "").strip()
    if t in allow:
        return allow[t]
    if not t or any(c.isspace() for c in t) or ".." in t:
        raise ValueError("not allowed: %r" % t)
    u = urlsplit(t)
    if u.scheme != "https" or u.username or u.password or u.port:
        raise ValueError("not allowed: %r" % t)
    for base in allow.values():
        b = urlsplit(base)
        if u.hostname == b.hostname and (u.path or "/").startswith(b.path or "/"):
            return t
    raise ValueError("not allowed: %r" % t)


def _cell(s):
    return html.escape(str(s), quote=False).replace("|", "\\|").replace("`", "'").replace("\n", " ")[:200]


def report(jsonl, site, url, date):
    """Markdown report + fail flag (True if any medium+ finding, or the scan left no output file)."""
    head = "# Nuclei scan · %s · %s\n\nTarget: %s  \nScanner: Nuclei v3 default templates (MIT), " \
           "gentle settings (rate limit, no intrusive/dos/fuzz tags, no out-of-band calls).\n\n" % (_cell(site), date, _cell(url))
    if not os.path.exists(jsonl):
        return head + "**FAIL**: the scan did not finish (no output file).\n", True
    rows, bad = [], 0
    with open(jsonl, encoding="utf-8", errors="replace") as f:
        for raw in f:
            if not raw.strip():
                continue
            try:
                d = json.loads(raw)
                sev = str(d["info"]["severity"]).lower()
                rows.append((sev if sev in ORDER else "unknown", d["template-id"], d["info"].get("name", ""),
                             d.get("matched-at", "")))
            except (ValueError, KeyError, TypeError):
                bad += 1
    rows.sort(key=lambda r: ORDER.index(r[0]))
    fail = any(r[0] in FAIL_AT for r in rows)
    out = head + ("**FAIL**: medium or higher findings below; fix them before ticking.\n\n" if fail else
                  "**PASS**: nothing medium or higher.\n\n")
    if rows:
        out += "| Severity | Template | Name | Where |\n|---|---|---|---|\n"
        out += "".join("| %s | %s | %s | %s |\n" % tuple(_cell(c) for c in r) for r in rows)
    else:
        out += "No findings.\n"
    if bad:
        out += "\n%d unreadable output lines skipped.\n" % bad
    return out, fail


MIN_TEMPLATES = 100


def check_log(text, minimum=MIN_TEMPLATES):
    """'' if the scan really ran; else why not (A179: 0 or 1 template = fake pass).
    A log split by '== part <name> ==' lines (run #5: one long scan ran out of host-error
    budget) passes only if every part ran and kept the host answering, and the parts add up."""
    import re
    parts = re.split(r"^== part (\S+) ==$", text, flags=re.M)
    named = list(zip(parts[1::2], parts[2::2])) if len(parts) > 1 else [("", text)]
    total = 0
    for name, body in named:
        tag = f"{name}: " if name else ""
        if re.search(r"Skipped .* unresponsive", body):
            return tag + "scan incomplete: site stopped answering"
        runs = [int(x) for x in re.findall(r"Executing (\d+) (?:signed )?templates", body)]
        if not runs or runs[-1] == 0:
            return tag + "no templates ran"
        total += runs[-1]
    if total < minimum:
        return f"only {total} templates ran (need {minimum}+)"
    return ""


def _get(url):
    import urllib.request, urllib.error
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "kalpa-nuclei-waitup"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def wait_up(url, tries=8, first=30, cap=120, fetch=_get, sleep=None):
    """True once the site answers (any status below 429 or a 4xx other than 429).
    Run #6 (7 Dec): Netlify stopped answering the runner after ~1,100 requests, so the
    next parts were skipped; each part now starts only after the host is back."""
    import time
    sleep = sleep or time.sleep
    wait = first
    for i in range(tries):
        try:
            code = fetch(url)
            if code < 500 and code != 429:
                return True
        except OSError:
            pass
        if i < tries - 1:
            sleep(wait)
            wait = min(wait * 2, cap)
    return False


def main(argv):
    if len(argv) == 2 and argv[0] == "checklog":
        with open(argv[1], encoding="utf-8", errors="replace") as f:
            why = check_log(f.read())
        print(why or "scan ran", file=sys.stderr if why else sys.stdout)
        return 1 if why else 0
    if len(argv) >= 2 and argv[0] == "target":
        try:
            print(target(argv[1], load_allow()))
            return 0
        except ValueError as e:
            print(e, file=sys.stderr)
            return 2
    if len(argv) == 2 and argv[0] == "waitup":
        try:
            url = target(argv[1], load_allow())
        except ValueError as e:
            print(e, file=sys.stderr)
            return 2
        ok = wait_up(url)
        print(f"{url} answers" if ok else f"{url} did not answer after ~12 min",
              file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    if len(argv) == 5 and argv[0] == "report":
        import datetime as dt
        md, fail = report(argv[1], argv[2], argv[3], dt.date.today().isoformat())
        with open(argv[4], "w", encoding="utf-8") as f:
            f.write(md)
        print(md.splitlines()[4] if len(md.splitlines()) > 4 else md)
        return 1 if fail else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
