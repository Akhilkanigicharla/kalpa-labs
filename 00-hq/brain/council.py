"""A council of free models for hard questions (24 Dec 2026, Akhil: "setup andrew karpathy to our company brain").

The method is Andrej Karpathy's llm-council (github.com/karpathy/llm-council, read 24 Dec 2026; no licence file, so this
is our own code for the same three steps, not a copy): 1) four models (config size) answer the same question on their own,
2) each of them ranks the others' answers with the authors hidden ("Answer A", "Answer B"), 3) a chairman model reads the
answers and the rankings and writes the one final answer. Karpathy's version calls four paid models through OpenRouter;
ours uses only the brain's free models (Akhil: "Stay fully free"), three members from three different model families
(judges favour their own family), all steps in parallel, 30 s per call. One council question = 3 + 3 + 1 = 7 calls."""
import re
import time
from concurrent.futures import ThreadPoolExecutor

LABELS = "ABCDEF"
RANK_ASK = ("You are one judge on a council. Below are the company records, a question, and {n} answers written by "
            "different AI models, with the authors hidden. Check each answer against the records: is every fact and "
            "number in the records, does it answer what was asked, is it clear? Give each answer one or two lines. "
            "Then end with the line RANKING: and the answer letters best first, one per line, like:\nRANKING:\n1. Answer B\n"
            "2. Answer A")
CHAIR_ASK = ("You chair a council of AI models. They answered the question below on their own, then ranked each other's "
             "answers without knowing who wrote which. Using the company records as the only source of facts, write the "
             "one final answer for Akhil: keep what the best-ranked answers got right, drop anything the records do not "
             "support, say plainly where the council disagreed if it matters, and cite the records as [n] like the "
             "answers do. Short, plain sentences.")


def ranking(text, labels):
    """The letters from a judge's RANKING: section, best first (the whole text if the section is missing)."""
    part = text.split("RANKING:")[-1] if "RANKING:" in text else text
    out = []
    for letter in re.findall(r"Answer\s+([A-F])\b", part):
        if letter in labels and letter not in out:
            out.append(letter)
    return out


def fam(models, mid):
    return models.models.get(mid, {}).get("family", mid)


def pick(models, cfg, tried=(), seated=()):
    """Ready members, one per model family, in the configured order (the first `size` sit; the rest are reserves).
    tried: ids already asked; seated: ids that answered, whose families are taken."""
    members, families = [], {fam(models, m) for m in seated}
    for mid in cfg.get("members", []):
        f = fam(models, mid)
        if f not in families and mid not in tried and models.ready(mid):
            members.append(mid)
            families.add(f)
    return members


def convene(models, cfg, system, user, max_tokens=700):
    """(final text, label, notes) or (None, None, notes) when fewer than two members could answer."""
    start, want = time.time(), cfg.get("size", 3)
    members = pick(models, cfg)[:want]
    notes = {"members": members}
    if len(members) < 2:
        return None, None, notes

    def one(mid, msgs, tokens):
        text, _ = models.ask(msgs, max_tokens=tokens, job="council", trim=True, partial_ok=True, quick=True, only=[mid])
        return mid, text

    ask = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    with ThreadPoolExecutor(len(members)) as pool:  # step 1: every member answers on its own
        answers = [(mid, t) for mid, t in pool.map(lambda m: one(m, ask, max_tokens), members) if t]
    tried = set(members)
    while len(answers) < want:  # a busy member (24 Dec: per-minute 429s) is replaced by a ready one from another family
        spare = pick(models, cfg, tried=tried, seated=[m for m, _ in answers])
        if not spare:
            break
        tried.add(spare[0])
        mid, text = one(spare[0], ask, max_tokens)
        if text:
            answers.append((mid, text))
    notes["answered"] = [m for m, _ in answers]
    if len(answers) < 2:
        return (answers[0][1], f"council: only {answers[0][0]} answered", notes) if answers else (None, None, notes)
    labels = LABELS[:len(answers)]
    shown = "\n\n".join(f"Answer {lab}:\n{text}" for lab, (_, text) in zip(labels, answers))
    judge = [{"role": "system", "content": RANK_ASK.format(n=len(answers))},
             {"role": "user", "content": f"{user[:6000]}\n\n{shown}"}]
    with ThreadPoolExecutor(len(answers)) as pool:  # step 2: every member ranks the anonymous answers
        votes = [ranking(t, labels) for _, t in pool.map(lambda a: one(a[0], judge, 400), answers) if t]
    score = {lab: 0.0 for lab in labels}
    for vote in votes:
        for pos, lab in enumerate(vote, 1):
            score[lab] += pos
        for lab in labels:  # an answer a judge left off its ranking counts as last, never as best
            score[lab] += len(labels) if lab not in vote else 0
    counted = max(1, len(votes))
    order = sorted(labels, key=lambda lab: score[lab] / counted if votes else labels.index(lab))
    notes["ranks"] = {answers[labels.index(lab)][0]: round(score[lab] / counted, 2) for lab in labels}
    ranked = "\n\n".join(f"Answer {lab} (average rank {score[lab] / counted:.1f}):\n{answers[labels.index(lab)][1]}"
                         for lab in order)
    chair_msgs = [{"role": "system", "content": f"{system}\n\n{CHAIR_ASK}"},
                  {"role": "user", "content": f"{user}\n\nThe council's answers, best ranked first:\n\n{ranked}"}]
    for mid in [m for m in cfg.get("chairman", []) if models.ready(m)]:  # step 3: the chairman writes the final answer
        text, _ = models.ask(chair_msgs, max_tokens=900, job="council", trim=True, partial_ok=True, quick=True, only=[mid])
        if text:
            notes.update(chair=mid, secs=round(time.time() - start))
            return text, f"council: {len(notes['answered'])} of {want} answered ({', '.join(notes['answered'])}); chair {mid}", notes
    best = answers[labels.index(order[0])]  # no chairman free: the best-ranked member's answer stands
    notes["secs"] = round(time.time() - start)
    return best[1], f"council of {', '.join(notes['answered'])}; no chair free, best-ranked {best[0]}", notes
