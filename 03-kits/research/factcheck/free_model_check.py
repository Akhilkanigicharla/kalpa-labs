#!/usr/bin/env python3
"""Exam kit fact check, free-model pass (12 Dec 2026, Akhil: "check thrice with agents").

Every claim file in claims/*.jsonl goes to two free models from different families, each on its own:
  * Gemini (Google, free API key) with Google Search grounding, so it reads the live web;
  * Qwen 3.8 on Groq (Alibaba's open model, free key), from its own knowledge, as a second opinion.
Each answers OK / WRONG / OUTDATED / UNSUPPORTED / TELUGU_MISMATCH per claim with a fix and sources.
Results go to results/<model>-<unit>.json (uploaded as a workflow artifact). Standard library only.

    GEMINI_API_KEY=... GROQ_API_KEY=... python3 03-kits/research/factcheck/free_model_check.py [--units g2,ssc] [--batch 10]
"""
import argparse, datetime, json, os, pathlib, re, sys, time, urllib.error, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

HERE = pathlib.Path(__file__).resolve().parent
GEMINI_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-flash-latest"]  # 22 Dec: 2.5 gone (404)
GROQ_MODEL = "qwen/qwen3.8-27b"
TODAY = datetime.date.today().strftime("%d %B %Y")  # was fixed "12 December 2026"

PROMPT = """You are a strict fact checker for paid study material sold to Indian exam students. Today is {today}.
Check every claim below. A claim may hold several facts (dates, numbers, names, places, formulas, exam rules, tax rules):
check each one. Study-method advice with no fact in it is OK unless it is misleading. If a Telugu text (te) is given, it must
say the same as the English; otherwise the verdict is TELUGU_MISMATCH.
Use only facts you can support with an official or well-known reliable source (exam body notification, government site,
NCERT/SCERT textbook, standard reference). Prefer the newest information (2026 notifications, news up to {today}).

Reply with ONLY a JSON array, one object per claim, in this exact shape:
[{{"id": "...", "verdict": "OK|WRONG|OUTDATED|UNSUPPORTED|TELUGU_MISMATCH", "problem": "what is wrong, empty if OK",
  "fix": "corrected English text, empty if OK", "sources": ["url or source name"], "confidence": "high|medium|low"}}]

Claims:
{claims}
"""


def post(url, hdr, body, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=hdr, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def parse(text):
    m = re.search(r"\[.*\]", text or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def gemini(prompt, key):
    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "tools": [{"google_search": {}}],
                "generationConfig": {"temperature": 0.1, "maxOutputTokens": 16000}}
        for attempt in range(3):
            try:
                r = post(url, {"x-goog-api-key": key, "Content-Type": "application/json"}, body)
                cand = (r.get("candidates") or [{}])[0]
                text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []))
                web = [c.get("web", {}).get("uri") for c in cand.get("groundingMetadata", {}).get("groundingChunks", []) if c.get("web")]
                return model, text, web
            except urllib.error.HTTPError as e:
                print(f"  {model} HTTP {e.code}", file=sys.stderr)
                if e.code == 429:
                    time.sleep(45); continue
                break
            except Exception as e:  # timeout etc.
                print(f"  {model} {type(e).__name__}", file=sys.stderr); time.sleep(10)
    return None, "", []


def groq(prompt, key):
    for attempt in range(4):
        try:
            r = post("https://api.groq.com/openai/v1/chat/completions", {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                     {"model": GROQ_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1, "max_tokens": 8000})
            return GROQ_MODEL, r["choices"][0]["message"]["content"], []
        except urllib.error.HTTPError as e:
            print(f"  groq HTTP {e.code}", file=sys.stderr)
            if e.code in (429, 503):
                time.sleep(60); continue
            break
        except Exception as e:
            print(f"  groq {type(e).__name__}", file=sys.stderr); time.sleep(10)
    return None, "", []


def second(prompt, key):
    """Second opinion from another model family: OpenRouter Nemotron, then Groq (free_llm 'check' route)."""
    from free_llm import chat
    model, text = chat(prompt, "check", max_tokens=8000)
    return model, text, []


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--units", default=""); ap.add_argument("--batch", type=int, default=10)
    a = ap.parse_args()
    out = HERE / "results"; out.mkdir(exist_ok=True)
    files = sorted((HERE / "claims").glob("*.jsonl"))
    if a.units:
        files = [f for f in files if f.stem in a.units.split(",")]
    for f in files:
        claims = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        for name, fn, key in (("gemini", gemini, "GEMINI_API_KEY"), ("second", second, "OPENROUTER_API_KEY")):
            if not os.environ.get(key):
                print(f"{name}: no key, skipped"); continue
            res = []
            misses = 0  # consecutive batches with no answer: free daily quota is spent, so stop instead of
            # retrying for two hours until the job times out and uploads nothing (23 Dec run, cancelled at 120 min)
            for i in range(0, len(claims), a.batch):
                part = [{k: c[k] for k in ("id", "en", "te", "ctx") if c.get(k)} for c in claims[i:i + a.batch]]
                if misses >= 3:
                    res += [{"id": c["id"], "verdict": "NO_ANSWER", "model": None} for c in part]
                    print(f"{name} {f.stem} {i}-{i + len(part)}: skipped, quota spent")
                    continue
                model, text, web = fn(PROMPT.format(today=TODAY, claims=json.dumps(part, ensure_ascii=False, indent=1)), os.environ[key])
                got = parse(text)
                misses = 0 if got else misses + 1
                if got is None:
                    res += [{"id": c["id"], "verdict": "NO_ANSWER", "model": model} for c in part]
                else:
                    for g in got:
                        g["model"] = model; g["grounding"] = web[:8]
                    res += got
                print(f"{name} {f.stem} {i}-{i + len(part)}: {'ok' if got else 'no answer'}")
                for g in got or []:  # non-OK verdicts in the log too: artifact download is blocked from some sandboxes
                    if g.get("verdict") != "OK":
                        print(f"  {g.get('verdict')} {g.get('id')}: {g.get('problem', '')} | fix: {g.get('fix', '')} | {', '.join(g.get('sources', [])[:3])}")
                time.sleep(8 if name == "gemini" else 15)
            (out / f"{name}-{f.stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
