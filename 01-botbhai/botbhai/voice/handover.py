"""Getting a caller to a person: when they ask, and when the assistant itself fails.

Pure Python, no network. Three jobs:
1. `wants_human(text)`: the caller asked for a person (English, Telugu, Hindi, Tenglish, Hinglish).
2. `Failover`: counts faults in a call and says when to stop trying and hand the call over.
3. Plivo XML and the Plivo transfer request that ring the owner's phone. Used mid-call by agent.py,
   and as the "fallback answer" a business sets at Plivo for when our server does not answer at all
   (host `fallback_xml()` output somewhere other than the voice server).

Not tested on a live phone line yet: the XML follows Plivo's documented Speak and Dial elements.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from xml.sax.saxutils import escape, quoteattr

# Same idea as core/guard.js: these go to a person before any model gets a say.
_HUMAN = re.compile(
    r"\b(human|real person|a person|live person|live agent|someone from|speak to (the )?(owner|manager|staff|team)|"
    r"talk to (the )?(owner|manager|staff|team|someone)|insaan|insan|aadmi se|kisi se baat|malik|maalik|"
    r"manishi|manishitho|manishi tho|owner garu|owner ni|owner ko|owner se|manager|receptionist|"
    r"call me back|call back|callback|phone cheyyandi|call cheyyandi|call karo|phone karo)\b"
    r"|మనిషి|ఓనర్|యజమాని|మేనేజర్|इंसान|आदमी से|मालिक|मैनेजर", re.I)

SAY = {  # short, spoken, no symbols
    "transfer": {"en": "One moment, I am connecting you to the team.",
                 "te": "ఒక్క నిమిషం, మిమ్మల్ని మా టీమ్‌కి కనెక్ట్ చేస్తున్నాను.",
                 "hi": "एक मिनट, मैं आपको हमारी टीम से जोड़ रही हूँ।"},
    "callback": {"en": "I have told the team. Someone will call you back shortly.",
                 "te": "మా టీమ్‌కి చెప్పాను. త్వరలో మీకు కాల్ చేస్తారు.",
                 "hi": "मैंने टीम को बता दिया है। कोई आपको जल्दी कॉल करेगा।"},
    "down": {"en": "Sorry, our assistant is not available right now. Connecting you to the team.",
             "te": "క్షమించండి, మా అసిస్టెంట్ ఇప్పుడు అందుబాటులో లేదు. టీమ్‌కి కనెక్ట్ చేస్తున్నాను.",
             "hi": "माफ़ कीजिए, हमारा असिस्टेंट अभी उपलब्ध नहीं है। आपको टीम से जोड़ रहे हैं।"},
}
MAX_FAULTS = 2  # second fault in a row hands the call over (same rule as the chat's two misses)


def wants_human(text: str) -> bool:
    return bool(_HUMAN.search(str(text or "")))


def phone(number: str) -> str | None:
    """Digits only, 10 to 15 of them, else None: a bad number must never reach the phone company."""
    digits = "".join(ch for ch in str(number or "") if ch.isdigit())
    return digits if 10 <= len(digits) <= 15 else None


def plan(cfg: dict, lang: str = "en", reason: str = "asked") -> dict:
    """What to do for this business: ring the owner now, or take a callback. `cfg` is the client config."""
    lang = lang if lang in ("en", "te", "hi") else "en"
    to = phone(cfg.get("transfer_number"))
    action = "transfer" if to else "callback"
    key = "down" if (reason == "fault" and to) else action
    return {"action": action, "to": to, "say": SAY[key][lang], "reason": reason}


class Failover:
    """Faults in a row: a speech, model or voice error, or a turn the assistant could not answer."""

    def __init__(self, limit: int = MAX_FAULTS):
        self.limit, self.faults, self.total = limit, 0, 0

    def fault(self) -> bool:
        """Record one. True when the call should be handed over now."""
        self.faults += 1
        self.total += 1
        return self.faults >= self.limit

    def ok(self):
        self.faults = 0


def dial_xml(to: str, say: str = "", caller_id: str = "") -> str:
    """Plivo XML that speaks one line and rings a person. Raises on a bad number."""
    number = phone(to)
    if not number:
        raise ValueError("transfer number must be 10 to 15 digits")
    cid = phone(caller_id)
    speak = f"<Speak>{escape(say[:300])}</Speak>" if say else ""
    dial = f"<Dial callerId={quoteattr(cid)}>" if cid else "<Dial>"
    return f'<?xml version="1.0" encoding="UTF-8"?><Response>{speak}{dial}<Number>{number}</Number></Dial></Response>'


def fallback_xml(cfg: dict) -> str:
    """What Plivo should run when our server does not answer: ring the owner, or apologise and hang up."""
    to = phone(cfg.get("transfer_number"))
    if to:
        return dial_xml(to, SAY["down"]["en"], cfg.get("voice_number", ""))
    sorry = "Sorry, we cannot take your call right now. Please call again in a few minutes."
    return f'<?xml version="1.0" encoding="UTF-8"?><Response><Speak>{escape(sorry)}</Speak><Hangup/></Response>'


def sign(key: str, client_id: str, call_uuid: str) -> str:
    """Proof that we built a transfer link ourselves: the XML behind it shows the owner's number."""
    if not key:
        raise ValueError("VOICE_SERVER_KEY is not set")
    return hmac.new(key.encode(), f"{client_id}:{call_uuid}".encode(), hashlib.sha256).hexdigest()[:40]


def signed_ok(key: str, client_id: str, call_uuid: str, sig: str) -> bool:
    try:
        return hmac.compare_digest(sign(key, client_id, call_uuid), str(sig or ""))
    except ValueError:
        return False


def transfer_request(auth_id: str, call_uuid: str, public_host: str, client_id: str, key: str, why: str = "asked") -> tuple[str, dict]:
    """(url, json body) for Plivo's transfer call: move the live call to our signed /plivo/transfer XML."""
    for name, value in (("auth_id", auth_id), ("call_uuid", call_uuid), ("client_id", client_id)):
        if not re.fullmatch(r"[A-Za-z0-9-]{1,64}", str(value or "")):
            raise ValueError(f"bad {name}")
    if not re.fullmatch(r"[A-Za-z0-9.-]{3,253}", str(public_host or "")):
        raise ValueError("bad public_host")
    why = "fault" if why == "fault" else "asked"
    link = f"https://{public_host}/plivo/transfer?client={client_id}&call={call_uuid}&why={why}&sig={sign(key, client_id, call_uuid)}"
    return f"https://api.plivo.com/v1/Account/{auth_id}/Call/{call_uuid}/", {"legs": "aleg", "aleg_url": link, "aleg_method": "POST"}
