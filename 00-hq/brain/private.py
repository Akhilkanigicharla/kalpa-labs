"""What may never reach the public repo, the open-work list, a model's prompt or the company record's text (25 Dec 2026,
Akhil: "Brain should know everything you do", with private things kept off the public list). One list, used by
open_work.py (refuses to save) and record.py (masks before writing). Standard library only.

A GitHub run id has 11 digits and a date has hyphens, so neither is caught; a bank account number is caught only next to
words like "account" or "a/c", and a card number only when it passes the Luhn check, so ordinary counts pass."""
import re

KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(sk-[A-Za-z0-9_-]{20,}|sk-or-v1-\w{20,}|gsk_[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{30,}"
                 r"|github_pat_\w{30,}|AIza[\w-]{30,}|rzp_(live|test)_\w{10,}|\d{8,10}:AA[\w-]{30,}|eyJ[\w-]{20,}\.[\w-]{20,}\.|xox[abp]-[\w-]{20,})")
SECRET_WORD = re.compile(r"(?i)\b(password|passwd|pwd|passcode|pin|otp|api[_ -]?key|secret|token)\s*[:=]\s*\S+")
EMAIL = re.compile(r"[\w.+-]+@(?!example\.|users\.noreply\.)[\w-]+\.[\w.]+")
PHONE = re.compile(r"\+\d[\d ()-]{8,}\d|(?<![\d-])(?:91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?![\d-])")
ACCOUNT = re.compile(r"(?i)\b(a/?c|acct|account|iban|upi)\b\s*(no\.?|number|#|:)?\s*[:#]?\s*[\w.@-]*\d{6,}")
IFSC = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
ID_NUMBER = re.compile(r"(?i)\b(aadhaar|aadhar|pan|passport)\b\s*(no\.?|number|#|:)?\s*[:#]?\s*[A-Z0-9 ]{8,14}\b")
STREET = re.compile(r"(?i)\b\d{1,5}[-/]?\w*,?\s+[\w .'-]{2,40}\b(road|rd|street|st|nagar|colony|lane|layout|avenue|apartments?|flat)\b"
                    r"|\b\d{6}\b(?=\s*,?\s*(india|telangana|andhra|hyderabad))")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")

KINDS = (("a key", KEY), ("a password, code or key", SECRET_WORD), ("an e-mail address", EMAIL), ("a phone number", PHONE),
         ("an account number", ACCOUNT), ("a bank code", IFSC), ("an ID number", ID_NUMBER), ("a street address", STREET))


def luhn(digits):
    s = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch) * (2 if i % 2 else 1)
        s += d - 9 if d > 9 else d
    return s % 10 == 0


def cards(text):
    return [m for m in CARD.finditer(text) if 13 <= len(re.sub(r"\D", "", m.group())) <= 19 and luhn(re.sub(r"\D", "", m.group()))]


def found(text):
    """What kinds of private thing are in the text ([] when none)."""
    text = str(text or "")
    out = [name for name, rx in KINDS if rx.search(text)]
    return out + (["a card number"] if cards(text) else [])


def mask(text):
    """The text with every private thing replaced by [hidden]."""
    text = str(text or "")
    for m in reversed(cards(text)):
        text = text[:m.start()] + "[hidden]" + text[m.end():]
    for _, rx in KINDS:
        text = rx.sub("[hidden]", text)
    return text
