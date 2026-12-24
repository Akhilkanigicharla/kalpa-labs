"""Which Instagram API the autopilot talks to (24 Dec 2026). Standard library only.

Meta's migration guide (developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/
migration-guide, last updated 11 Nov 2026, read 24 Dec 2026): "Newly created apps can't set up the Instagram API with
Instagram Login." New apps use the Instagram API with Unified Login:
  * host graph.facebook.com (Instagram Login used graph.instagram.com)
  * a Business Integration System User access token (not the 60-day Instagram User token), so the Monday
    ig_refresh_token job does not apply; the configuration preview in the app dashboard shows its expiry
  * the Instagram account id comes from GET /me/assigned_instagram_accounts (Instagram Login returned it with the token)
  * publishing: POST {host}/{ig-user-id}/media, then /media_publish; the daily limit at /content_publishing_limit
Our brand app is new, so Unified Login is the default. IG_LOGIN=instagram keeps the old path, only for an app made before
the change that still has the old token.

  python3 ig_login.py --whoami     # read-only: lists the Instagram accounts the IG_ACCESS_TOKEN may post to
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request

VERSION = "v23.0"  # same Graph API version as the Facebook Page poster; Meta lists no end date for it yet
UNIFIED = f"https://graph.facebook.com/{VERSION}"
LEGACY = f"https://graph.instagram.com/{VERSION}"
LEGACY_REFRESH = ("https://graph.instagram.com/refresh_access_token", "ig_refresh_token")


def legacy(env) -> bool:
    return str(env.get("IG_LOGIN", "")).strip().lower() == "instagram"


def host(env) -> str:
    """Base URL for the Instagram account's own endpoints."""
    return LEGACY if legacy(env) else UNIFIED


def account(env) -> str:
    """Base URL for this account: {host}/{IG_USER_ID}."""
    uid = str(env.get("IG_USER_ID", "")).strip()
    if not uid.isdigit():
        raise RuntimeError("IG_USER_ID must be the numeric Instagram account id (run: python3 ig_login.py --whoami)")
    return f"{host(env)}/{uid}"


def refresh_job(env) -> dict:
    """The Monday refresh job for the Instagram token: only the old Instagram Login token is refreshed this way."""
    return {"IG_ACCESS_TOKEN": LEGACY_REFRESH} if legacy(env) else {}


def whoami(env, get=None) -> list[dict]:
    """The Instagram accounts this token may post to: [{'id', 'username'}]. Read-only."""
    token = env.get("IG_ACCESS_TOKEN", "")
    if not token:
        raise RuntimeError("IG_ACCESS_TOKEN is not set")
    path = "/me" if legacy(env) else "/me/assigned_instagram_accounts"
    url = host(env) + path + "?" + urllib.parse.urlencode({"fields": "id,username", "access_token": token})
    if get is None:
        def get(u):
            with urllib.request.urlopen(u, timeout=20) as r:
                return json.load(r)
    r = get(url)
    rows = r.get("data") if isinstance(r, dict) and "data" in r else [r]
    return [{"id": str(x.get("id")), "username": x.get("username")} for x in rows if isinstance(x, dict) and x.get("id")]


if __name__ == "__main__":
    if sys.argv[1:] == ["--whoami"]:
        try:
            for a in whoami(os.environ):
                print(f"{a['username']}: {a['id']}  (put this number in the IG_USER_ID secret)")
        except Exception as e:  # noqa: BLE001  never print the token
            print("could not read the accounts:", str(e).replace(os.environ.get("IG_ACCESS_TOKEN", "") or "\0", "[token]"))
            sys.exit(1)
    else:
        print(__doc__)
