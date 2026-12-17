"""Tell Bing (and the other IndexNow engines: Yandex, Seznam, Naver; Bing also feeds DuckDuckGo and ChatGPT search) which
kalpalabs.dpdns.org pages exist, right after a deploy (17 Dec 2026). Free, no account: the key is the public file
00-hq/site/<key>.txt, which must be live on the site first (indexnow.org/documentation). Google does not use IndexNow;
for Google the sitemap goes in Search Console (Akhil's one-time laptop step).

  python3 00-hq/tools/indexnow.py            # reads 00-hq/site/sitemap.xml, checks the key file is live, then submits
"""
import json, pathlib, re, sys, urllib.request

SITE = pathlib.Path(__file__).resolve().parents[1] / "site"
HOST = "kalpalabs.dpdns.org"
ENDPOINT = "https://api.indexnow.org/indexnow"


def key() -> str:
    keys = [p.stem for p in SITE.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem) and p.read_text().strip() == p.stem]
    if len(keys) != 1:
        raise SystemExit(f"expected exactly one IndexNow key file in {SITE}, found {len(keys)}")
    return keys[0]


def urls() -> list[str]:
    locs = re.findall(r"<loc>([^<]+)</loc>", (SITE / "sitemap.xml").read_text(encoding="utf-8"))
    return [u for u in locs if u.startswith(f"https://{HOST}/")][:10000]


def body(k: str, us: list[str]) -> dict:
    return {"host": HOST, "key": k, "keyLocation": f"https://{HOST}/{k}.txt", "urlList": us}


def main(get=urllib.request.urlopen) -> int:
    k = key()
    try:
        with get(f"https://{HOST}/{k}.txt", timeout=20) as r:
            live = r.read().decode().strip() == k
    except Exception as e:  # noqa: BLE001
        live, why = False, str(e)[:120]
    if not live:
        print("key file is not live yet (deploy the site first); nothing submitted")
        return 0
    us = urls()
    req = urllib.request.Request(ENDPOINT, data=json.dumps(body(k, us)).encode(), method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    with get(req, timeout=30) as r:
        print(f"IndexNow: {len(us)} URLs submitted, HTTP {r.status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
