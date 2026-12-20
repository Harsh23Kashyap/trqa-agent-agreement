"""Scoring and agreement statistics for released TRQA agent outputs.

Written separately from the authors' scorer; the matching rule follows the paper (Section 4) and the
call the released evaluation makes (first number in the string, 3-decimal rounding).
"""
import json
import math
import os
import re

import numpy as np
from scipy.stats import beta, rankdata

NUMBER = re.compile(r"[-+]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\d*\.\d+)")
TOLERANCES = (10.0, 20.0, 50.0, 90.0)
AGENTS = ("deep_research_react", "deep_research_search_o1", "deep_research_search_r1")
NON_AGENTIC = ("qwen-2.5-7b-instruct_no_retrieval", "qwen-2.5-7b-instruct_single_retrieval_e5")


def first_number(value):
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    m = NUMBER.search(text)
    if m:
        try:
            return float(m.group(0).replace(",", ""))
        except ValueError:
            return None
    try:
        return float(text)
    except ValueError:
        return None


def canonical(value, decimals=3):
    x = first_number(value)
    if x is None or math.isnan(x) or math.isinf(x):
        return None
    return round(x, decimals)


def exact(prediction, gold):
    p, g = canonical(prediction), canonical(gold)
    return p is not None and g is not None and p == g


def soft(prediction, gold, pct):
    p, g = canonical(prediction), canonical(gold)
    if p is None or g is None:
        return False
    if g == 0:
        return p == 0
    return abs(p - g) <= (pct / 100.0) * abs(g)


def agree(a, b):
    x, y = canonical(a), canonical(b)
    return x is not None and y is not None and x == y


def load_run(results_dir, split, run):
    path = os.path.join(results_dir, split, f"generation_{run}", "evaluation_results_per_query_metrics.jsonl")
    rows = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                rows[r["qid"]] = r
    return rows


def rescore(rows):
    """Recompute EM and SM for one run; returns counts and the number of records that disagree with the stored fields."""
    n = len(rows)
    em = sum(exact(r["prediction"], r["gt_answer"]) for r in rows.values())
    sm = {pct: sum(soft(r["prediction"], r["gt_answer"], pct) for r in rows.values()) for pct in TOLERANCES}
    em_mismatch = [q for q, r in rows.items() if bool(r["exact_match"]) != exact(r["prediction"], r["gt_answer"])]
    sm_mismatch = []
    for q, r in rows.items():
        stored = r.get("soft_matches") or {}
        for pct in TOLERANCES:
            key = str(pct)
            if key in stored and bool(stored[key]) != soft(r["prediction"], r["gt_answer"], pct):
                sm_mismatch.append((q, pct))
    return {"n": n, "em_count": em, "sm_counts": {str(k): v for k, v in sm.items()},
            "em_pct": round(100 * em / n, 2), "sm_pct": {str(k): round(100 * v / n, 2) for k, v in sm.items()},
            "em_record_mismatches": em_mismatch, "sm_record_mismatches": sm_mismatch}


def agreement_scores(target, peers, qids):
    """Number of peer runs whose answer equals the target run's answer, per query."""
    return np.array([sum(agree(target[q]["prediction"], p[q]["prediction"]) for p in peers) for q in qids], dtype=float)


def correctness(run, qids):
    return np.array([exact(run[q]["prediction"], run[q]["gt_answer"]) for q in qids], dtype=bool)


def auroc(scores, labels):
    """Mann-Whitney AUROC with ties counted as one half; nan when one class is empty."""
    scores = np.asarray(scores, dtype=float)
    labels = np.asarray(labels, dtype=bool)
    n_pos = int(labels.sum())
    n_neg = len(labels) - n_pos
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    ranks = rankdata(scores, method="average")
    return float((ranks[labels].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))


def bootstrap(stat, n, resamples, seed):
    """Percentile bootstrap over independent query indices; stat(idx) returns a float or a tuple of floats."""
    rng = np.random.default_rng(seed)
    return np.array([stat(rng.integers(0, n, n)) for _ in range(resamples)], dtype=float)


def percentile_ci(samples, level=0.95):
    samples = np.asarray(samples, dtype=float)
    samples = samples[~np.isnan(samples)]
    lo, hi = np.percentile(samples, [100 * (1 - level) / 2, 100 * (1 + level) / 2])
    return float(lo), float(hi)


def clopper_pearson(k, n, level=0.95):
    if n == 0:
        return float("nan"), float("nan")
    a = (1 - level) / 2
    lo = 0.0 if k == 0 else float(beta.ppf(a, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a, k + 1, n - k))
    return lo, hi


def gate_rule(scores, labels, threshold):
    """Answer when the agreement count reaches the threshold, abstain otherwise."""
    scores = np.asarray(scores)
    labels = np.asarray(labels, dtype=bool)
    answered = scores >= threshold
    n_ans = int(answered.sum())
    k_ok = int(labels[answered].sum())
    return {"threshold": threshold, "answered": n_ans, "n": int(len(scores)), "coverage": n_ans / len(scores),
            "correct_among_answered": k_ok,
            "accuracy_answered": (k_ok / n_ans) if n_ans else float("nan"),
            "accuracy_answered_cp95": clopper_pearson(k_ok, n_ans),
            "correct_total": int(labels.sum()), "recall_of_correct": (k_ok / labels.sum()) if labels.sum() else float("nan")}
