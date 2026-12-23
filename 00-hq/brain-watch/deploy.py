#!/usr/bin/env python3
"""Deploy brain-watch straight through the Cloudflare API (no wrangler; same reason as cf-timer/deploy.py, 10 Dec 2026).

Steps: make sure the D1 tables exist (schema.sql, all IF NOT EXISTS), upload worker.js + lib.js with the D1 binding, the
plain vars and the secrets BEAT_KEY / TELEGRAM_BOT_TOKEN / CEO_CHAT_ID, set the cron trigger, and turn on the Worker's
workers.dev address so the brain's box can send beats. Writes url=<https://...> to $GITHUB_OUTPUT. Prints status lines only,
never a token or key.
Env: CLOUDFLARE_API_TOKEN (Workers Scripts + D1 edit), CLOUDFLARE_ACCOUNT_ID, BEAT_KEY, TELEGRAM_BOT_TOKEN, CEO_CHAT_ID.
Run: python3 00-hq/brain-watch/deploy.py [--dry-run]
"""
import json, os, re, sys, tomllib, uuid, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = "https://api.cloudflare.com/client/v4"
SECRETS = ("BEAT_KEY", "TELEGRAM_BOT_TOKEN", "CEO_CHAT_ID")


def config(folder=HERE):
    t = tomllib.loads((folder / "wrangler.toml").read_text(encoding="utf-8"))
    d1 = t["d1_databases"][0]
    return {"name": t["name"], "main": t["main"], "date": t["compatibility_date"], "crons": t["triggers"]["crons"],
            "vars": t.get("vars", {}), "d1": {"binding": d1["binding"], "id": d1["database_id"]},
            "ai": (t.get("ai") or {}).get("binding"),
            "modules": sorted(p.name for p in folder.glob("*.js"))}


def metadata(cfg, env):
    b = [{"type": "d1", "name": cfg["d1"]["binding"], "id": cfg["d1"]["id"]}]
    b += [{"type": "ai", "name": cfg["ai"]}] if cfg.get("ai") else []
    b += [{"type": "plain_text", "name": k, "text": str(v)} for k, v in cfg["vars"].items()]
    b += [{"type": "secret_text", "name": k, "text": env[k]} for k in SECRETS if env.get(k)]
    return {"main_module": cfg["main"], "compatibility_date": cfg["date"], "bindings": b}


def multipart(cfg, env, folder=HERE):
    b = uuid.uuid4().hex
    parts = [("metadata", "metadata.json", "application/json", json.dumps(metadata(cfg, env)).encode())]
    parts += [(m, m, "application/javascript+module", (folder / m).read_bytes()) for m in cfg["modules"]]
    out = b""
    for name, fn, ctype, data in parts:
        out += (f'--{b}\r\nContent-Disposition: form-data; name="{name}"; filename="{fn}"\r\n'
                f"Content-Type: {ctype}\r\n\r\n").encode() + data + b"\r\n"
    return out + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


def call(method, path, token, body=None, ctype="application/json"):
    req = urllib.request.Request(API + path, data=body, method=method,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": ctype, "User-Agent": "kalpa-brain-watch-deploy"})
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


def account_subdomain(acc, tok, call, wanted):
    """The account's workers.dev subdomain; makes `wanted` when the account has none yet."""
    st, d = call("GET", f"/accounts/{acc}/workers/subdomain", tok)
    sub = (d.get("result") or {}).get("subdomain") if d.get("success") else None
    if sub:
        return sub
    if not re.fullmatch(r"[a-z0-9-]{3,40}", wanted):
        return None
    st, d = call("PUT", f"/accounts/{acc}/workers/subdomain", tok, json.dumps({"subdomain": wanted}).encode())
    return wanted if show(f"workers.dev subdomain {wanted} created", st, d) else None


def main(argv, env=os.environ, call=call, out=None):
    cfg = config()
    print(f"worker {cfg['name']}: modules {', '.join(cfg['modules'])}; crons {', '.join(cfg['crons'])}; "
          f"secrets present: {', '.join(k for k in SECRETS if env.get(k)) or 'none'}")
    if "--dry-run" in argv:
        return 0
    tok, acc = env.get("CLOUDFLARE_API_TOKEN", ""), env.get("CLOUDFLARE_ACCOUNT_ID", "")
    if not (tok and acc):
        print("CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID not set")
        return 1
    if len(env.get("BEAT_KEY", "")) < 24:
        print("BEAT_KEY missing or shorter than 24 characters")
        return 1
    stmts = [s.strip() for s in re.sub(r"--[^\n]*", "", (HERE / "schema.sql").read_text()).split(";") if s.strip()]
    for s in stmts:
        if not show("d1 schema", *call("POST", f"/accounts/{acc}/d1/database/{cfg['d1']['id']}/query", tok, json.dumps({"sql": s}).encode())):
            return 1
    base = f"/accounts/{acc}/workers/scripts/{cfg['name']}"
    # Cloudflare refuses cron triggers until the account has a workers.dev subdomain (error 10063, first deploy 23 Dec
    # 2026), so make sure one exists first. Free; the name comes from wrangler.toml [vars] SUBDOMAIN (default kalpalabs).
    sub = account_subdomain(acc, tok, call, cfg["vars"].get("SUBDOMAIN", "kalpalabs"))
    if not sub:
        print("No workers.dev subdomain and Cloudflare would not make one: open Workers & Pages once in the Cloudflare "
              "dashboard, then run this workflow again.")
        return 1
    body, ctype = multipart(cfg, env)
    if not show("upload", *call("PUT", base, tok, body, ctype)):
        return 1
    if not show("cron triggers", *call("PUT", base + "/schedules", tok, json.dumps([{"cron": c} for c in cfg["crons"]]).encode())):
        return 1
    if not show("workers.dev address on", *call("POST", base + "/subdomain", tok, json.dumps({"enabled": True, "previews_enabled": False}).encode())):
        return 1
    url = f"https://{cfg['name']}.{sub}.workers.dev"
    print(f"address: {url}")
    gh_out = out or env.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"url={url}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
