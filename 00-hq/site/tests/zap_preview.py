#!/usr/bin/env python3
"""A313: OWASP ZAP baseline scan of our own preview builds, never production.

    python3 00-hq/site/tests/zap_preview.py serve            # build BotBhai + JobCard, serve on 127.0.0.1:8601/8602 with their netlify.toml headers (blocks)
    python3 00-hq/site/tests/zap_preview.py report DIR        # read DIR/<id>.json (ZAP -J output), write the table into each world's design/load-pen-test.md
                                                             # exit 1 if any High alert, 2 if a report is missing

The ZAP container (ghcr.io/zaproxy/zaproxy:stable, Apache-2.0, run unmodified in zap-preview.yml) does the scanning;
this file only serves the sites and judges the reports. Headers are the ones netlify.toml makes the host send,
minus HSTS and upgrade-insecure-requests, which only mean something on https.
"""
import datetime, http.server, importlib.util, json, pathlib, re, sys, threading, functools

ROOT = pathlib.Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("test_headers", ROOT / "00-hq/site/test_headers.py")
TH = importlib.util.module_from_spec(spec); spec.loader.exec_module(TH)

# id, name, folder served, netlify.toml, port, report file
TARGETS = [
    ("botbhai", "BotBhai", "01-botbhai/botbhai/web/dist", "01-botbhai/botbhai/netlify.toml", 8601, "01-botbhai/design/load-pen-test.md"),
    ("jobcard", "JobCard", "02-jobcard/web", "02-jobcard/netlify.toml", 8602, "02-jobcard/design/load-pen-test.md"),
]
RISK = {"0": "Info", "1": "Low", "2": "Medium", "3": "High"}
START, END = "<!-- zap:start -->", "<!-- zap:end -->"
# Medium+ alerts read by a person: accepted with a reason, or the roadmap item that fixes them. New ones show "NEW: triage".
TRIAGE = {
    "CSP: Wildcard Directive": "accepted: img-src https: shows customers' own photo links",
    "CSP: style-src unsafe-inline": "accepted: style=\"\" attributes only; scripts never inline (netlify.toml note)",
    "CSP: Failure to Define Directive with No Fallback": "accepted (A424): frame-ancestors 'self' https: is set, ZAP still flags the https: source; any client site must frame the chat page, owner pages send 'none'",
    "Missing Anti-clickjacking Header": "fix A424: CSP frame-ancestors on every page; owner pages DENY",
    "Sub Resource Integrity Attribute Missing": "accepted (A424): Google Fonts now self-hosted; left: the widget embed snippet shown as text in app.js (widget.js changes each deploy, so no fixed hash)",
}


def pairs(rules, path):
    """Every (header, value) the matching netlify.toml rules send. A header set by two rules (BotBhai's /* CSP plus the
    owner pages' frame-ancestors CSP) is sent twice, as Netlify does; the browser enforces both policies."""
    out = []
    for pat, vals in rules:
        if re.match("^" + re.escape(pat).replace(r"\*", ".*") + "$", path):
            out += [(k, v) for k, v in vals.items() if (k, v) not in out]
    return out


def local(k, v):
    """Header as sent on plain http://127.0.0.1: no HSTS, no upgrade-insecure-requests (both only mean something on https)."""
    if k == "strict-transport-security":
        return None
    if k == "content-security-policy":
        v = "; ".join(p.strip() for p in v.split(";") if p.strip() != "upgrade-insecure-requests")
    return v


def handler(folder, rules):
    class H(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):
            path = self.path.split("?")[0].split("#")[0]
            for k, v in pairs(rules, path):
                if (v := local(k, v)) is not None:
                    self.send_header(k, v)
            super().end_headers()
        def log_message(self, *a): pass
    return functools.partial(H, directory=str(folder))


def serve(port_shift=0, block=True):
    import subprocess
    subprocess.check_call([sys.executable, "build.py"], cwd=ROOT / "01-botbhai/botbhai", stdout=subprocess.DEVNULL)
    subprocess.check_call(["node", "web/build.mjs"], cwd=ROOT / "02-jobcard", stdout=subprocess.DEVNULL)
    servers = []
    for tid, name, folder, toml, port, _ in TARGETS:
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", port + port_shift), handler(ROOT / folder, TH.netlify_rules(toml)))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        print(f"{tid} http://127.0.0.1:{srv.server_port}/", flush=True)
    if block:
        threading.Event().wait()
    return servers


def alerts(report):
    """ZAP -J report → list of (risk name, riskcode int, alert name, plugin id, instance count)."""
    out = []
    for site in report.get("site", []):
        for a in site.get("alerts", []):
            code = str(a.get("riskcode", "0"))
            n = a.get("count") or len(a.get("instances", []))
            out.append((RISK.get(code, "Info"), int(code) if code.isdigit() else 0, a.get("alert") or a.get("name", "?"),
                        str(a.get("pluginid", "")), int(n)))
    return sorted(out, key=lambda r: (-r[1], r[2]))


def table(name, rows, version, when):
    cell = lambda s: re.sub(r"[|\n\r`]", " ", str(s))[:120]  # report text is outside data: no table breaks, no code spans
    counts = {r: sum(1 for x in rows if x[0] == r) for r in ("High", "Medium", "Low", "Info")}
    lines = [START, f"## OWASP ZAP baseline scan, {when} (preview build on localhost, ZAP {cell(version)})", "",
             "Run: Actions → `zap-preview` (manual), `python3 00-hq/site/tests/zap_preview.py serve` + ZAP container "
             "`zap-baseline.py`; any High fails the run.", "",
             f"**{name}: High {counts['High']} · Medium {counts['Medium']} · Low {counts['Low']} · Info {counts['Info']}**", ""]
    if rows:
        lines += ["| Risk | Alert | Plugin | URLs | Roadmap |", "|---|---|---|---|---|"]
        lines += [f"| {r} | {cell(a)} | {cell(p)} | {n} | {cell(TRIAGE.get(a, 'NEW: triage')) if c >= 2 else 'not needed (Low/Info)'} |"
                  for r, c, a, p, n in rows]
    else:
        lines.append("No alerts.")
    return "\n".join(lines + [END])


def write(md_path, block):
    p = ROOT / md_path
    text = p.read_text()
    if START in text:
        text = text[:text.index(START)] + block + text[text.index(END) + len(END):]
    else:
        # replace the old "not run yet" section if present, else append
        text = re.sub(r"## OWASP ZAP baseline scan\n.*?(?=\n## |\Z)", "", text, flags=re.S).rstrip() + "\n\n" + block + "\n"
    p.write_text(text)


def report(folder, when=None):
    when = when or datetime.date.today().isoformat()
    worst, missing = 0, 0
    for tid, name, *_, md in TARGETS:
        f = pathlib.Path(folder) / f"{tid}.json"
        if not f.exists():
            print(f"{name}: MISSING {f}"); missing += 1; continue
        data = json.loads(f.read_text())
        rows = alerts(data)
        write(md, table(name, rows, data.get("@version", "?"), when))
        high = [r for r in rows if r[1] >= 3]
        print(f"{name}: {len(rows)} alerts, High {len(high)}" + "".join(f"\n  HIGH {r[2]} ({r[3]})" for r in high))
        worst = max(worst, 1 if high else 0)
    return 2 if missing else worst


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "serve":
        serve()
    elif cmd == "report" and len(sys.argv) > 2:
        sys.exit(report(sys.argv[2]))
    else:
        print(__doc__); sys.exit(64)
