"""What may never reach the public repo, the open-work list, a model's prompt or the company record's text (25 Dec 2026,
Akhil: "Brain should know everything you do", with private things kept off the public list). One list, used by
open_work.py and task_intake.py (both refuse to save) and record.py (masks before writing). Standard library only.

Kept out on purpose so ordinary work text passes: a GitHub run id (11 digits), dates, versions, counts, and the words
"passport", "PAN" or "token" without a number that looks like one ("passport photo sizes", "token: none needed").
Telugu and Hindi digits are read as 0-9 before checking."""
import re
import unicodedata

KEY = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(sk-[A-Za-z0-9_-]{20,}|sk-or-v1-\w{20,}|sk-ant-[\w-]{20,}|sk_(live|test)_\w{16,}|rk_live_\w{16,}"
    r"|gsk_[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|glpat-[\w-]{20,}|AIza[\w-]{30,}|ya29\.[\w.-]{20,}"
    r"|GOCSPX-[\w-]{20,}|hf_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|nfp_[A-Za-z0-9]{30,}|nvapi-[\w-]{30,}"
    r"|ntn_[A-Za-z0-9]{30,}|secret_[A-Za-z0-9]{40,}|sbp_[a-f0-9]{30,}|xox[abprse]-[\w-]{20,}|xapp-[\w-]{20,}|rzp_(live|test)_\w{10,}"
    r"|\d{8,10}:AA[\w-]{30,}|eyJ[\w-]{20,}\.[\w-]{20,}\.)")
LABEL = (r"password|passwd|pwd|passcode|pass ?phrase|m?pin|otp|one[- ]time (pass)?code|cvv|api[_ -]?key|secret|token|"
         r"పాస్\u200c?వర్డ్|ఓటీపీ|पासवर्ड|ओटीपी|गुप्त ?कोड")
SECRET_WORD = re.compile(rf"(?i)(?<![a-z])({LABEL})(?![a-z])(\s*(is|was|है|=|:|-)\s*[:=]?\s*(?=\S*\d|\S{{8,}})|\s+(?=\S*\d))[^\s,;]{{4,}}")
EMAIL = re.compile(r"[\w.+-]+@(?!example\.|users\.noreply\.)[\w-]+\.[\w.]+")
UPI = re.compile(r"(?i)\b[\w.-]{3,}@(ok(axis|hdfcbank|icici|sbi)|ybl|ibl|axl|apl|paytm|upi|airtel|jio|freecharge|kotak|hdfcbank|icici|sbi)\b")
PHONE = re.compile(
    r"\+\s?\d[\d ().-]{8,}\d"                                                        # any number with a country code
    r"|(?<![\w.-])(0|0091[ -]?|91[ -]?)?[6-9](?:[ .-]?\d){9}(?![\w-])"                # Indian mobile, any grouping
    r"|(?<![\w.-])0[1-9]\d{1,3}[ -](\d{6,8}|\d{3,4}[ -]\d{4})(?![\d-])"              # Indian landline with STD code
    r"|(?<![\w.-])\(\d{3}\)\s?\d{3}[ .-]\d{4}(?![\d-])"                               # US (212) 555-0100
    r"|(?<![\w.-])\d{3}[.-]\d{3}[.-]\d{4}(?![\d.-])"                                  # US 212-555-0100
    r"|(?<![\w.-])07\d{3}\s?\d{6}(?![\d-])")                                         # UK mobile
ACCOUNT = re.compile(r"(?i)\b(a/?c|acct|account|iban|bank)\b[^\d\n]{0,20}\d[\d -]{5,}\d")
IFSC = re.compile(r"(?i)\b[A-Z]{4}\s?0\s?[A-Z0-9]{6}\b")
PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
GSTIN = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")
AADHAAR = re.compile(r"(?<![\w-])[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?![\w-])")
PASSPORT = re.compile(r"(?i)\bpassport\b[^\n]{0,25}\b[A-Z]\d{7}\b")
STREET = re.compile(
    r"(?i)\b(plot|flat|house|h\.?\s?no|door|d\.?\s?no|survey|sy)\.?\s*(no\.?|number|#)?\s*[:#]?\s*\d[\w/-]*"
    r"|\b\d{1,5}[-/]?\w*,?\s+[\w .'-]{2,40}\b(road|rd|street|nagar|colony|lane|layout|avenue|apartments?|marg|cross)\b"
    r"|\b[A-Za-z]{3,}\s*[,-]\s*\d{3}\s?\d{3}\b|\b[A-Z][a-z]{2,}\s+\d{3}\s?\d{3}\b"     # town then a 6-digit PIN
    r"|\b(pin ?code|zip ?code|pin|zip)\s*[:-]?\s*\d{5,6}\b"
    r"|\b[A-Z]{1,2}\d[A-Z\d]?\s\d[A-Z]{2}\b"                                       # UK postcode
    r"|వీధి|నగర్|కాలనీ|मार्ग|नगर|गली|कॉलोनी")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")

KINDS = (("a key", KEY), ("a password, code or key", SECRET_WORD), ("an e-mail address", EMAIL), ("a UPI id", UPI),
         ("a phone number", PHONE), ("an account number", ACCOUNT), ("a bank code", IFSC), ("an ID number", PAN),
         ("an ID number", GSTIN), ("an ID number", AADHAAR), ("an ID number", PASSPORT), ("a street address", STREET))


def plain(text):
    """Any script's digits as 0-9, and the text in one form, so Telugu or Hindi numbers are checked like any other."""
    text = unicodedata.normalize("NFKC", str(text or "")).replace("\\n", " \n").replace("\\t", " \t")  # JSON's \n starts a word too
    return "".join(str(unicodedata.digit(ch)) if ch.isdigit() and not ch.isascii() else ch for ch in text)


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
    text = plain(text)
    out = []
    for name, rx in KINDS:
        if name not in out and rx.search(text):
            out.append(name)
    return out + (["a card number"] if cards(text) else [])


def mask(text):
    """The text with every private thing replaced by [hidden] (digits in any script read as 0-9 first)."""
    text = plain(text)
    for m in reversed(cards(text)):
        text = text[:m.start()] + "[hidden]" + text[m.end():]
    for _, rx in KINDS:
        text = rx.sub("[hidden]", text)
    return text
