#!/usr/bin/env python3
"""Telugu version of every study chapter, written by a free model (22 Dec 2026).

Why: kits are bilingual, and Akhil wants the heavy writing done on free models, not Claude. For each
content/<kit>/<name>.en.md this writes <name>.te.md: same front matter (+ `source_sha` of the English), body translated
section by section by Google Gemini (free API key). Numbers, dates, names, tables and question/answer keys are kept as is.
The official Telugu syllabus wording in engine/exams/*.yaml is passed as the glossary, so terms match the TGPSC syllabus.
A chapter whose .te.md already carries the current source_sha is skipped. Then the kit-factcheck pass checks
English against Telugu (TELUGU_MISMATCH). Standard library + PyYAML.

    GEMINI_API_KEY=... python3 03-kits/content/translate_te.py [--only p4-1]
"""
import argparse, hashlib, json, os, pathlib, re, sys, time, urllib.error, urllib.request
import yaml

HERE = pathlib.Path(__file__).resolve().parent
MODELS = ["gemini-3.5-flash", "gemini-flash-latest", "gemini-2.5-flash"]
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


def gemini(prompt, key):
    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 32000}}
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                             headers={"x-goog-api-key": key, "Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=300) as r:
                    d = json.loads(r.read().decode())
                parts = ((d.get("candidates") or [{}])[0].get("content") or {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts).strip()
                if text:
                    return model, re.sub(r"^```(?:markdown)?\n|\n```$", "", text)
            except urllib.error.HTTPError as e:
                print(f"  {model} HTTP {e.code}", file=sys.stderr)
                if e.code == 429:
                    time.sleep(60); continue
                break
            except Exception as e:
                print(f"  {model} {type(e).__name__}", file=sys.stderr); time.sleep(15)
    return None, ""


def glossary():
    pairs = []
    for f in sorted((HERE.parent / "engine" / "exams").glob("tgpsc-*.yaml")):
        d = yaml.safe_load(f.read_text())
        for s in d.get("subjects", []):
            if "Paper IV" in s["name"] or "Telangana" in s["name"]:
                pairs += [f"  {t['en'][:400]} => {t['te'][:400]}" for t in s["topics"] if isinstance(t, dict) and t.get("te")]
    return "\n".join(pairs[:20])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default="")
    a = ap.parse_args()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        print("GEMINI_API_KEY not set: nothing translated"); return
    gl = glossary()
    for en in sorted(HERE.glob("*/*.en.md")):
        if a.only and a.only not in en.name:
            continue
        txt = en.read_text()
        sha = hashlib.sha256(txt.encode()).hexdigest()[:12]
        te = en.with_name(en.name.replace(".en.md", ".te.md"))
        if te.exists() and f"source_sha: {sha}" in te.read_text():
            print(f"{en.name}: up to date"); continue
        m = re.match(r"---\n(.*?)\n---\n(.*)", txt, re.S)
        meta, body = m.group(1), m.group(2)
        parts = re.split(r"(?m)^(?=## )", body)
        out, used = [], set()
        for i, part in enumerate(parts):
            model, t = gemini(PROMPT.format(glossary=gl, text=part), key)
            if not t:
                print(f"{en.name}: part {i} failed, file not written"); break
            out.append(t.rstrip() + "\n"); used.add(model)
            print(f"{en.name}: part {i + 1}/{len(parts)} done ({model})")
            time.sleep(6)
        else:
            head = f"---\n{meta}\nlanguage: te\nsource_sha: {sha}\ntranslated_by: {', '.join(sorted(used))} (free)\n---\n"
            te.write_text(head + "\n".join(out))
            print(f"wrote {te.relative_to(HERE.parent)}")


if __name__ == "__main__":
    main()
