#!/usr/bin/env python3
"""Live trial of the Serverless cards bot on a TEST bot (never the live cards bot). Touches no queue or state file.

  TGCLOUD_TOKEN=... CEO_CHAT_ID=... python3 smoke.py card      # the test bot sends 2 sample cards to Akhil
  TGCLOUD_TOKEN=... CEO_CHAT_ID=... python3 smoke.py pull      # list the taps it saved (and clear them)
  TGCLOUD_TOKEN=... python3 smoke.py webhook                   # is the platform's webhook in place?
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import autopilot as ap  # noqa: E402


def main(cmd: str) -> int:
    if cmd == "card":
        t0 = time.time()
        out = ap.tgcloud_run("endpoints/testCard", {})
        print(json.dumps({"sent": out, "seconds": round(time.time() - t0, 2)}))
    elif cmd == "pull":
        out = ap.tgcloud_run("endpoints/pullTaps", {}) or {}
        taps = out.get("taps", [])
        for t in taps:  # only what he tapped or typed and when; no tokens or personal data are stored
            print(json.dumps({k: t.get(k) for k in ("key", "type", "data", "text", "status", "at")}, ensure_ascii=False))
        test_keys = [t["key"] for t in taps if t.get("type") != "tap" or ":test" in t.get("data", "")]
        if test_keys:
            ap.tgcloud_run("endpoints/pullTaps", {"ack": test_keys})
        print(json.dumps({"taps": len(taps), "cleared": len(test_keys)}))
    elif cmd == "webhook":
        import os
        tok = os.environ.get("TGCLOUD_TOKEN", "")
        hook = ap.HTTP("GET", f"{ap.TGCLOUD_API}/{tok.split(':', 1)[0]}/manage/webhook",
                       headers={"Authorization": f"Bearer {tok}"})
        res = hook.get("result") or {}
        print(json.dumps({"in_sync": res.get("in_sync"), "allowed_updates": res.get("allowed_updates"),
                          "pending": res.get("pending_update_count"), "last_error": res.get("last_error_message")}))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
