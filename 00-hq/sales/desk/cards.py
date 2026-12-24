"""The card Akhil sees in Telegram for one email, with its Open in Gmail button (moved out of desk.py, 24 Dec 2026)."""
import urllib.parse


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
