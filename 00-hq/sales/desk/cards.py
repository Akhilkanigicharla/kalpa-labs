"""The card Akhil sees in Telegram for one email, with its Open in Gmail button (moved out of desk.py, 24 Dec 2026)."""
import json, urllib.parse, urllib.request

TG = "https://api.telegram.org/bot{tok}/{method}"


def compose_url(to, subject, body, account=""):
    q = {"view": "cm", "fs": "1", "to": to, "su": subject, "body": body}
    if account:
        q["authuser"] = account
    return "https://mail.google.com/mail/?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)


def card(rec, follow=False, account=""):
    what = "Follow-up" if follow else "First email"
    text = (f"✉️ Sales desk · {what} for approval\nTo: {rec['email']}\nWho: {rec['name']} ({rec['world']}, {rec['region']})\n"
            f"Why we may write: {rec['basis']}\nNothing is sent until you press Send in Gmail.\n"
            f"{'Look for a reply from them in Gmail first.' + chr(10) if follow else ''}────────\n"
            f"Subject: {rec['subject']}\n\n{rec['body']}")[:4000]
    k = rec["id"]
    row = [{"text": "✅ I sent it", "callback_data": f"sd:{'f' if follow else 's'}:{k}"}]
    row += [{"text": "📬 They replied", "callback_data": f"sd:r:{k}"}, {"text": "🚫 Stop", "callback_data": f"sd:o:{k}"}] \
        if follow else [{"text": "⏭ Skip", "callback_data": f"sd:k:{k}"}]
    return text, {"inline_keyboard": [[{"text": "Open in Gmail", "url": compose_url(rec["email"], rec["subject"], rec["body"], account)}], row]}


def telegram(method, env, **params):
    tok = env.get("MARKETING_BOT_TOKEN") or env.get("TELEGRAM_BOT_TOKEN")
    req = urllib.request.Request(TG.format(tok=tok, method=method), data=json.dumps(params).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        got = json.load(r)
    if not got.get("ok"):
        raise OSError("Telegram said no")
    return got.get("result")


def deliver(send, env, **params):
    """Sends to Akhil's private chat. False when Telegram is down: the run goes on, so what it knows is still saved."""
    try:
        send("sendMessage", env, chat_id=env["CEO_CHAT_ID"], **params)
        return True
    except (OSError, ValueError) as e:  # also a reply that isn't JSON
        print(f"Telegram message not delivered: {type(e).__name__}")
        return False
