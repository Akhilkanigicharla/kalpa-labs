"""Money scout idea cards (A583). The Idea generator role (rnd-idea-generator) asks the free models to name each find as a
money idea: who pays, how it earns, Kalpa's angle. The model never supplies numbers or links: any money figure is cut from
the source text by code (score.money_quote), and links come only from the reader. Finds that describe the same idea are
grouped (shared words in the concept), so one idea can carry several independent sources."""
import json, re

PROMPT = ("You are the Idea generator of Kalpa Labs, a small company that sells apps, browser extensions, exam kits, chatbots "
          "and APIs worldwide on free tools. For each numbered find below, say in plain words what money idea it shows. "
          "Answer ONLY a JSON list, one object per find: {\"i\": number, \"concept\": \"2 to 5 words naming the product idea\", "
          "\"who_pays\": \"...\", \"how_earns\": \"...\", \"kalpa_angle\": \"how Kalpa could build or sell this on free tools\", "
          "\"needs_paid\": true if it only works with a paid plan or paid API}. No numbers, no prices, no links, no claims "
          "that are not in the find. If a find is not a money idea, set concept to \"none\".")
STOP = {"a", "an", "the", "for", "and", "of", "to", "with", "ai", "app", "tool", "free", "open", "source", "your", "on", "in", "by"}


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if w not in STOP and len(w) > 2}


def plain_concept(title):
    t = re.sub(r"^(show hn|launch hn|ask hn)\s*:\s*", "", title or "", flags=re.I)
    return " ".join(t.split()[:6])[:60] or "untitled"


def make_cards(finds, ask, batch=8):
    """Adds concept / who_pays / how_earns / kalpa_angle / needs_paid to each find. A failed or odd model answer falls back to the
    find's own title, so the scout never stops on a model outage."""
    for k in range(0, len(finds), batch):
        part = finds[k:k + batch]
        listing = "\n".join(f"{i}. [{f['source']}] {f['title']} :: {f['text'][:500]}" for i, f in enumerate(part))
        try:
            text = ask([{"role": "system", "content": PROMPT}, {"role": "user", "content": listing}]) or ""
            m = re.search(r"\[[\s\S]*\]", text)
            got = {int(o["i"]): o for o in json.loads(m.group(0)) if isinstance(o, dict) and "i" in o} if m else {}
        except Exception:  # noqa: BLE001  a model outage or bad JSON: titles stand in
            got = {}
        for i, f in enumerate(part):
            o = got.get(i, {})
            concept = str(o.get("concept") or "").strip()
            if re.search(r"\d|https?://", concept) or len(concept) > 60:
                concept = ""
            f["concept"] = concept or plain_concept(f["title"])
            for key in ("who_pays", "how_earns", "kalpa_angle"):
                v = str(o.get(key) or "").strip()
                f[key] = "" if re.search(r"https?://|[$€£₹]\s?\d", v) else v[:240]
            f["needs_paid"] = bool(o.get("needs_paid"))
            f["by"] = "model" if o else "title"
    return [f for f in finds if f["concept"].lower() != "none"]


def group(finds, threshold=0.5):
    """Group finds whose concepts share most of their words. Returns ideas: {concept, finds, lookalikes}."""
    ideas = []
    for f in finds:
        w = words(f["concept"])
        best = None
        for idea in ideas:
            iw = idea["_w"]
            if w and iw and len(w & iw) / len(w | iw) >= threshold:
                best = idea
                break
        if best:
            best["finds"].append(f)
            best["_w"] |= w
        else:
            ideas.append({"concept": f["concept"], "finds": [f], "_w": set(w)})
    for idea in ideas:
        idea["lookalikes"] = sum(1 for f in idea["finds"] if f["source"] == "github")
        idea.pop("_w")
    return ideas
