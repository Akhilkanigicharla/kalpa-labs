#!/usr/bin/env python3
"""Train Tula's hook model on the Upworthy Research Archive (runs in the marketing-ml workflow; needs scikit-learn).

Data: Matias et al., "The Upworthy Research Archive, a time series of 32,487 experiments in U.S. media", Scientific Data
(2021), CC BY 4.0, public packages on OSF project jd64p. Each test showed several headlines for the same story to random
readers; we learn which headline of a pair got the higher click rate (pairwise logistic regression on feature differences).
Rows from 25 Jun 2013 to 10 Jan 2014 are skipped (the archive's own warning about randomisation problems then).
Honest evaluation: tests are split by date (train on the earlier 80%, test on the latest 20%); the model is kept only if it
picks the better headline more often than the hand prior AND more often than 52% (Gligoric et al. 2023 reached 54.4%).

  python3 00-hq/marketing/ml/train_hooks.py [--csv path-or-url] [--out dir] [--dry-run]
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import os
import random
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import features as F  # noqa: E402
import scorer  # noqa: E402

OSF = "https://api.osf.io/v2/nodes/jd64p/files/osfstorage/"
UA = "KalpaLabsML/1.0 (https://kalpalabs.dpdns.org)"
SKIP = (dt.date(2013, 6, 25), dt.date(2014, 1, 10))
MIN_IMPRESSIONS = 500


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def osf_package_files(url: str = OSF, depth: int = 0) -> list[tuple[str, str]]:
    """(name, download url) of every '*packages*.csv' in the public OSF project (walks folders, follows pagination)."""
    out = []
    while url and depth < 4:
        page = json.loads(_get(url))
        for item in page.get("data", []):
            a, links = item.get("attributes", {}), item.get("links", {})
            if a.get("kind") == "folder":
                sub = item.get("relationships", {}).get("files", {}).get("links", {}).get("related", {}).get("href")
                if sub:
                    out += osf_package_files(sub, depth + 1)
            elif "packages" in a.get("name", "").lower() and a.get("name", "").lower().endswith(".csv"):
                out.append((a["name"], links.get("download")))
        url = (page.get("links") or {}).get("next")
    return out


def read_rows(sources: list[str]) -> list[dict]:
    rows = []
    for src in sources:
        raw = _get(src) if src.startswith("http") else open(src, "rb").read()
        rows += list(csv.DictReader(io.StringIO(raw.decode("utf-8", errors="replace"))))
    return rows


def tests_from(rows: list[dict]) -> list[tuple[dt.date, list[tuple[str, float]]]]:
    """[(date, [(headline, click rate), ...])] per clickability test, headlines merged, small cells and bad dates dropped."""
    by: dict = {}
    for r in rows:
        tid, head = r.get("clickability_test_id"), (r.get("headline") or "").strip()
        try:
            imp, clk = int(float(r.get("impressions") or 0)), int(float(r.get("clicks") or 0))
            day = dt.date.fromisoformat((r.get("created_at") or "")[:10])
        except ValueError:
            continue
        if not tid or not head or SKIP[0] <= day <= SKIP[1]:
            continue
        t = by.setdefault(tid, {"day": day, "h": {}})
        c = t["h"].setdefault(head, [0, 0])
        c[0] += imp
        c[1] += clk
        t["day"] = min(t["day"], day)
    out = []
    for t in by.values():
        hs = [(h, c / i) for h, (i, c) in t["h"].items() if i >= MIN_IMPRESSIONS]
        if len(hs) >= 2:
            out.append((t["day"], hs))
    return sorted(out, key=lambda x: x[0])


def pairs(tests, rng: random.Random):
    """(text_a, text_b, label) with label 1 when a had the higher click rate; orientation randomised."""
    out = []
    for _, hs in tests:
        hs = sorted(hs, key=lambda x: -x[1])
        for lose, rate in hs[1:]:
            if rate == hs[0][1]:
                continue
            a, b = (hs[0][0], lose)
            out.append((a, b, 1) if rng.random() < 0.5 else (b, a, 0))
    return out


def design(prs):
    """Sparse difference matrix: dense features then hashed buckets."""
    from scipy.sparse import csr_matrix  # type: ignore
    data, ind, ptr, y = [], [], [0], []
    nd = len(F.DENSE)
    for a, b, lab in prs:
        (da, ha), (db, hb) = F.vector(a), F.vector(b)
        row = {i: da[i] - db[i] for i in range(nd) if F.DENSE[i] != "bias"}
        for k in set(ha) | set(hb):
            row[nd + k] = ha.get(k, 0.0) - hb.get(k, 0.0)
        for k, v in row.items():
            if v:
                ind.append(k)
                data.append(v)
        ptr.append(len(ind))
        y.append(lab)
    return csr_matrix((data, ind, ptr), shape=(len(prs), nd + F.HASH_DIM)), y


def to_json(clf, name: str, metrics: dict, source: str) -> dict:
    w = clf.coef_[0]
    nd = len(F.DENSE)
    return {"name": name, "dense": {F.DENSE[i]: round(float(w[i]), 5) for i in range(nd) if F.DENSE[i] != "bias" and abs(w[i]) > 1e-6},
            "hash": {str(i - nd): round(float(w[i]), 5) for i in range(nd, len(w)) if abs(w[i]) > 1e-5},
            "metrics": metrics, "source": source, "trained": dt.date.today().isoformat(), "hash_dim": F.HASH_DIM}


def pair_accuracy(prs, model: dict) -> float:
    if not prs:
        return 0.0
    ok = sum((scorer.raw(a, model) > scorer.raw(b, model)) == bool(lab) for a, b, lab in prs)
    return ok / len(prs)


def train(tests, seed: int = 11) -> tuple[dict | None, dict]:
    from sklearn.linear_model import LogisticRegression  # type: ignore
    rng = random.Random(seed)
    n = len(tests)
    cut, vcut = int(n * 0.8), int(n * 0.7)
    tr, va, te = pairs(tests[:vcut], rng), pairs(tests[vcut:cut], rng), pairs(tests[cut:], rng)
    if min(len(tr), len(va), len(te)) < 30:
        return None, {"error": f"too few pairs (train {len(tr)}, val {len(va)}, test {len(te)})"}
    xtr, ytr = design(tr)
    best = None
    for c in (0.03, 0.1, 0.3, 1.0):
        clf = LogisticRegression(C=c, fit_intercept=False, solver="liblinear", max_iter=2000).fit(xtr, ytr)
        acc = pair_accuracy(va, to_json(clf, "tmp", {}, ""))
        if not best or acc > best[0]:
            best = (acc, c)
    xall, yall = design(tr + va)
    clf = LogisticRegression(C=best[1], fit_intercept=False, solver="liblinear", max_iter=2000).fit(xall, yall)
    metrics = {"tests": n, "pairs_train": len(tr) + len(va), "pairs_test": len(te), "C": best[1],
               "test_period": f"{tests[cut][0]}..{tests[-1][0]}", "split": "by date (latest 20% held out)"}
    model = to_json(clf, "hook_model", metrics, "Upworthy Research Archive (Matias et al. 2021, CC BY 4.0)")
    metrics["test_pair_accuracy"] = round(pair_accuracy(te, model), 4)
    metrics["prior_pair_accuracy"] = round(pair_accuracy(te, scorer.PRIOR), 4)
    model["metrics"] = metrics
    keep = metrics["test_pair_accuracy"] > max(0.52, metrics["prior_pair_accuracy"])
    return (model if keep else None), metrics


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="train the Upworthy hook model")
    ap.add_argument("--csv", action="append", help="local path or URL of a packages CSV (default: discover on OSF)")
    ap.add_argument("--out", default=scorer.MODELS)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    sources = a.csv or [u for _, u in osf_package_files() if u]
    if not sources:
        print("train_hooks: no packages CSV found on OSF; the prior stays in use")
        return 0
    tests = tests_from(read_rows(sources))
    model, metrics = train(tests)
    print("train_hooks:", json.dumps(metrics))
    if model and not a.dry_run:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "hook_model.json"), "w", encoding="utf-8") as f:
            json.dump(model, f, separators=(",", ":"))
        print("train_hooks: hook_model.json written (beat the prior on the held-out period)")
    elif not model:
        print("train_hooks: not kept (did not beat the prior and 52% on the held-out period); the prior stays")
    return 0


if __name__ == "__main__":
    sys.exit(main())
