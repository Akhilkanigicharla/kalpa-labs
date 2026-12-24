#!/usr/bin/env python3
"""The free stand-in reviewer (A620): open-weight models read a review pack when Antigravity is not signed in or its week is used
up. Runs on GitHub's free machines (.github/workflows/crew-review.yml). Because this repo and its logs are public, the answers
are printed only encrypted, for the one session that asked (its public key is in the request). Standard library + openssl.
Run: python3 00-hq/crew/standin.py REQUEST.json CERT.pem"""
import json, os, subprocess, sys, time, urllib.request

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agents")]
import review  # noqa: E402
import runner  # noqa: E402

# Best open reviewers first, from the boards read on 24 Dec 2026 (PLAN.md): Kodus code review, 250 planted bugs: GLM-5.3 86,
# Qwen3.8-27B 46. The number is how many characters of code one call may carry (Groq's free plan takes 8,000 tokens a minute).
CHAIN = [
    (runner.OR, runner.OR_URL, "z-ai/glm-5.3:free", 0),
    (runner.OR, runner.OR_URL, "nvidia/nemotron-3-ultra-550b-a55b:free", 0),
    (runner.GM, runner.GM_URL, "gemma-4-31b-it", 30000),
    (runner.GQ, runner.GQ_URL, "qwen/qwen3.8-27b", 9000),
    (runner.CF, runner.CF_URL, "@cf/zai-org/glm-4.7-flash", 30000),
    (runner.GM, runner.GM_URL, "gemma-4-26b-a4b-it", 30000),
    (runner.GQ, runner.GQ_URL, "openai/gpt-oss-120b", 9000),
]
WANTED = 2  # two different models: together they miss less than one


def post(url, headers, payload):
    """A review needs time and room to think, but Groq's free plan counts the room we ask for against 8,000 tokens a minute."""
    if url == runner.GQ_URL:
        payload = {**payload, "max_tokens": 3000, "reasoning_effort": "low"}
    elif url == runner.OR_URL:
        payload = {**payload, "max_tokens": 24000, "reasoning": {"effort": "high"}}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={**headers, "User-Agent": "kalpa-review"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def ask(entry, orders, parts, call):
    """One model reads every part. -> a merged answer, or None when it failed on any part (half a review is no review)."""
    merged = {"asks": [], "findings": [], "verdict": "accept"}
    for n, part in enumerate(parts):
        if n:
            time.sleep(float(os.environ.get("KL_PART_WAIT", 0)))  # free per-minute limits
        text, _ = call([entry[:3]], [{"role": "system", "content": orders}, {"role": "user", "content": part}], os.environ, post)
        got = review.parse(text)
        if not got:
            return None
        merged["asks"] += got.get("asks") or []
        merged["findings"] += got["findings"]
        merged["verdict"] = "fix first" if got.get("verdict") != "accept" else merged["verdict"]
    return merged


def run(job, orders, call=runner.call, chain=None, wanted=WANTED, files=None):
    answers, tried = [], []
    for entry in chain or CHAIN:
        if len(answers) >= wanted:
            break
        parts = review.pack(job, entry[3], files)
        got = ask(entry, orders, parts, call)
        tried.append({"model": entry[2], "parts": len(parts), "answered": bool(got)})
        if got:
            answers.append({"model": entry[2], **got})
    return {"answers": answers, "tried": tried}


def encrypt(text, cert):
    r = subprocess.run(["openssl", "cms", "-encrypt", "-aes256", "-binary", "-outform", "PEM", cert], input=text.encode(), capture_output=True, check=True)
    return r.stdout.decode()


def main(path, cert):
    with open(path, encoding="utf-8") as f:
        job = json.load(f)
    with open(os.path.join(review.HERE, "REVIEWER.md"), encoding="utf-8") as f:
        orders = f.read()
    bad = review.sensitive(review.pack(job)[0], job.get("made_up", []))
    if bad:
        print("Not sent: the pack holds " + " and ".join(bad))
        return 1
    out = run(job, orders)
    print("Tried:", json.dumps(out["tried"]))  # model names and yes/no only, never a finding
    print("ANSWER-BEGIN\n" + encrypt(json.dumps(out), cert) + "ANSWER-END")
    return 0 if out["answers"] else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
