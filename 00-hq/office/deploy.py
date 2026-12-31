#!/usr/bin/env python3
"""Puts the private office page on Cloudflare's free plan, through the same API steps as brain-watch (no wrangler, no site deploy).
Run by office.yml only when Akhil has said go. The door address goes to his private Telegram chat and is never printed.
Env: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, TELEGRAM_BOT_TOKEN, CEO_CHAT_ID, DOOR, BRAIN_KEY.   [--dry-run]"""
import importlib.util, json, os, re, subprocess, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bw_deploy", HERE.parent / "brain-watch/deploy.py")
bw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bw)
bw.SECRETS = ("DOOR", "BRAIN_KEY", "TELEGRAM_BOT_TOKEN", "CEO_CHAT_ID")


def tell(env, text):
    req = urllib.request.Request(f"https://api.telegram.org/bot{env['TELEGRAM_BOT_TOKEN']}/sendMessage", headers={"Content-Type": "application/json"},
                                 data=json.dumps({"chat_id": env["CEO_CHAT_ID"], "text": text, "link_preview_options": {"is_disabled": True}}).encode())
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status == 200


def main(argv, env=os.environ, call=bw.call, tell=tell):
    subprocess.run(["node", str(HERE / "build.mjs")], check=True)
    cfg = bw.config(HERE)
    print(f"worker {cfg['name']}: {', '.join(cfg['modules'])}; secrets present: {', '.join(k for k in bw.SECRETS if env.get(k)) or 'none'}")
    if "--dry-run" in argv:
        return 0
    lost = [k for k in ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", *bw.SECRETS) if not env.get(k)]
    if lost or len(env["DOOR"]) < 16 or len(env["BRAIN_KEY"]) < 32:
        print("::error::missing or too short:", ", ".join(lost) or "DOOR or BRAIN_KEY")
        return 1
    tok, acc = env["CLOUDFLARE_API_TOKEN"], env["CLOUDFLARE_ACCOUNT_ID"]
    for s in filter(None, (x.strip() for x in re.sub(r"--[^\n]*", "", (HERE / "schema.sql").read_text()).split(";"))):
        if not bw.show("new table", *call("POST", f"/accounts/{acc}/d1/database/{cfg['d1']['id']}/query", tok, json.dumps({"sql": s}).encode())):
            return 1
    base, (body, ctype) = f"/accounts/{acc}/workers/scripts/{cfg['name']}", bw.multipart(cfg, env, HERE)
    if not bw.show("upload", *call("PUT", base, tok, body, ctype)):
        return 1
    if not bw.show("address on", *call("POST", base + "/subdomain", tok, json.dumps({"enabled": True, "previews_enabled": False}).encode())):
        return 1
    sub = bw.account_subdomain(acc, tok, call, cfg["vars"]["SUBDOMAIN"])
    if not sub:
        return 1
    url = f"https://{cfg['name']}.{sub}.workers.dev/door/{env['DOOR']}"
    return 0 if tell(env, f"Your private office page is ready: the CEO Room and the Kingdom.\n\nOpen this once on each device, then tap Send me a link:\n{url}\n\nKeep this address to yourself.") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
