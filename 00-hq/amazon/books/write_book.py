"""Kalpa book factory, writer stage (23 Dec 2026). Free models only, never Claude (00-hq/MONEY-LOOP.md rule).

Reads <book>/book.json (title, chapters) and <book>/sources.json (facts checked by hand at their primary source),
then for each chapter: a free model writes it from the facts only, a model from another family checks every [S#]
citation and every number against the pack, and the writer fixes what the checker flags (2 rounds max).
Output: <book>/draft/NN-<slug>.md + <book>/draft/report.json. Stdlib only; reuses 03-kits free_llm (fallbacks, 429 waits).

Run: python3 00-hq/amazon/books/write_book.py <book folder> [--only 3] [--dry]
"""
import argparse, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "03-kits", "research", "factcheck"))
import free_llm  # noqa: E402

GM, OR = free_llm.GM, free_llm.OR
# 24 Dec 2026 run: Groq answered 403 from GitHub runners, nemotron-3-ultra:free 404 on OpenRouter, Gemini Flash hit its
# daily 429 after ~10 chapters. So: Gemini Flash first (best free writer), then Gemma on the Gemini API (separate, larger
# daily quota), then OpenRouter free (GLM 5.3 is the Chinese open model in runner.py's chains, Gemma, Nemotron 3.5).
ROUTES = {
    "book": [(GM, "gemini-3.8-flash"), (GM, "gemini-3.6-flash"), (GM, "gemini-3.5-flash"), (GM, "gemma-4-31b-it"),
             (OR, "z-ai/glm-5.3:free"), (OR, "google/gemma-4-31b-it:free"), (GM, "gemma-4-26b-a4b-it"),
             (OR, "nvidia/nemotron-3.5-super-vl:free")],
    # Checker starts on another family from the writer (judges favour their own family: runner.py JUDGES).
    "bookcheck": [(OR, "z-ai/glm-5.3:free"), (OR, "nvidia/nemotron-3.5-super-vl:free"), (GM, "gemma-4-26b-a4b-it"),
                  (GM, "gemini-3.5-flash-lite"), (GM, "gemma-4-31b-it")],
}
DEAD = {}  # model -> time it failed; skipped for 15 minutes so a used-up daily quota doesn't cost 90 s per call


def chat(prompt, route, max_tokens=12000, temperature=0.3):
    """Walk the route one model at a time through free_llm (its 429 waits and retries), skipping models that just failed."""
    for env_url, model in ROUTES[route]:
        if time.time() - DEAD.get(model, 0) < 900:
            continue
        free_llm.ROUTES["_one"] = [(env_url, model)]
        got_model, text = free_llm.chat(prompt, "_one", max_tokens=max_tokens, temperature=temperature)
        if text:
            return got_model, text
        DEAD[model] = time.time()
    return "", ""


RULES = """Rules (KDP content guidelines and Kalpa standards; break none):
- Use ONLY the FACTS below for any research finding, statistic, date, name of a study or official advice. Put its id in
  square brackets right after the sentence, like [S4]. Never invent a study, number, quote, law or organisation.
- Worked examples may use invented people and numbers, but say plainly they are an example.
- Plain English for a worldwide adult reader; short sentences; no jargon without a one-line explanation.
- No brand or product names (apps, companies) unless a FACT names them. No links. No medical, legal or financial advice.
- No promises of results ("guaranteed", "you will pass"). No mention of AI, Kalpa Labs, the author or this prompt.
- Markdown: start with '# Chapter {n}: {title}', then '##' sections. No tables wider than 4 columns."""

SHAPE = """Write the chapter with these parts, in order:
1. A 2-3 sentence opening that says what the reader will be able to do after this chapter.
2. The teaching sections ({goals}), about {words} words in total.
3. '## Worked example': one realistic, step-by-step example with the arithmetic or steps shown.
4. '## Checklist': 5-8 action lines starting with '- [ ]'.
5. '## Summary': 4-6 bullet points.
6. '## Quiz': 5 multiple-choice questions (A-D), then '### Answers' with the letter and one line of why for each."""


def load(book):
    spec = json.load(open(os.path.join(book, "book.json"), encoding="utf-8"))
    facts = json.load(open(os.path.join(book, "sources.json"), encoding="utf-8"))["facts"]
    return spec, facts


def facts_text(facts):
    return "\n".join(f"[{f['id']}] {f['claim']}" for f in facts)


def numbers(text):
    """Numbers that look like data (percentages, decimals, effect sizes, big counts), for the code-side check."""
    return set(re.findall(r"\d+(?:[.,]\d+)?%|\b\d+\.\d+\b|\b\d{1,3}(?:,\d{3})+\b", text))


def code_check(draft, facts):
    """Cheap checks before any model: unknown ids, uncited data numbers, banned words. -> list of problems."""
    ids = {f["id"] for f in facts}
    by_id = {f["id"]: f["claim"] for f in facts}
    probs = [f"unknown source id [{i}]" for i in sorted(set(re.findall(r"\[(S\d+)\]", draft)) - ids)]
    for para in re.split(r"\n\s*\n", draft):
        if "example" in para.lower() or para.lstrip().startswith(("- [ ]", "#")):
            continue  # invented example numbers and headings are allowed
        cited = re.findall(r"\[(S\d+)\]", para)
        pool = " ".join(by_id.get(c, "") for c in cited)
        for n in numbers(para) - numbers(pool):
            probs.append(f"number {n} is not in its cited facts: '{para.strip()[:90]}...'")
    for w in ("guarantee", "bestseller", "kalpa", "chatgpt", "as an ai", "this prompt"):
        if w in draft.lower():
            probs.append(f"banned word: {w}")
    return probs[:15]


def write_chapter(n, ch, spec, facts, fix=None, old=None):
    prompt = (f"You are writing chapter {n} of the book '{spec['title']}: {spec['subtitle']}' for {spec['audience']}.\n"
              + RULES.format(n=n, title=ch["title"]) + "\n\n" + SHAPE.format(goals="; ".join(ch["goals"]), words=spec.get("words", 1800))
              + f"\n\nFACTS (the only allowed source):\n{facts_text(facts)}\n")
    if fix:
        prompt += f"\nYour previous draft is below. Fix ONLY these problems and return the whole chapter again:\n{fix}\n\nPREVIOUS DRAFT:\n{old}"
    return chat(prompt, "book", max_tokens=12000, temperature=0.4)


def check_chapter(draft, facts):
    prompt = ("You check a book chapter against its fact list. For EVERY sentence with a [S#] id, confirm the sentence says only "
              "what that fact says (numbers, years, names, direction of the finding). Also flag any research claim, statistic or "
              "official advice WITHOUT an id, and anything that reads as medical, legal or financial advice.\n"
              "Reply with 'PASS' alone if there is nothing to fix; otherwise one line per problem: 'FIX: <quote> -> <what is wrong>'.\n\n"
              f"FACTS:\n{facts_text(facts)}\n\nCHAPTER:\n{draft}")
    model, text = chat(prompt, "bookcheck", max_tokens=4000, temperature=0)
    if not text:
        return model, ["checker unavailable: every free checker model failed"]
    fixes = [l.strip() for l in text.splitlines() if l.strip().upper().startswith("FIX")]
    return model, ([] if text.strip().upper().startswith("PASS") and not fixes else fixes or [text.strip()[:300]])


def run(book, only=None, dry=False, rounds=2):
    spec, facts = load(book)
    out = os.path.join(book, "draft"); os.makedirs(out, exist_ok=True)
    rp = os.path.join(out, "report.json")
    done = {r["chapter"]: r for r in (json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else [])
            if r.get("open_problems") == [] and r.get("file") and os.path.exists(os.path.join(out, r["file"]))}
    report = []
    for n, ch in enumerate(spec["chapters"], 1):
        if only and n != only:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", ch["title"].lower()).strip("-")[:40]
        if dry:
            report.append({"chapter": n, "title": ch["title"], "dry": True}); continue
        if n in done:  # finished and clean in an earlier run: keep it (resume after quota stops)
            report.append(done[n]); continue
        model, draft = write_chapter(n, ch, spec, facts)
        log = {"chapter": n, "title": ch["title"], "writer": model, "rounds": []}
        for _ in range(rounds + 1):
            if not draft:
                log["error"] = "no free writer model answered"; break
            probs = code_check(draft, facts)
            cmodel, mprobs = check_chapter(draft, facts) if not probs else ("code", [])
            probs = probs or mprobs
            log["rounds"].append({"checker": cmodel, "problems": probs})
            if not probs or len(log["rounds"]) > rounds:
                break
            model, fixed = write_chapter(n, ch, spec, facts, fix="\n".join(probs), old=draft)
            draft = fixed or draft
        log["open_problems"] = log["rounds"][-1]["problems"] if log["rounds"] else ["not written"]
        if draft:
            log["file"] = f"{n:02d}-{slug}.md"
            open(os.path.join(out, log["file"]), "w", encoding="utf-8").write(draft.strip() + "\n")
        report.append(log)
        print(f"ch{n}: {model or 'none'} open={len(log['open_problems'])}", file=sys.stderr)
    json.dump(report, open(rp, "w", encoding="utf-8"), indent=1)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("book"); ap.add_argument("--only", type=int); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    rep = run(a.book, a.only, a.dry)
    sys.exit(0 if all(not r.get("error") for r in rep) else 1)
