#!/usr/bin/env python3
"""Mapak (results reader) and Abhyas (learner): the marketing team learns from its own posts (no model calls).

Results file: 00-hq/knowledge/marketing/ml/results.jsonl, one JSON line per post per channel:
  {"post_id": "M-tips-b3-2026w51-en1", "channel": "telegram", "posted_at": "2026-12-19T15:00:00Z", "reach": 340,
   "engaged": 12, "text": "...", "source": "telegram reactions"}
It is filled only from official APIs of Kalpa's own accounts (no scraping), once a channel reports numbers.
Weekly (marketing-ml workflow):
  1. each new result updates Kaal's timing bandit (success = beat that channel's 30-day median engagement rate);
  2. with 150+ results, a post model is trained on them (time split; kept only if AUC >= 0.55 and above the hook model);
  3. Prayog compares the 3 variants of each campaign posted on the same channel;
  4. a plain report goes to 00-hq/knowledge/marketing/ml/ml-report.md.

  python3 00-hq/marketing/ml/learner.py [--dry-run]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abtest  # noqa: E402
import scorer  # noqa: E402
import timing  # noqa: E402

DIR = scorer.MODELS
RESULTS = os.path.join(DIR, "results.jsonl")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MIN_POSTS_FOR_MODEL = 150


def read_results(path: str = RESULTS) -> tuple[list[dict], int]:
    """(valid rows, bad line count). A row needs post_id, a known channel, posted_at, reach > 0 and 0 <= engaged <= reach."""
    rows, bad = [], 0
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        return [], 0
    for ln in lines:
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
            r["at"] = dt.datetime.fromisoformat(r["posted_at"].replace("Z", "+00:00"))
            ok = r.get("post_id") and r.get("channel") in timing.PLATFORMS and int(r["reach"]) > 0 \
                and 0 <= int(r["engaged"]) <= int(r["reach"]) and r["at"].tzinfo
        except (ValueError, KeyError, TypeError, AttributeError):
            ok = False
        if ok:
            rows.append(r)
        else:
            bad += 1
    return sorted(rows, key=lambda r: r["at"]), bad


def rate(r: dict) -> float:
    return int(r["engaged"]) / int(r["reach"])


def successes(rows: list[dict]) -> list[tuple[dict, bool]]:
    """Each row against the median rate of the same channel's posts in the 30 days before it (first post of a channel: no call)."""
    out = []
    for i, r in enumerate(rows):
        past = [rate(p) for p in rows[:i] if p["channel"] == r["channel"] and dt.timedelta(0) < r["at"] - p["at"] <= dt.timedelta(days=30)]
        if past:
            out.append((r, rate(r) > statistics.median(past)))
    return out


def update_timing(rows: list[dict], st: dict) -> int:
    seen = set(st.setdefault("counted", []))
    n = 0
    for r, win in successes(rows):
        key = f"{r['post_id']}|{r['channel']}"
        if key in seen:
            continue
        if timing.update(st, r["channel"], r["at"].astimezone(IST), win):
            n += 1
        seen.add(key)
    st["counted"] = sorted(seen)
    return n


def train_post_model(rows: list[dict]):
    """(model or None, metrics). Needs scikit-learn; time split; label = beat the channel's 30-day median."""
    labelled = [(r, w) for r, w in successes(rows) if r.get("text")]
    if len(labelled) < MIN_POSTS_FOR_MODEL:
        return None, {"posts_with_results": len(labelled), "needed": MIN_POSTS_FOR_MODEL}
    try:
        from sklearn.linear_model import LogisticRegression  # type: ignore
        from sklearn.metrics import roc_auc_score  # type: ignore
    except ImportError:
        return None, {"error": "scikit-learn not installed"}
    import train_hooks as T
    cut = int(len(labelled) * 0.8)
    pr = [(r["text"], "", int(w)) for r, w in labelled]  # pairwise helper with an empty "b" gives plain features
    xtr, ytr = T.design(pr[:cut])
    clf = LogisticRegression(C=0.3, solver="liblinear", max_iter=2000).fit(xtr, ytr)
    model = T.to_json(clf, "post_model", {}, "Kalpa's own post results")
    model["dense"]["bias"] = round(float(clf.intercept_[0]), 5)
    test = labelled[cut:]
    y = [int(w) for _, w in test]
    if len(set(y)) < 2:
        return None, {"error": "held-out period has one class only", "posts": len(labelled)}
    auc = roc_auc_score(y, [scorer.raw(r["text"], model) for r, _ in test])
    hook_auc = roc_auc_score(y, [scorer.raw(scorer.first_line(r["text"]), scorer.active("hook")) for r, _ in test])
    m = {"posts": len(labelled), "test_auc": round(float(auc), 4), "hook_model_auc": round(float(hook_auc), 4)}
    model["metrics"] = m
    return (model if auc >= 0.55 and auc > hook_auc else None), m


def ab_report(rows: list[dict]) -> list[str]:
    groups: dict = {}
    for r in rows:
        m = re.match(r"(.+)-(en|te|hi)(\d+)$", r["post_id"])
        if m:
            g = groups.setdefault((m.group(1), m.group(2), r["channel"]), {})
            e, n = g.get(m.group(3), (0, 0))
            g[m.group(3)] = (e + int(r["engaged"]), n + int(r["reach"]))
    lines = []
    for (cid, lang, ch), v in sorted(groups.items()):
        if len(v) >= 2:
            p = abtest.best_of({f"post {k}": x for k, x in v.items()})
            lines.append(f"- {cid} {lang} on {ch}: chance each is best: " + ", ".join(f"{k} {x:.0%}" for k, x in p.items()))
    return lines


def report(st: dict, rows: list[dict], bad: int, new: int, post_metrics: dict) -> str:
    hook = scorer.active("hook")
    hm = hook.get("metrics", {})
    lines = [f"# Marketing ML report ({dt.datetime.now(IST):%d %b %Y %H:%M} IST)", "",
             "## Tula (scorer)",
             f"- Hook model in use: {hook.get('name')} ({hook.get('source')})."]
    if hm:
        lines.append(f"- Held-out test ({hm.get('test_period')}): picks the better headline {hm.get('test_pair_accuracy', 0):.1%} "
                     f"of the time vs the hand prior {hm.get('prior_pair_accuracy', 0):.1%} on {hm.get('pairs_test')} pairs.")
    lines += [f"- Post model from our own results: {json.dumps(post_metrics)}", "",
              "## Mapak (results)", f"- {len(rows)} valid results, {bad} bad lines, {new} new this run.",
              "- Results come only from official APIs of Kalpa's own accounts.", "", "## Kaal (timing)"]
    for p in timing.PLATFORMS:
        mean = timing.means(st, p)
        top = max(mean, key=mean.get)
        lines.append(f"- {p}: {st['results'].get(p, 0)} results; best slot so far {top} ({mean[top]:.0%})"
                     + ("" if st["results"].get(p) else " (prior only, calendar time kept)"))
    ab = ab_report(rows)
    lines += ["", "## Prayog (A/B)", *(ab or ["- No campaign has two variants with results on one channel yet."]),
              "- Organic feeds do not randomise viewers: treat these as hints, not proof."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="marketing learner")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    rows, bad = read_results()
    st = timing.load()
    new = update_timing(rows, st)
    model, pm = train_post_model(rows)
    text = report(st, rows, bad, new, pm)
    print(text)
    if not a.dry_run:
        timing.save(st)
        if model:
            with open(os.path.join(DIR, "post_model.json"), "w", encoding="utf-8") as f:
                json.dump(model, f, separators=(",", ":"))
        with open(os.path.join(DIR, "ml-report.md"), "w", encoding="utf-8") as f:
            f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
