"""Free-model chat with fallbacks (22 Dec 2026). One call walks a route of (key env, url, model) until one answers.

Why: on 22 Dec the kit fact check got HTTP 429 from every Gemini model and 403 from Groq, so both passes returned
nothing. Routes mirror 00-hq/agents/runner.py (same keys, same free models). Standard library only.
"""
import json, os, sys, time, urllib.error, urllib.request

GM = ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
OR = ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions")
GQ = ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions")
ROUTES = {
    # Telugu writing: Google models first (best free Telugu), then Gemma on OpenRouter
    "indic": [(GM, "gemini-3.8-flash"), (GM, "gemini-3.5-flash"), (OR, "google/gemma-4-31b-it:free"),
              (GM, "gemini-3.5-flash-lite"), (OR, "google/gemma-4-26b-a4b-it:free")],
    # second-opinion fact check from another model family
    "check": [(OR, "nvidia/nemotron-3-ultra-550b-a55b:free"), (GQ, "openai/gpt-oss-120b"), (GQ, "qwen/qwen3.8-27b"),
              (GM, "gemini-3.5-flash-lite")],
}


def chat(prompt, route, max_tokens=16000, temperature=0.1):
    """-> (model, text); ('', '') when every model on the route failed."""
    for (env, url), model in ROUTES[route]:
        key = os.environ.get(env)
        if not key:
            continue
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": temperature, "max_tokens": max_tokens}
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                             headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=300) as r:
                    text = json.loads(r.read().decode())["choices"][0]["message"]["content"] or ""
                if text.strip():
                    return model, text
                break
            except urllib.error.HTTPError as e:
                print(f"  {model} HTTP {e.code}", file=sys.stderr)
                if e.code == 429 and attempt < 2:
                    time.sleep(30); continue
                break  # 403/404/5xx: next model
            except Exception as e:
                print(f"  {model} {type(e).__name__}", file=sys.stderr); time.sleep(10)
    return "", ""
