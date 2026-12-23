"""Number formatting: Indian (12,34,567 · 1.2 lakh · 3.4 crore), Western (1,234,567 · 1.2M · 3.4B) or plain."""
import math


def group_indian(n):
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def group_western(n):
    return f"{n:,}"


SHORT = {
    "western": [(1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")],
    "indian": [(1e7, " Cr"), (1e5, " L"), (1e3, "K")],
}


def number(v, decimals=0, grouping="indian"):
    """1234567.8 -> '12,34,568' (indian) or '1,234,568' (western) or '1234568' (plain)."""
    neg = v < 0
    v = abs(v)
    whole = int(math.floor(v + 0.5 * 10 ** -decimals)) if decimals == 0 else int(v)
    if decimals:
        frac = f"{v:.{decimals}f}".split(".")[1]
        whole = int(f"{v:.{decimals}f}".split(".")[0])
    g = {"indian": group_indian, "western": group_western}.get(grouping, str)(whole)
    out = g + ("." + frac if decimals else "")
    return ("-" if neg else "") + out


def short(v, system="western", decimals=1):
    """Compact form: 1.2B / 3.4 Cr. Values under 1,000 keep `decimals` only when they are not whole."""
    a = abs(v)
    for size, mark in SHORT.get(system, SHORT["western"]):
        if a >= size:
            x = v / size
            d = 0 if abs(x) >= 100 else decimals
            return f"{x:.{d}f}{mark}"
    return f"{v:.0f}" if float(v).is_integer() or a >= 100 else f"{v:.{decimals}f}"


def fmt(v, unit):
    """unit: {"prefix","suffix","scale","decimals","style": indian|western|plain|short|short-indian}."""
    if v is None:
        return "–"
    v = v / unit.get("scale", 1)
    style = unit.get("style", "indian")
    dec = unit.get("decimals", 0)
    if style == "short":
        body = short(v, "western", dec or 1)
    elif style == "short-indian":
        body = short(v, "indian", dec or 1)
    else:
        body = number(v, dec, {"indian": "indian", "western": "western"}.get(style, "plain"))
    return f"{unit.get('prefix', '')}{body}{unit.get('suffix', '')}"


def nice_step(span, target=4):
    """A round tick step (1, 2, 2.5, 5 x 10^k) giving about `target` ticks over `span`."""
    if span <= 0:
        return 1
    raw = span / target
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag
