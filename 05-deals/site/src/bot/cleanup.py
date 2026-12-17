"""Delete named test posts from the Telugu Deals channel (17 Dec 2026).

Akhil, 17 Dec 2026 ("Merge all three"): remove the two "VERIFY-CL-…" test posts (t.me/Telugudeals2027/5 and /6), left
from the Cuelinks channel check on 13 Dec. Only ids in cleanup.json "delete" run, each once; done ids move to "deleted".
The bot can delete only its own channel's posts (Telegram Bot API deleteMessage).
"""
import json, os, sys, urllib.parse, urllib.request
from pathlib import Path

FILE = Path(__file__).resolve().parent / "cleanup.json"


def run(env=os.environ, call=None) -> dict:
    cfg = json.loads(FILE.read_text(encoding="utf-8"))
    tok = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = (env.get("TELEGRAM_CHANNEL_ID") or env.get("TELEGRAM_CHAT_ID") or "").strip()
    if not tok or not chat:
        return {"skipped": "Telegram secrets not set"}
    call = call or (lambda method, **p: json.loads(urllib.request.urlopen(urllib.request.Request(
        f"https://api.telegram.org/bot{tok}/{method}", data=urllib.parse.urlencode(p).encode()), timeout=20).read()))
    out = {"deleted": [], "failed": []}
    for mid in [m for m in cfg["delete"] if m not in cfg["deleted"]]:
        try:
            res = call("deleteMessage", chat_id=chat, message_id=int(mid))
            ok = bool(res.get("ok")) or "not found" in str(res.get("description", "")).lower()  # already gone
        except Exception as e:  # noqa: BLE001  already gone or not ours: report, never retry blindly
            try:  # Telegram puts the reason in the error body, e.g. "message can't be deleted"
                res = json.loads(e.read().decode())  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001
                res = {"description": type(e).__name__}
            ok = "not found" in str(res.get("description", "")).lower()
        (out["deleted"] if ok else out["failed"]).append(mid if ok else f"{mid}: {res.get('description', '')[:80]}")
        if ok:
            cfg["deleted"].append(mid)
    FILE.write_text(json.dumps(cfg, indent=1) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    r = run()
    print(json.dumps(r))
    sys.exit(1 if r.get("failed") else 0)
