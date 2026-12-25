"""What may never reach the public repo, the open-work list, a model's prompt or the company record's text (25 Dec 2026,
Akhil: "Brain should know everything you do", with private things kept off the public list). One list, used by
open_work.py and task_intake.py (both refuse to save) and record.py (masks before writing). Standard library only.

Kept out on purpose so ordinary work text passes: a GitHub run id (11 digits), dates, versions, counts, and the words
"passport", "PAN" or "token" without a number that looks like one ("passport photo sizes", "token: none needed").
Telugu and Hindi digits are read as 0-9 before checking."""
import re
import unicodedata

KEY = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY|(?<![A-Za-z0-9])(sk-[A-Za-z0-9_-]{20,}|sk-or-v1-\w{20,}|sk-ant-[\w-]{20,}|sk_(live|test)_\w{16,}|rk_live_\w{16,}"
    r"|gsk_[A-Za-z0-9]{20,}|csk-[\w-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|glpat-[\w-]{20,}|AIza[\w-]{30,}|ya29\.[\w.-]{20,}"
    r"|GOCSPX-[\w-]{20,}|hf_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|nfp_[A-Za-z0-9]{30,}|nvapi-[\w-]{30,}"
    r"|ntn_[A-Za-z0-9]{30,}|secret_[A-Za-z0-9]{40,}|sbp_[a-f0-9]{30,}|xox[abprse]-[\w-]{20,}|xapp-[\w-]{20,}|rzp_(live|test)_\w{10,}"
    r"|\d{8,10}:AA[\w-]{30,}|eyJ[\w-]{20,}\.[\w-]{20,}\.)"
    r"|(?<![\w-])(?=[\w-]{32,})(?=[\w-]*[A-Za-z0-9]{16})(?=[\w-]*[A-Z])(?=[\w-]*[a-z])(?=[\w-]*\d)[\w-]{32,}"  # long random mixed key, no prefix
    r"|\b(?=[A-Z0-9-]*[A-Z])(?=[A-Z0-9-]*\d)[A-Z0-9]{4,5}(-[A-Z0-9]{4,5}){3,}\b")      # licence key AB12-CD34-EF56-GH78
LABEL = (r"password|passwd|pwd|passcode|pass ?phrase|m?pin|otp|one[- ]time (pass)?code|cvv|api[_ -]?key|secret|token|"
         r"పాస్\u200c?వర్డ్|ఓటీపీ|पासवर्ड|ओटीपी|गुप्त ?कोड")
STATUS = (r"(?:required|needed|set|configured|refreshed|saved|stored|changed|updated|reset|missing|wrong|correct|invalid|"
          r"expired|empty|optional|hidden|shown|masked|rotated|revoked|removed|added|enabled|disabled|none|valid|used|"
          r"working|broken|fine|ready|pending|not|being|also|still|only|already|now|in|on|off|the|a|an)")
VAL = r"(?:[^\s,;]*\d|[^\s,;]*[^\w\s,;.]|(?-i:[^\s,;]+[A-Z]))"   # a value with a digit, a symbol or a capital inside
SECRET_WORD = re.compile(rf"(?i)(?<![a-z])({LABEL})(?![a-z])(\s*(is|was|है|=|:|-)\s*[:=]?\s*(?!{STATUS}\b)(?=[a-z]{{4,}}\b|{VAL})|\s+(?={VAL}))(?![(#])[^\s,;]{{4,}}")
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@(?!example\.|users\.noreply\.)[\w-]+\.[\w.]+"
                   r"|(?i:(?<![\w.+-])[\w.+-]{2,}\s+[\[(]?at[\])]?\s+[\w-]+\s+[\[(]?dot[\])]?\s+[a-z]{2,6}\b)")  # "ravi at shop dot in"
UPI = re.compile(r"(?i)(?<![\w.-])[\w.-]{3,}@(ok(axis|hdfcbank|icici|sbi)|ybl|ibl|axl|apl|paytm|upi|airtel|jio|freecharge|kotak|hdfcbank|icici|sbi)\b")
PHONE = re.compile(
    r"\+\s?\d[\d ()./-]{8,}\d|(?<![\w.-])00[1-9]\d{8,13}(?!\d)"                         # any number with a country code
    r"|(?<![\w.-])(0|0091[ -]?|91[ -]?)?[6-9](?:[ .-]?\d){9}(?![\w-])"                # Indian mobile, any grouping
    r"|(?<![\w.-])0[1-9]\d{1,3}[ -](\d{6,8}|\d{3,4}[ -]\d{4})(?![\d-])"              # Indian landline with STD code
    r"|(?<![\w.-])\(\d{3}\)\s?\d{3}[ .-]\d{4}(?![\d-])"                               # US (212) 555-0100
    r"|(?<![\w.-])\d{3}[.-]\d{3}[.-]\d{4}(?![\d.-])"                                  # US 212-555-0100
    r"|(?<![\w.-])07\d{3}\s?\d{6}(?![\d-])")                                         # UK mobile
SSN_IBAN = re.compile(r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])|\b[A-Z]{2}\d{2}(?: [A-Z0-9]{4}){3,7}(?: [A-Z0-9]{1,3})?\b")  # US SSN, spaced IBAN
ACCOUNT = re.compile(r"(?i)\b(a/?c|acct|account|iban|bank)\b[^\d\n]{0,20}\d(?:[ -]?\d){8,17}(?![\d-])")  # 9 to 18 digits: not a date
IFSC = re.compile(r"(?i)\b[A-Z]{4}0[A-Z0-9]{6}\b")  # one word, as banks print it: "with 0 errors" passes
PAN = re.compile(r"(?i)\b[A-Z]{5}\d{4}[A-Z]\b")
GSTIN = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")
_D = ["0123456789", "1234067895", "2340178956", "3401289567", "4012395678",
      "5987604321", "6598710432", "7659821043", "8765932104", "9876543210"]
_P = ["0123456789", "1576283094", "5803796142", "8916043527", "9453126870", "4286573901", "2793806415", "7046913258"]


def verhoeff(digits):
    """UIDAI's check digit (Verhoeff): a real Aadhaar passes, "backtest 2018 2026 0101" does not."""
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = int(_D[c][int(_P[i % 8][int(ch)])])
    return c == 0


class Checked:
    """A pattern whose hits must also pass a check (search and sub as on a compiled pattern)."""
    def __init__(self, rx, ok):
        self.rx, self.ok = re.compile(rx), ok

    def hits(self, text):
        return [m for m in self.rx.finditer(text) if self.ok(re.sub(r"\D", "", m.group()))]

    def search(self, text):
        return (self.hits(text) or [None])[0]

    def sub(self, new, text):
        for m in reversed(self.hits(text)):
            text = text[:m.start()] + new + text[m.end():]
        return text


AADHAAR = Checked(r"(?<![\w-])[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?![\w-])", verhoeff)
AADHAAR_SAID = re.compile(r"(?i)(aadhaa?r|uid|ఆధార్|आधार)\D{0,25}\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")  # named: no check digit needed
PASSPORT = re.compile(r"(?i)\bpassport\b[^\n]{0,25}\b[A-Z]\d{7}\b")
STREET = re.compile(
    r"(?i:\b(h\.?\s?no|d\.?\s?no)\.?\s*[:#]?\s*\d[\w/-]*"                          # H.No 12-3
    r"|\b(plot|flat|house|door|survey|sy)\.?\s*((no\.?|number|#|:)\s*\d[\w/-]*|\d+[/-][\w/-]+|\d\w*\s*,))"  # not "plot 3 charts"
    r"|\b\d{1,5}[-/]\d[\w/-]*,?\s+[\w .'-]{2,40}\b(?i:road|rd|street|nagar|colony|lane|layout|avenue|apartments?|marg|cross)\b"
    r"|\b\d{1,5}[A-Za-z]?,?\s+([A-Z][\w'.-]*\s+){1,4}(?i:road|rd|street|nagar|colony|lane|layout|avenue|apartments?|marg|cross)\b"
    r"|\b[A-Za-z]{3,}\s*[,-]\s*\d{3}\s?\d{3}\b(?!\s*[a-z])|\b[A-Z][a-z]{2,}\s+\d{3}\s?\d{3}\b(?!\s*[a-z])"  # town, PIN
    r"|(?i:\b(pin ?code|zip ?code|pin|zip)\s*[:-]?\s*\d{6}\b)"
    r"|\b[A-Z]{1,2}\d[A-Z\d]?\s\d[A-Z]{2}\b"                                       # UK postcode (capitals only)
    r"|వీధి|నగర్|కాలనీ|मार्ग|नगर|गली|कॉलोनी")
CARD = re.compile(r"(?<!\d)(?:\d[ .-]?){12,18}\d(?!\d)")

KINDS = (("a key", KEY), ("a password, code or key", SECRET_WORD), ("an e-mail address", EMAIL), ("a UPI id", UPI),
         ("a phone number", PHONE), ("an account number", ACCOUNT), ("an account number", SSN_IBAN), ("a bank code", IFSC), ("an ID number", PAN),
         ("an ID number", GSTIN), ("an ID number", AADHAAR), ("an ID number", AADHAAR_SAID), ("an ID number", PASSPORT), ("a street address", STREET))


def plain(text):
    """Any script's digits as 0-9, and the text in one form, so Telugu or Hindi numbers are checked like any other."""
    text = unicodedata.normalize("NFKC", str(text or "")).replace("\\n", " \n").replace("\\t", " \t")  # JSON's \n starts a word
    text = re.sub("[\u200b-\u200f\u00ad\u2060\ufeff]", "", text)  # a number split by a zero-width mark joins up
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
