"""Follow the caller's language in the middle of a call: Telugu, Hindi or English.

Pure Python, no network. The phone agent asks this after every caller turn; when it returns a new
language the agent switches the speaking voice (callhooks.py). Rules, chosen to avoid flapping:
- Telugu or Hindi SCRIPT in the turn switches at once (speech-to-text only writes it when it heard it).
- Romanised Telugu/Hindi (Tenglish, Hinglish) switches after two turns in a row.
- English wins back only after two clear English turns in a row, because Indian callers drop
  English words into Telugu and Hindi sentences all the time.
- Very short turns ("ok", "haan", a name) never switch anything.
"""
from __future__ import annotations

import re

LANGS = ("te", "hi", "en")
_TE = re.compile(r"[\u0C00-\u0C7F]")
_HI = re.compile(r"[\u0900-\u097F]")
_WORD = re.compile(r"[a-z']+")
# Function words that are common in one language and rare in the other two. No shared words
# ("ki", "lo", "ka", "do") and no service names, so "hair spa kavali" still reads as Telugu.
ROMAN = {
    "te": frozenset("naaku naku kavali kaavali kavalante undi unda unnaya unnara ledu ledhu enti enta entha "
                    "cheyyandi cheyandi cheppandi repu ivala ivvala roju meeru miru nenu ela avunu kaadu kadu "
                    "sare andi kosam ekkada eppudu matladali manishi ayindi chestara randi garu gantalaki "
                    "gantalaku sayantram poddunna telusa dorukutunda avutunda cheyali".split()),
    "hi": frozenset("mujhe chahiye hai hain nahi nahin kya kitna kitne kab kahan kaise aap mera meri karna "
                    "karni dijiye kal aaj haan theek thik baje liye mein batao bataiye insaan baat hoga "
                    "chahta chahti abhi shaam subah karwana karwani milega kijiye bhaiya accha acha "
                    "kripya zara".split()),
}
MIN_WORDS = 2      # shorter turns carry no signal
ROMAN_HITS = 2     # this many hint words make a romanised turn count
ENGLISH_WORDS = 4  # a clear English turn has at least this many words and no hint word
NEED = 2           # turns in a row before a romanised or English switch


def detect(text: str) -> tuple[str | None, str]:
    """(language, strength). Strength is 'script', 'roman', 'plain' (English) or 'none'."""
    text = str(text or "")
    te, hi = len(_TE.findall(text)), len(_HI.findall(text))
    if te or hi:
        return ("te" if te >= hi else "hi"), "script"
    words = _WORD.findall(text.lower())
    if len(words) < MIN_WORDS:
        return None, "none"
    hits = {lang: sum(w in ROMAN[lang] for w in words) for lang in ("te", "hi")}
    best = max(hits, key=hits.get)
    other = "hi" if best == "te" else "te"
    if hits[best] >= ROMAN_HITS and hits[best] > hits[other]:
        return best, "roman"
    if not hits["te"] and not hits["hi"] and len(words) >= ENGLISH_WORDS:
        return "en", "plain"
    return None, "none"


class LanguageFollower:
    """Keeps the call's speaking language and says when to change it."""

    def __init__(self, start: str = "en"):
        self.lang = start if start in LANGS else "en"
        self._pending: str | None = None
        self._count = 0
        self.switches: list[tuple[int, str, str]] = []  # (turn number, from, to)
        self._turn = 0

    def update(self, text: str) -> str | None:
        """Feed one caller turn. Returns the new language when the voice should switch, else None."""
        self._turn += 1
        lang, strength = detect(text)
        if lang is None or lang == self.lang:
            if lang == self.lang:
                self._pending, self._count = None, 0
            return None
        if strength != "script":
            self._count = self._count + 1 if self._pending == lang else 1
            self._pending = lang
            if self._count < NEED:
                return None
        self.switches.append((self._turn, self.lang, lang))
        self.lang, self._pending, self._count = lang, None, 0
        return lang


# What the model is told when the caller's language changes (the voice needs the right script to read).
HINT = {
    "te": "The caller is speaking Telugu. From now on reply in Telugu, written in Telugu script. Keep service names in English.",
    "hi": "The caller is speaking Hindi. From now on reply in Hindi, written in Devanagari script. Keep service names in English.",
    "en": "The caller is speaking English. From now on reply in English.",
}
