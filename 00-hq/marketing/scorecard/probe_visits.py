"""Pull-request probe (25 Dec 2026): why Netlify answers HTTP 400 to the scorecard's site-visits read. Tries the read a
few ways and prints only each try's HTTP status and item count, never a token or a visitor detail."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scorecard as sc  # noqa: E402

tok = os.environ.get("NETLIFY_AUTH_TOKEN", "")
if not tok:
    sys.exit(print("no Netlify token in this run") or 0)
now = int(time.time() * 1000)
print("token kind:", tok[:3] if tok[:3] in ("nfp", "nfu", "nfo", "nfc") else "older style (no nf prefix)")  # a public prefix only
F = [{"field": "UserAgentCategory", "op": "=", "value": "browser"}, {"field": "ContentType", "op": "=", "value": "text/html"}]
TRIES = {"as now": (86_400_000, 100, F, {}), "23 h window": (82_800_000, 100, F, {}), "10 per page": (82_800_000, 10, F, {}),
         "no filters": (82_800_000, 10, None, {}), "no User-Agent": (82_800_000, 10, F, {"User-Agent": ""}),
         "as the Netlify MCP": (82_800_000, 10, F, {"User-Agent": "netlify-mcp"}),
         "site check": None}
for name, t in TRIES.items():
    if t is None:
        url, body = f"https://api.netlify.com/api/v1/sites/{sc.SITE_ID}", None
    else:
        back, per, filt, extra = t
        q = {"name": "user_agents", "page": 1, "per_page": per, **({"filters": filt} if filt else {})}
        url = sc.NETLIFY.format(site=sc.SITE_ID) + "?" + urllib.parse.urlencode({"from_ts": now - back, "to_ts": now})
        body = json.dumps({"data": [{"attributes": {"queries": [q]}}]}).encode()
    h = {"Authorization": f"Bearer {tok}", "User-Agent": "kalpa-scorecard/1.0", "Content-Type": "application/json"}
    h.update(t[3] if t else {})
    req = urllib.request.Request(url, body, method="POST" if body else "GET", headers={k: v for k, v in h.items() if v})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            raw = json.loads(r.read())
            n = len(raw["data"][0]["attributes"]["items"]) if body else "ok"
            print(f"{name}: HTTP {r.status}, items {n}")
    except urllib.error.HTTPError as e:
        print(f"{name}: HTTP {e.code} {e.read()[:120].decode('utf-8', 'replace')!r}")
    except Exception as e:  # noqa: BLE001
        print(f"{name}: {type(e).__name__}")
