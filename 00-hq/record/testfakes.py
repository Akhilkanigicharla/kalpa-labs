"""A fake second-family checker for the record's tests: it says yes to the answers asked for (all when nums is None) and
copies proof words from each, as the real check must (confirm.py). No network."""
import json, re

from confirm import norm
from guards import words


def prove(nums=None, fam="fam-b"):
    def check(messages, picker=None):
        text = messages[-1]["content"]
        q = words(re.search(r"<question>(.*?)</question>", text, re.S).group(1))
        out = []
        for n, a in re.findall(r"^\[(\d+)\] (.*)$", text.split("<answers>", 1)[1], re.M):
            w = norm(a).split()
            hit = next((i for i, x in enumerate(w) if x in q), None)
            if (nums is None or int(n) in nums) and hit is not None:
                out.append({"n": int(n), "proof": " ".join(w[max(0, hit - 1):hit + 5])})
        return json.dumps({"yes": out}), fam
    return check
