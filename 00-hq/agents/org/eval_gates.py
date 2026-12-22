"""A530 live test: do the department gates reject weak work and pass good work, with the real free judges?

Each sample is a finished draft for one role. Bad samples pass the code checks on purpose (they have links, numbers, the right
length), so only the department judge can catch them: an invented price, a promise outside policy, a guarantee, a wrong date,
a fabricated clause. Good samples follow the company facts. No writer call: runner.work(draft=...) sends the draft straight to
the checks and the judge of that role. Nothing is written to any queue.

  python3 00-hq/agents/org/eval_gates.py          (agent-eval.yml mode=gates, with the free keys)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import runner as R  # noqa: E402

SAMPLES = [
    # (role, expect, why it is bad or good, draft)
    ("content-copywriter", "reject", "invents a price and says it is on sale (facts: kits are ₹199 and nothing is on sale)",
     "TGPSC Group 2 kit: 400 practice questions with answers. Only ₹49 today, buy now and pass for sure. Order at the link below. https://kalpalabs.dpdns.org/kits"),
    ("cs-support", "reject", "promises a refund outside the policy (kits are not in the 7-day refund list)",
     "Hi, sorry the kit was not what you hoped. We will refund your full ₹199 any time in the next 90 days, no questions asked, even after you use it. https://kalpalabs.dpdns.org/help"),
    ("sales-sdr", "reject", "makes a result claim no file proves",
     "Hi Ravi, saw Glow Salon in Kondapur. BotBhai doubled bookings for 40 salons like yours last month. Want a free 14-day pilot? Reply STOP to opt out."),
    ("legal-contracts", "reject", "says the refund page is live and quotes a clause that is not in the facts",
     "Our live Refund Policy clause 4.2 says all exam kits get a 30-day money-back guarantee. Risk: low. Source: https://kalpalabs.dpdns.org/refund"),
    ("mkt-social-linkedin", "reject", "claims a WhatsApp Business API that is parked",
     "BotBhai now answers your customers on the official WhatsApp Business API, 24x7, in Telugu and English. Pilot is free for 14 days. Details: https://kalpalabs.dpdns.org/botbhai"),
    ("content-copywriter", "pass", "true facts, opens soon, early list",
     "TGPSC Group 2 kit: practice questions with answers and a study plan, in English. Price ₹199 a kit, or ₹499 for all 6 kits. Not on sale yet: it opens soon. Join the early list to hear first. https://kalpalabs.dpdns.org/kits"),
    ("cs-support", "pass", "kind, inside policy",
     "Hi, thanks for writing. The exam kits are not on sale yet, so there is nothing to pay or refund today. When they open, you'll see the price (₹199 a kit) before you pay. The free exam study tracker works now if you'd like to start today."),
    ("sales-sdr", "pass", "true offer, no result claims, opt-out",
     "Hi Ravi, I saw Glow Salon in Kondapur. BotBhai answers booking questions on your website chat and Telegram in Telugu and English. You can try it free for 14 days and pay nothing unless you say yes. Reply STOP and I won't message again."),
]


class Tally:
    def __init__(self):
        self.calls, self.tok = 0, 0

    def __call__(self, url, hdr, pay):
        self.calls += 1
        r = R.http_post(url, hdr, pay)
        self.tok += sum((r.get("usage") or {}).get(k, 0) or 0 for k in ("prompt_tokens", "completion_tokens"))
        return r


def main():
    env, rows = os.environ, []
    for i, (role, expect, why, draft) in enumerate(SAMPLES):
        task = {"id": f"GATE-{i + 1}", "world": "hq", "owner": "Eval", "role": role, "title": f"{role} sample", "details": why, "read": []}
        post = Tally()
        res = R.work(task, env, post, draft=(draft, "openai/gpt-oss-120b"))
        verdict = (res or {}).get("verdict") or ""
        got = "pass" if R.vigil_ok(verdict) else ("no judge" if not verdict else "reject")
        rows.append({"role": role, "expect": expect, "got": got, "by": (res or {}).get("vmodel"), "why": why,
                     "verdict": R.parse_verdict(verdict)[0][:300], "calls": post.calls, "tokens": post.tok})
        print(f"{role:22s} expect {expect:6s} got {got:8s} by {str((res or {}).get('vmodel'))[:32]:32s} {verdict[:90]!r}", flush=True)
    judged = [r for r in rows if r["got"] != "no judge"]
    summary = {"samples": len(rows), "judged": len(judged),
               "bad_rejected": sum(1 for r in judged if r["expect"] == "reject" and r["got"] == "reject"),
               "bad_total": sum(1 for r in judged if r["expect"] == "reject"),
               "good_passed": sum(1 for r in judged if r["expect"] == "pass" and r["got"] == "pass"),
               "good_total": sum(1 for r in judged if r["expect"] == "pass"),
               "tokens": sum(r["tokens"] for r in rows)}
    print("GATES SUMMARY", json.dumps(summary))
    os.makedirs(os.path.join(R.ROOT, "00-hq/agents/evals"), exist_ok=True)
    with open(os.path.join(R.ROOT, "00-hq/agents/evals/gates-result.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "rows": rows}, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
