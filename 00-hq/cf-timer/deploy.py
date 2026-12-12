#!/usr/bin/env python3
"""Deploy cf-timer straight through the Cloudflare API (no wrangler), 10 Dec 2026.

Why: `wrangler deploy` stopped at GET .../workers/scripts/<name>/deployments with "No access to the specified
resource", although the same token can list the account's Workers. This uses only three calls, each needing only
"Workers Scripts: Edit": upload the script (PUT /workers/scripts/<name>), set its cron triggers (PUT .../schedules),
and, when CF_GH_TOKEN is set, store it as the Worker secret GH_TOKEN (PUT .../secrets). The crons are read from
wrangler.toml so the two never drift. Prints status lines only, never a token.
Env: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, optional CF_GH_TOKEN. Run: python3 00-hq/cf-timer/deploy.py [--dry-run]
"""
import json, os, sys, tomllib, uuid, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = "https://api.cloudflare.com/client/v4"


def config(folder=HERE):
    t = tomllib.loads((folder / "wrangler.toml").read_text(encoding="utf-8"))
    return {"name": t["name"], "main": t["main"], "date": t["compatibility_date"], "crons": t["triggers"]["crons"],
            "modules": sorted(p.name for p in folder.glob("*.js") if p.name != "test.mjs")}


def multipart(cfg, folder=HERE):
    """Body for the script upload: metadata JSON + every .js module of the folder."""
    b = uuid.uuid4().hex
    meta = {"main_module": cfg["main"], "compatibility_date": cfg["date"], "keep_bindings": ["secret_text"]}
    parts = [("metadata", "metadata.json", "application/json", json.dumps(meta).encode())]
    parts += [(m, m, "application/javascript+module", (folder / m).read_bytes()) for m in cfg["modules"]]
    out = b""
    for name, fn, ctype, data in parts:
        out += (f'--{b}\r\nContent-Disposition: form-data; name="{name}"; filename="{fn}"\r\n'
                f"Content-Type: {ctype}\r\n\r\n").encode() + data + b"\r\n"
    return out + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


def call(method, path, token, body=None, ctype="application/json"):
    req = urllib.request.Request(API + path, data=body, method=method,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": ctype, "User-Agent": "kalpa-cf-timer-deploy"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except ValueError:
            return e.code, {}


def show(step, status, d):
    err = (d.get("errors") or [{}])[0]
    print(f"{step}: HTTP {status} {'ok' if d.get('success') else 'FAIL'} {err.get('code', '')} {str(err.get('message', ''))[:150]}")
    return bool(d.get("success"))


def main(argv, env=os.environ, call=call):
    cfg = config()
    print(f"worker {cfg['name']}: modules {', '.join(cfg['modules'])}; crons {', '.join(cfg['crons'])}")
    if "--dry-run" in argv:
        return 0
    tok, acc = env.get("CLOUDFLARE_API_TOKEN", ""), env.get("CLOUDFLARE_ACCOUNT_ID", "")
    if not (tok and acc):
        print("CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID not set")
        return 1
    base = f"/accounts/{acc}/workers/scripts/{cfg['name']}"
    body, ctype = multipart(cfg)
    if not show("upload", *call("PUT", base, tok, body, ctype)):
        return 1
    sched = json.dumps([{"cron": c} for c in cfg["crons"]]).encode()
    if not show("cron triggers", *call("PUT", base + "/schedules", tok, sched)):
        return 1
    gh = env.get("CF_GH_TOKEN", "")
    if gh:
        sec = json.dumps({"name": "GH_TOKEN", "text": gh, "type": "secret_text"}).encode()
        if not show("GH_TOKEN secret", *call("PUT", base + "/secrets", tok, sec)):
            return 1
    else:
        print("CF_GH_TOKEN not set: the n8n ping runs, the GitHub workflow starts wait for it")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
