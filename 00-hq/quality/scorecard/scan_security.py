"""Kalpa site scorecard, security + backend pass on the LIVE site (22 Dec 2026). Read-only and gentle: one GET per page,
a fixed list of private paths that must NOT be served, and for each serverless function a GET, one malformed POST and
one oversized POST (no valid order is ever created, nothing is paid, no flood).

  python3 scan_security.py --base https://kalpalabs.dpdns.org --paths paths.txt --functions-dir DIR --out FILE

Checked against OWASP Secure Headers Project recommendations and the Kalpa engineering rows (CSP, HSTS, clickjacking,
status codes, error handling, secrets/debug exposure, CORS, input caps). TLS is graded separately by testssl.sh and
headers again by OWASP ZAP baseline in the workflow, so this file is not the only judge.
"""
import argparse
import json
import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path

NEED = {  # header -> rule it must meet (OWASP Secure Headers Project)
    "strict-transport-security": lambda v: "max-age=" in v and int(re.search(r"max-age=(\d+)", v).group(1)) >= 15552000,
    "content-security-policy": lambda v: "default-src" in v and "'unsafe-eval'" not in v and "frame-ancestors" in v,
    "x-content-type-options": lambda v: v.strip().lower() == "nosniff",
    "referrer-policy": lambda v: v.strip().lower() in ("no-referrer", "strict-origin-when-cross-origin", "same-origin", "strict-origin"),
    "permissions-policy": lambda v: "camera=()" in v or "camera=(self)" in v,  # (self): a page that uses its own camera
    "cross-origin-opener-policy": lambda v: "same-origin" in v,
}
LEAKY = ["/.git/config", "/.env", "/package.json", "/package-lock.json", "/netlify.toml", "/tests/", "/test_headers.py",
         "/LEGAL-PAGES.md", "/site.js.map", "/app.js.map", "/netlify/functions/chat.mjs", "/.netlify/state.json",
         "/lighthouserc.json", "/CLAUDE.md", "/README.md"]
STACK = re.compile(r"(\bat \S+ \(|\.m?js:\d+:\d+|Traceback|node_modules|process\.env|SyntaxError: Unexpected)", re.I)
CTX = ssl.create_default_context()


def req(url, method="GET", body=None, ctype=None):
    r = urllib.request.Request(url, method=method, data=body, headers={"User-Agent": "kalpa-scorecard/1"})
    if ctype:
        r.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(r, timeout=25, context=CTX) as f:
            return f.status, {k.lower(): v for k, v in f.headers.items()}, f.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read(4000).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return None, {}, str(e)[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--paths", required=True)
    ap.add_argument("--functions-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    base = a.base.rstrip("/")
    out = {"headers": [], "leaky_paths": [], "functions": []}
    for p in [x.strip() for x in Path(a.paths).read_text().splitlines() if x.strip()]:
        st, h, _ = req(base + p)
        miss = [k for k, ok in NEED.items() if k not in h or not ok(h[k])]
        out["headers"].append({"path": p, "status": st, "missing_or_weak": miss,
                               "server_tells": {k: h[k] for k in ("server", "x-powered-by") if k in h},
                               "set_cookie_flags_ok": all(("secure" in c.lower() and "httponly" in c.lower())
                                                          for c in h.get("set-cookie", "").split(",") if c.strip()) if "set-cookie" in h else None})
    for p in LEAKY:
        st, _, body = req(base + p)
        out["leaky_paths"].append({"path": p, "status": st, "served": st == 200 and not body.lstrip().lower().startswith("<!doctype html")})
    for f in sorted(Path(a.functions_dir).glob("*.mjs")):
        name = f.stem
        u = f"{base}/.netlify/functions/{name}"
        row = {"fn": name}
        for label, method, body, ct in (("get", "GET", None, None), ("bad_json", "POST", b"{not json", "application/json"),
                                        ("huge", "POST", b'{"x":"' + b"A" * 120000 + b'"}', "application/json")):
            st, h, txt = req(u, method, body, ct)
            row[label] = {"status": st, "stack_or_secret_leak": bool(STACK.search(txt)),
                          "cors": h.get("access-control-allow-origin"), "server_error": st is not None and st >= 500}
        out["functions"].append(row)
    Path(a.out).write_text(json.dumps(out, indent=1))
    bad = sum(1 for x in out["leaky_paths"] if x["served"]) + sum(
        1 for f in out["functions"] for k in ("get", "bad_json", "huge") if f[k]["stack_or_secret_leak"] or f[k]["server_error"])
    print(f"security pass written; {bad} hard findings")


if __name__ == "__main__":
    main()
