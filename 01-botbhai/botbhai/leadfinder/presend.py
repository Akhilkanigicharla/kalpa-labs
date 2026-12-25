"""A209: pre-send gate for agent-drafted intros to BotBhai leads.

check_intro(text, lead) returns a list of plain-English reasons, each starting
with a short code in brackets. Empty list means the intro is fine to show Akhil.
Nothing is sent by this file.
"""

import re

PLACEHOLDER = re.compile(r"\{[^}]*\}|\[[A-Z][A-Z0-9 ]*\]")
LINK = re.compile(r"https?://")
PHONE_RUN = re.compile(r"(?<![\d])(?:(?:\+?91|0)[\s-]?)?\d(?:[\s-]?\d){9,}(?![\d])")
OPTOUT_WORDS = ("stop", "unsubscribe", "opt out", "వద్దు", "नहीं चाहिए", "vaddu", "nahi chahiye")
MAX_WORDS = 60

def check_intro(text, lead):
    """Return list of reasons (plain-English strings) why text should not be sent."""
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    lead = lead or {}
    reasons = []

    if PLACEHOLDER.search(text):
        reasons.append("(placeholder)")

    if len(LINK.findall(text)) > 1:
        reasons.append("(links)")

    low = text.lower()
    if not any(word in low for word in OPTOUT_WORDS):
        reasons.append("(optout)")

    if len(text.split()) > MAX_WORDS:
        reasons.append("(long)")

    website_text = lead.get("website_text") or ""
    website_digits = re.sub(r"\D", "", website_text)
    for m in PHONE_RUN.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if digits and digits not in website_digits:
            reasons.append("(phone)")
            break

    if lead.get("opted_out") is True:
        reasons.append("(opted-out)")

    if lead.get("intros_sent", 0) >= 1:
        reasons.append("(twice)")

    return reasons
