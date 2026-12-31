"""Internal notes reach Akhil's private Telegram chat only (24 Dec 2026).

Why: on 3 Nov 2026 and again on 24 Dec 2026 a job sent an internal note to the public Kalpa Deals Telugu channel,
because secret TELEGRAM_CHAT_ID is that channel (C27), not Akhil's chat (CEO_CHAT_ID). This test fails Kalpa quality if:
1. a workflow other than the approved public posters uses the channel secrets TELEGRAM_CHAT_ID / TELEGRAM_CHANNEL_ID;
2. code outside the approved posting paths reads those secrets;
3. a private-note sender loses its refusal of group/channel ids ("-..." or "@...").
Run: python3 00-hq/tools/test_private_telegram.py
"""
import glob, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHANNEL = re.compile(r"\b(TELEGRAM_CHAT_ID|TELEGRAM_CHANNEL_ID)\b")
WORKFLOWS_OK = {"deals-poster.yml", "deals-cleanup.yml", "exam-alerts.yml", "telegram-chat-id.yml"}
CODE_OK = ("05-deals/site/src/bot/",          # the approved public posting path (deals poster + cleanup)
           "03-kits/exam-kits/alerts.py",     # reads it only to refuse it
           "00-hq/tools/test_private_telegram.py")
SKIP = re.compile(r"(^|/)(test_|tests?/)|\.test\.|/vendor/|/node_modules/|\.md$|/log/|/research/")
GUARDED = ["00-hq/oracle-coder/kalpa_coder.py", "00-hq/sales/desk/desk.py", "00-hq/autoship/autoship.py",
           "00-hq/marketing/autopilot/autopilot.py", "00-hq/site/netlify/functions/_kits/alert.mjs",
           "01-botbhai/botbhai/core/functions/_opsalert.js", "02-jobcard/lib/opsalert.cjs", "00-hq/tools/worlds_health.py", "00-hq/tools/ceo_autopilot.py"]
REFUSE = re.compile(r"""startswith\(\(\s*"-",\s*"@"\s*\)\)|startswith\("-"\)|/\^\[-@\]/""")


def problems():
    out = []
    for p in glob.glob(os.path.join(ROOT, ".github/workflows/*.y*ml")):
        name = os.path.basename(p)
        if name not in WORKFLOWS_OK and re.search(r"secrets\.(TELEGRAM_CHAT_ID|TELEGRAM_CHANNEL_ID)\b", open(p, encoding="utf-8").read()):
            out.append(f"workflow {name} uses the public channel secret (use CEO_CHAT_ID for notes to Akhil)")
    for ext in ("py", "js", "mjs", "sh", "ts"):
        for p in glob.glob(os.path.join(ROOT, "**", f"*.{ext}"), recursive=True):
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if rel.startswith(CODE_OK) or SKIP.search(rel):
                continue
            try:
                text = open(p, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            for n, line in enumerate(text.splitlines(), 1):
                code = line.split("#")[0] if ext in ("py", "sh") else line.split("//")[0]
                if CHANNEL.search(code) and re.search(r"get\(|environ|env\.|\$\{?|process", code):
                    out.append(f"{rel}:{n} reads the public channel secret")
    for rel in GUARDED:
        p = os.path.join(ROOT, rel)
        if os.path.exists(p) and not REFUSE.search(open(p, encoding="utf-8").read()):
            out.append(f"{rel} lost its refusal of group/channel chat ids")
    return out


if __name__ == "__main__":
    bad = problems()
    for b in bad:
        print("✗", b)
    print("✓ internal Telegram notes can reach only Akhil's private chat" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)
