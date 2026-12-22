"""Sends a dry-run campaign preview to Akhil's private Telegram chat: carousel slides, the reel, and the lead list.

Only Akhil's own chat (CEO_CHAT_ID) is ever used, through the marketing cards bot. Nothing goes to a channel, a lead or a
customer; every message says DRY RUN. Used by .github/workflows/sales-studio.yml.

    python3 00-hq/studio/preview.py --title "..." --carousel DIR --reel FILE.mp4 --leads leads.csv [--top 10]
"""
from __future__ import annotations

import argparse
import csv
import json
import mimetypes
import os
import sys
import urllib.request
import uuid

TG = "https://api.telegram.org/bot{token}/{method}"


def multipart(fields: dict, files: dict) -> tuple[bytes, str]:
    b = uuid.uuid4().hex
    out = bytearray()
    for k, v in fields.items():
        out += f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
    for k, path in files.items():
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        out += (f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{os.path.basename(path)}\"\r\n"
                f"Content-Type: {ctype}\r\n\r\n").encode()
        out += open(path, "rb").read() + b"\r\n"
    out += f"--{b}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={b}"


def call(token: str, method: str, fields: dict, files: dict | None = None):
    if files:
        body, ctype = multipart({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in fields.items()}, files)
    else:
        body, ctype = json.dumps(fields).encode(), "application/json"
    req = urllib.request.Request(TG.format(token=token, method=method), data=body, headers={"Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=120) as r:
        out = json.load(r)
    if not out.get("ok"):
        raise RuntimeError(f"Telegram {method}: {out.get('description')}")
    return out["result"]


def lead_lines(path: str, top: int) -> list[str]:
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if r.get("status") != "skip"]
    rows.sort(key=lambda r: -float(r.get("score") or 0))
    lines = []
    for i, r in enumerate(rows[:top], 1):
        reach = "email" if r.get("email") else ("phone" if r.get("phone") else "website only")
        lines.append(f"{i}. {r.get('name', '')[:60]} · {r.get('website', '')[:60]} · score {r.get('score')} · {reach}")
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--carousel")
    ap.add_argument("--reel")
    ap.add_argument("--leads")
    ap.add_argument("--top", type=int, default=10)
    a = ap.parse_args(argv)
    token = os.environ.get("MARKETING_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat = os.environ.get("CEO_CHAT_ID", "")
    if not token or not chat:
        print("no bot token or CEO_CHAT_ID: preview not sent")
        return 0
    call(token, "sendMessage", {"chat_id": chat, "text": f"🧪 DRY RUN · {a.title}\nNothing below was posted or sent to anyone. "
                                                       "These are previews for you only."})
    if a.carousel and os.path.isdir(a.carousel):
        meta = json.load(open(os.path.join(a.carousel, "alt.json"), encoding="utf-8"))
        media, files = [], {}
        for i, s in enumerate(meta["slides"][:10]):
            files[f"f{i}"] = os.path.join(a.carousel, s["file"])
            media.append({"type": "photo", "media": f"attach://f{i}",
                          **({"caption": f"Carousel (DRY RUN). Caption: {meta.get('caption', '')}"[:1000]} if i == 0 else {})})
        call(token, "sendMediaGroup", {"chat_id": chat, "media": media}, files)
    if a.reel and os.path.exists(a.reel):
        side = os.path.splitext(a.reel)[0] + ".json"
        info = json.load(open(side, encoding="utf-8")) if os.path.exists(side) else {}
        call(token, "sendVideo", {"chat_id": chat, "supports_streaming": "true",
                                  "caption": f"Reel (DRY RUN) · voice: {info.get('voice', '?')}\n{info.get('caption', '')}"[:1000]},
             {"video": a.reel})
    if a.leads and os.path.exists(a.leads):
        lines = lead_lines(a.leads, a.top)
        text = ("Leads found (DRY RUN, from their own public websites; nobody was contacted):\n" + "\n".join(lines)
                if lines else "Leads: none found in this run.")
        call(token, "sendMessage", {"chat_id": chat, "text": text[:4000], "disable_web_page_preview": True})
    print("preview sent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
