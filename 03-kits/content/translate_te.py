#!/usr/bin/env python3
"""Telugu version of every study chapter, written by a free model (22 Dec 2026).

Why: kits are bilingual, and Akhil wants the heavy writing done on free models, not Claude. For each
content/<kit>/<name>.en.md this writes <name>.te.md: same front matter (+ `source_sha` of the English), body translated
section by section by free models (Gemini, then Gemma on OpenRouter: research/factcheck/free_llm.py). Numbers, dates, names, tables and question/answer keys are kept as is.
The official Telugu syllabus wording in engine/exams/*.yaml is passed as the glossary, so terms match the TGPSC syllabus.
A chapter whose .te.md already carries the current source_sha is skipped. Then the kit-factcheck pass checks
English against Telugu (TELUGU_MISMATCH). Standard library + PyYAML.

    GEMINI_API_KEY=... python3 03-kits/content/translate_te.py [--only p4-1]
"""
import argparse, hashlib, os, pathlib, re, sys, time
import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "research" / "factcheck"))
from free_llm import chat  # noqa: E402  (free models with fallbacks)

HERE = pathlib.Path(__file__).resolve().parent
PROMPT = """Translate this part of an exam study chapter from English into Telugu for students of Telangana state exams
(TGPSC Group 2/3, TG TET). Rules:
- Clear, simple standard Telugu as used in Telangana exam books; short sentences; no flowery words.
- Keep Markdown exactly: headings (#), tables (|), bold (**), list markers, line breaks. Keep "**Q12.**" style labels and
  answer letters (a)(b)(c)(d) in Latin script.
- Keep every number, date, year, rupee figure, article/section number and G.O. number exactly as written (digits, not words).
- Person names, place names, committee and party names: write in Telugu script, and for committees, laws, G.O.s and court
  cases add the English name in brackets the first time in this part, e.g. పెద్దమనుషుల ఒప్పందం (Gentlemen's Agreement).
- Use these official Telugu terms from the TGPSC syllabus where they fit:
{glossary}
- Do not add, drop or soften any fact. Do not add notes of your own.
Reply with ONLY the translated Markdown.

English part:
{text}
"""


def glossary():
    pairs = []
    for f in sorted((HERE.parent / "engine" / "exams").glob("tgpsc-*.yaml")):
        d = yaml.safe_load(f.read_text(encoding="utf-8"))
        for s in d.get("subjects", []):
            if "Paper IV" in s["name"] or "Telangana" in s["name"]:
                pairs += [f"  {t['en'][:400]} => {t['te'][:400]}" for t in s["topics"] if isinstance(t, dict) and t.get("te")]
    return "\n".join(pairs[:20])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default="")
    a = ap.parse_args()
    if not any(os.environ.get(k) for k in ("GEMINI_API_KEY", "OPENROUTER_API_KEY")):
        print("no free-model key set: nothing translated"); return
    gl = glossary()
    for en in sorted(HERE.glob("*/*.en.md")):
        if a.only and a.only not in en.name:
            continue
        txt = en.read_text(encoding="utf-8")
        sha = hashlib.sha256(txt.encode()).hexdigest()[:12]
        te = en.with_name(en.name.replace(".en.md", ".te.md"))
        if te.exists() and f"source_sha: {sha}" in te.read_text(encoding="utf-8"):
            print(f"{en.name}: up to date"); continue
        m = re.match(r"---\n(.*?)\n---\n(.*)", txt, re.S)
        meta, body = m.group(1), m.group(2)
        parts = re.split(r"(?m)^(?=## )", body)
        out, used = [], set()
        for i, part in enumerate(parts):
            model, t = chat(PROMPT.format(glossary=gl, text=part), "indic", temperature=0.2)
            t = re.sub(r"^```(?:markdown)?\n|\n```$", "", t.strip())
            if not t:
                print(f"{en.name}: part {i} failed, file not written"); break
            out.append(t.rstrip() + "\n"); used.add(model)
            print(f"{en.name}: part {i + 1}/{len(parts)} done ({model})")
            time.sleep(6)
        else:
            head = f"---\n{meta}\nlanguage: te\nsource_sha: {sha}\ntranslated_by: {', '.join(sorted(used))} (free)\n---\n"
            te.write_text(head + "\n".join(out), encoding="utf-8")
            print(f"wrote {te.relative_to(HERE.parent)}")


if __name__ == "__main__":
    main()
