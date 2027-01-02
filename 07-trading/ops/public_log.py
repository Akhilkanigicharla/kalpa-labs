"""What a job may show of the gold server's answer. The repository is public, so its logs are too.

Closed by default: a line is shown only if it begins with "PUBLIC ". Every other line is counted, never printed. A PUBLIC line that
speaks of an account, money or a trade is held back as well; in the rest, internet and mail addresses and any run of 6 or more digits
are cut out. A file's checksum (sha256=...) is shown by its first 12 characters.

Use:  ssh ... > /tmp/answer.txt; python3 07-trading/ops/public_log.py /tmp/answer.txt     (or  ssh ... 2>&1 | python3 07-trading/ops/public_log.py)
On the server's side a line is made public by hand:  echo "PUBLIC service active"."""
import re
import sys

HOLD = re.compile(r"\b(account|acct|login|balance|equity|margin|profit|loss|p&l|pnl|deal|order|ticket|position|buy|sell|lots?|password|passwd|token|secret|key)\b|[$₹€£]|\b(usd|inr|eur)\b", re.I)
CUT = [(re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "<mail>"), (re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"), "<address>"), (re.compile(r"(?i)\b(?:[0-9a-f]{1,4}:){3,7}[0-9a-f]{0,4}\b|\b[0-9a-f]{2,4}(?::[0-9a-f]{1,4})*::[0-9a-f:]*"), "<address>"),
       (re.compile(r"(?<![0-9a-zA-Z])\d[\d ,._-]{4,}\d(?![0-9a-zA-Z])"), lambda m: "<number>" if sum(c.isdigit() for c in m[0]) >= 6 and not re.fullmatch(r"20\d\d[-.]\d\d[-.]\d\d( \d\d)?", m[0]) else m[0]), (re.compile(r"\d{6,}"), "<number>"), (re.compile(r"[A-Za-z0-9+/=_-]{32,}"), "<long text>")]
SUM = re.compile(r"\bsha256=([0-9a-f]{64})\b")


def clean(line: str) -> str:
    sums = []; line = SUM.sub(lambda m: (sums.append(m[1][:12]), f"\0{'x' * len(sums)}\0")[1], line)
    for pat, by in CUT: line = pat.sub(by, line)
    for i, s in enumerate(sums, 1): line = line.replace(f"\0{'x' * i}\0", "sha256=" + s)
    return re.sub(r"[^\x20-\x7e]", "?", line).replace("::", ": :")


def public(text: str):
    shown, hidden, held = [], 0, 0
    for x in text.replace("\0", "").splitlines():
        if not x.startswith("PUBLIC "): hidden += bool(x.strip())
        elif HOLD.search(x[7:]): held += 1
        else: shown.append(clean(x[7:]))
    return shown, hidden, held


def main(argv):
    text = open(argv[0], errors="replace").read() if argv else sys.stdin.buffer.read().decode(errors="replace"); shown, hidden, held = public(text)
    print("\n".join(shown + [f"{hidden} lines of the server's answer are not shown" + (f", {held} more were held back" if held else "")])); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
