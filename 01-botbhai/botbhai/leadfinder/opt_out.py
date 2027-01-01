import re
from typing import List


def _split_tokens(text: str) -> List[str]:
    """
    Split a string on whitespace and common punctuation.
    Returns a list of non‑empty tokens.
    """
    tokens = re.split(r"[ \t\r\n\.,;!?\-]+", text)
    return [t for t in tokens if t]


def _phrase_in_tokens(phrase: str, tokens: List[str]) -> bool:
    """
    Return True if *phrase* (space separated) appears as a consecutive
    sequence of tokens in *tokens* (case‑insensitive).
    """
    p_words = phrase.lower().split()
    t_words = [t.lower() for t in tokens]

    for i in range(len(t_words) - len(p_words) + 1):
        if t_words[i : i + len(p_words)] == p_words:
            return True
    return False


def is_opt_out(reply: str) -> bool:
    """
    Detect whether *reply* is an opt‑out request.

    Supported languages / phrases:
      English:   stop, unsubscribe, not interested, remove me, don't message
      Telugu:   వద్దు, మెసేజ్ చేయకండి
      Hindi:    नहीं चाहिए, मत भेजो, बंद करो
      Tenglish: vaddu, message cheyyakandi
      Hinglish: nahi chahiye, mat bhejo, band karo

    The single word “stop” is considered an opt‑out only when the reply
    contains four words or fewer and does not contain the word “bus”.
    """
    if not isinstance(reply, str):
        raise TypeError("reply must be a string")

    # Normalise whitespace
    reply = reply.strip()
    if not reply:
        return False

    # Lower‑case version for Latin‑script checks
    reply_lower = reply.lower()

    # ---------- English checks ----------
    # Special handling for the word "stop"
    english_words = re.findall(r"\b\w+\b", reply_lower)
    if "stop" in english_words:
        if len(english_words) <= 4 and "bus" not in english_words:
            return True

    english_phrases = [
        "unsubscribe",
        "not interested",
        "remove me",
        "don't message",
    ]
    for phrase in english_phrases:
        if re.search(r"\b" + re.escape(phrase) + r"\b", reply_lower):
            return True

    # ---------- Non‑English checks ----------
    tokens = _split_tokens(reply)

    telugu_phrases = ["వద్దు", "మెసేజ్ చేయకండి"]
    hindi_phrases = ["नहीं चाहिए", "मत भेजो", "बंद करो"]
    tenglish_phrases = ["vaddu", "message cheyyakandi"]
    hinglish_phrases = ["nahi chahiye", "mat bhejo", "band karo"]

    for phrase in (
        telugu_phrases
        + hindi_phrases
        + tenglish_phrases
        + hinglish_phrases
    ):
        if _phrase_in_tokens(phrase, tokens):
            return True

    return False
