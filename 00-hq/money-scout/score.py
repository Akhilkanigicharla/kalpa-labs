"""Money scout scoring (A583): everything here is code, no model. Six features in 0..1, a weighted score in 0..100, hard
law blocks, the licence rule, and link checks. Weights come from weights.json and are tuned by learn() from real results.

  demand       what the sources themselves show: GitHub stars per day, HN points, Reddit upvotes, HF likes, Akhil's reels
  revenue      a price or revenue figure quoted word for word from a source page (1), pricing words only (0.5), none (0)
  competition  fewer look-alikes found = more room (1 - found/10)
  cost         0 if it needs a paid plan or paid API to run, else 1 (Kalpa runs on free tools only)
  fit          overlap with Kalpa's worlds and stack words
  proof        independent working sources / min_sources_to_plan (Akhil: "cross check thrice")"""
import json, os, re, socket, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
FEATURES = ["demand", "revenue", "competition", "cost", "fit", "proof"]
MONEY = re.compile(r"(?:[$€£₹]\s?\d[\d,.]*\s?(?:k|m|K|M)?(?:\s?(?:/|per)\s?(?:mo|month|yr|year|user|seat))?|\b\d[\d,.]*\s?(?:k|K|m|M)?\s?(?:MRR|ARR|USD|INR|dollars|rupees)\b|\bMRR\b|\bARR\b)")
PRICING = re.compile(r"\b(pricing|per month|subscription|paid plan|lifetime deal|one-time purchase|revenue|customers pay|paying customers)\b", re.I)
FAKE_HOSTS = re.compile(r"(^|\.)(example\.(com|org|net)|localhost|internal\.[a-z.]+|kalpa\.com|test|invalid|local)$", re.I)


def load_weights(cfg, path=os.path.join(HERE, "weights.json")):
    try:
        w = json.load(open(path, encoding="utf-8"))
        return w["weights"], w.get("budgets", {}), w
    except (OSError, ValueError, KeyError):
        return dict(cfg["weights"]), {k: v.get("budget", 10) for k, v in cfg["sources"].items()}, {"history": []}


def demand(finds):
    best = 0.0
    for f in finds:
        s = f.get("signals", {})
        best = max(best, min(1, s.get("stars_per_day", 0) / 50), min(1, s.get("points", 0) / 400), min(1, s.get("upvotes", 0) / 400),
                   min(1, s.get("likes", 0) / 300), min(1, s.get("comments", 0) / 250), 0.5 if s.get("sent_by_akhil") else 0)
    return round(best, 3)


EARN = re.compile(r"\b(mrr|arr|revenue|per month|a month|/mo|/month|monthly|paying|customers|users pay|sales|sold|earn\w*|made|making|"
                  r"profit|income|subscribers|pricing|plan|charge[sd]?|bootstrapped)\b", re.I)


def money_quote(text):
    """A money figure quoted word for word, only where the words around it are about earning (not "a $3 shirt")."""
    for m in MONEY.finditer(text or ""):
        a, b = max(0, m.start() - 60), min(len(text), m.end() + 60)
        if EARN.search(text[a:b]):
            return " ".join(text[a:b].split())
    return ""


def revenue(finds, quote=""):
    texts = " ".join(f.get("text", "") for f in finds)
    if quote and quote in texts and MONEY.search(quote):
        return 1.0
    if any(money_quote(f.get("text", "")) for f in finds):
        return 1.0
    return 0.5 if PRICING.search(texts) else 0.0


def law_block(text, cfg):
    low = (text or "").lower()
    hit = [w for w in cfg["law_block"]["words"] if re.search(r"\b" + re.escape(w) + r"\b", low)]
    return f"blocked by Kalpa rules: {hit[0]}" if hit else ""


def needs_paid(text, cfg):
    low = (text or "").lower()
    return any(w in low for w in cfg["paid_needed"])


def copyleft(finds, cfg):
    lic = [str(f.get("licence", "")) for f in finds]
    return any(any(c.lower() in l.lower() for c in cfg["copyleft"]) for l in lic)


def fit(text, cfg):
    low = (text or "").lower()
    worlds = {w: sum(1 for k in words if k in low) for w, words in cfg["fit_words"].items()}
    world, hits = max(worlds.items(), key=lambda x: x[1]) if worlds else ("hq", 0)
    hits += sum(1 for k in cfg["stack_words"] if k in low) // 2
    return round(min(1.0, hits / 3), 3), (world if worlds.get(world) else "hq")


def features(idea, cfg):
    finds, text = idea["finds"], " ".join(f"{f.get('title', '')} {f.get('text', '')}" for f in idea["finds"]) + " " + idea.get("card_text", "")
    ok_sources = {urllib.parse.urlparse(f["url"]).hostname for f in finds if f.get("ok", True)}
    f_fit, world = fit(text, cfg)
    return {"demand": demand(finds), "revenue": revenue(finds, idea.get("money_quote", "")),
            "competition": round(max(0.0, 1 - idea.get("lookalikes", 0) / 10), 3), "cost": 0.0 if needs_paid(text, cfg) else 1.0,
            "fit": f_fit, "proof": round(min(1.0, len(ok_sources) / cfg["min_sources_to_plan"]), 3)}, world, text


def score(idea, cfg, weights):
    f, world, text = features(idea, cfg)
    blocked = law_block(text, cfg)
    total = 0.0 if blocked else round(100 * sum(weights.get(k, 0) * f[k] for k in FEATURES) / max(1e-9, sum(weights.values())), 1)
    return {"features": f, "score": total, "world": world, "blocked_why": blocked,
            "licence_note": "copyleft licence: idea only, never copy its code into a sold product" if copyleft(idea["finds"], cfg) else ""}


def link_ok(url, get=None, resolve=socket.getaddrinfo):
    """A source counts only if it is http(s), not a placeholder or internal host, the name resolves and the page answers."""
    u = urllib.parse.urlparse(url or "")
    host = (u.hostname or "").lower()
    if u.scheme not in ("http", "https") or not host or FAKE_HOSTS.search(host):
        return False, "placeholder or internal address"
    try:
        resolve(host, 443)
    except OSError:
        return False, "the address does not exist"
    if get:
        st, _ = get(url)
        if not (200 <= st < 400):
            return False, f"page answers HTTP {st}"
    return True, "ok"


def learn(weights, outcomes, lr):
    """Online update from measured results: y=1 earned / met its success number, else 0. Features that were high on winners
    gain weight, on losers lose it. Clamped 0.02..0.6 and normalised, so no feature can take over or vanish."""
    w = dict(weights)
    for o in outcomes:
        y, f = (1.0 if o["won"] else 0.0), o["features"]
        pred = sum(w[k] * f.get(k, 0) for k in FEATURES) / max(1e-9, sum(w.values()))
        for k in FEATURES:
            w[k] = min(0.6, max(0.02, w[k] + lr * (y - pred) * f.get(k, 0)))
    s = sum(w.values())
    return {k: round(v / s, 4) for k, v in w.items()}


def budgets(base, stats):
    """More reading time for sources whose ideas get planned and win: base x (0.5 + yield), yield = (wins+planned/2+1)/(finds/10+2)."""
    out = {}
    for name, b in base.items():
        s = stats.get(name, {})
        y = (s.get("wins", 0) + s.get("planned", 0) / 2 + 1) / (s.get("finds", 0) / 10 + 2)
        out[name] = max(3, min(3 * b, round(b * (0.5 + y))))
    return out
