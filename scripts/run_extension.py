"""Sealed extension run: cross-agent answer agreement as a label-free confidence signal on TRQA-Wiki2 test.

Usage: python scripts/run_extension.py <run-name>
Refuses to start if the protocol seal is broken, and refuses to overwrite an earlier run.
"""
import hashlib
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
TOOLKIT = os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit")
sys.path.insert(0, TOOLKIT)

import trqa_score as ts  # noqa: E402
from prt import integrity  # noqa: E402

SPLIT = "wiki2_test"
TARGET = "deep_research_search_o1"
PEERS = ("deep_research_react", "deep_research_search_r1")
CONTROL = ts.NON_AGENTIC
SEEDS = (1, 2, 3, 4, 5)
RESAMPLES = 10000
DEV_THRESHOLD = 1
TABLE5_WIKI2 = {
    "deep_research_react": {"em": 5.32, "10.0": 15.42, "20.0": 16.37, "50.0": 23.84, "90.0": 38.55},
    "deep_research_search_o1": {"em": 6.12, "10.0": 17.48, "20.0": 19.95, "50.0": 29.09, "90.0": 50.31},
    "deep_research_search_r1": {"em": 4.85, "10.0": 14.47, "20.0": 16.53, "50.0": 26.23, "90.0": 55.25},
}


def half_of(qid):
    return int(hashlib.sha256(qid.encode()).hexdigest(), 16) % 2


def small_integer(value):
    x = ts.canonical(value)
    return x is not None and float(x).is_integer() and 0 <= x <= 100


def ci_over_seeds(stat, n):
    per_seed = []
    for seed in SEEDS:
        b = ts.bootstrap(stat, n, RESAMPLES, seed)
        per_seed.append(b)
    first = per_seed[0]
    if first.ndim == 1:
        first = first[:, None]
        per_seed = [p[:, None] for p in per_seed]
    cis = [[ts.percentile_ci(p[:, j]) for j in range(first.shape[1])] for p in per_seed]
    return cis


def analyse(runs, qids):
    target = runs[TARGET]
    y = ts.correctness(target, qids)
    s = ts.agreement_scores(target, [runs[p] for p in PEERS], qids)
    c = ts.agreement_scores(target, [runs[p] for p in CONTROL], qids)
    n = len(qids)
    out = {"n": n, "correct": int(y.sum()), "auroc_agreement": ts.auroc(s, y), "auroc_control": ts.auroc(c, y)}
    out["auroc_diff"] = out["auroc_agreement"] - out["auroc_control"]
    cis = ci_over_seeds(lambda idx: (ts.auroc(s[idx], y[idx]), ts.auroc(c[idx], y[idx]),
                                     ts.auroc(s[idx], y[idx]) - ts.auroc(c[idx], y[idx])), n)
    out["ci95_by_seed"] = {str(seed): {"agreement": ci[0], "control": ci[1], "diff": ci[2]} for seed, ci in zip(SEEDS, cis)}
    out["auroc_agreement_ci95"] = cis[0][0]
    out["auroc_control_ci95"] = cis[0][1]
    out["auroc_diff_ci95"] = cis[0][2]
    out["seed_spread_max"] = float(max(abs(a - b) for ci in cis for k in range(3) for a, b in zip(ci[k], cis[0][k])))
    disc = int((y & (s != c)).sum())
    out["floors"] = {"correct": int(y.sum()), "positive_floor_30_met": bool(y.sum() >= 30),
                     "correct_with_k_ne_c": disc, "discordant_floor_20_met": bool(disc >= 20)}
    out["agreement_by_label"] = {str(k): [int(((s == k) & y).sum()), int(((s == k) & ~y).sum())] for k in (0, 1, 2)}
    out["control_by_label"] = {str(k): [int(((c == k) & y).sum()), int(((c == k) & ~y).sum())] for k in (0, 1, 2)}

    gate = ts.gate_rule(s, y, DEV_THRESHOLD)
    abst = s < DEV_THRESHOLD
    k_abst = int(y[abst].sum())
    gate["abstained"] = int(abst.sum())
    gate["correct_among_abstained"] = k_abst
    gate["accuracy_abstained_cp95"] = ts.clopper_pearson(k_abst, int(abst.sum()))
    gate["overall_accuracy"] = float(y.mean())
    gate["overall_accuracy_cp95"] = ts.clopper_pearson(int(y.sum()), n)
    out["gate_dev_threshold"] = gate

    halves = np.array([half_of(q) for q in qids])
    choose = {}
    for t in (1, 2):
        g = ts.gate_rule(s[halves == 0], y[halves == 0], t)
        if g["coverage"] >= 0.10:
            choose[t] = g["accuracy_answered"]
    t_star = max(choose, key=choose.get) if choose else DEV_THRESHOLD
    out["split_half_threshold"] = {"chosen_on_half_0": t_star, "half_0": ts.gate_rule(s[halves == 0], y[halves == 0], t_star),
                                   "tested_on_half_1": ts.gate_rule(s[halves == 1], y[halves == 1], t_star)}

    pooled = []
    for tgt in ts.AGENTS:
        others = [runs[a] for a in ts.AGENTS if a != tgt]
        yy = ts.correctness(runs[tgt], qids)
        ss = ts.agreement_scores(runs[tgt], others, qids)
        pooled.append({"target": tgt, "correct": int(yy.sum()), "auroc_agreement": ts.auroc(ss, yy)})
    out["each_agent_as_target"] = pooled

    r1 = runs["deep_research_search_r1"]
    y1 = ts.correctness(r1, qids)
    s1 = ts.agreement_scores(r1, [runs[a] for a in ts.AGENTS if a != "deep_research_search_r1"], qids)
    rec = np.array([float(r1[q].get("entity_recall", np.nan)) for q in qids])
    ok = ~np.isnan(rec)
    out["search_r1_gold_recall_reference"] = {
        "n_with_recall": int(ok.sum()), "auroc_entity_recall": ts.auroc(rec[ok], y1[ok]), "auroc_agreement": ts.auroc(s1[ok], y1[ok]),
        "diff_ci95": ci_over_seeds(lambda idx: ts.auroc(s1[ok][idx], y1[ok][idx]) - ts.auroc(rec[ok][idx], y1[ok][idx]), int(ok.sum()))[0][0]}

    small = np.array([small_integer(target[q]["prediction"]) for q in qids])
    out["by_prediction_type"] = {
        name: {"n": int(m.sum()), "correct": int(y[m].sum()), "auroc_agreement": ts.auroc(s[m], y[m])}
        for name, m in (("small_integer_0_to_100", small), ("other", ~small))}

    majority = 0
    for i, q in enumerate(qids):
        answers = [runs[a][q]["prediction"] for a in ts.AGENTS]
        chosen = target[q]["prediction"]
        for a in answers:
            if sum(ts.agree(a, b) for b in answers) >= 2:
                chosen = a
                break
        majority += ts.exact(chosen, target[q]["gt_answer"])
    out["majority_selection"] = {"correct": int(majority), "n": n, "target_alone_correct": int(y.sum())}
    return out, s, c, y


def check_inputs(pkg, results_dir):
    bad = []
    with open(os.path.join(pkg, "environment", "inputs.sha256")) as f:
        for line in f:
            digest, rel = line.split()
            if rel.startswith(SPLIT + "/"):
                path = os.path.join(results_dir, rel)
                if not os.path.exists(path) or integrity.sha256_file(path) != digest:
                    bad.append(rel)
    return bad


def main(run_name, pkg=PKG, results_dir=None):
    problems = integrity.check_seal(pkg)
    if problems:
        print("seal check failed: " + "; ".join(problems), file=sys.stderr)
        return 2
    results_dir = results_dir or os.path.join(pkg, "private", "data", "trqa_results")
    out_dir = os.path.join(pkg, "results", "extension", run_name)
    if os.path.exists(out_dir):
        print(f"refusing to overwrite {out_dir}", file=sys.stderr)
        return 3
    bad = check_inputs(pkg, results_dir)
    if bad:
        print("input hash check failed: " + "; ".join(bad), file=sys.stderr)
        return 4
    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")
    started = time.time()
    integrity.append_progress(progress, {"event": "start", "run": run_name, "t": time.strftime("%Y-%m-%dT%H:%M:%S")})

    names = list(ts.AGENTS) + list(CONTROL)
    runs = {n: ts.load_run(results_dir, SPLIT, n) for n in names}
    qids = sorted(set.intersection(*[set(r) for r in runs.values()]))
    integrity.append_progress(progress, {"event": "loaded", "n_common": len(qids)})

    replay = {}
    for agent, cells in TABLE5_WIKI2.items():
        r = ts.rescore(runs[agent])
        ours = {"em": r["em_pct"], **r["sm_pct"]}
        replay[agent] = {"em_count": r["em_count"], "n": r["n"], "cells_off": [k for k, v in cells.items() if abs(ours[k] - v) > 1e-9],
                         "ours": ours, "em_record_mismatches": len(r["em_record_mismatches"]), "sm_record_mismatches": len(r["sm_record_mismatches"])}
    integrity.append_progress(progress, {"event": "replay_done"})

    summary, s, c, y = analyse(runs, qids)
    summary["replay_table5_wiki2"] = replay
    summary["run"] = run_name
    summary["seconds"] = round(time.time() - started, 2)
    with integrity.open_new(os.path.join(out_dir, "summary.json")) as f:
        json.dump(summary, f, indent=1)
        f.write("\n")
    private_dir = os.path.join(pkg, "private", "runs", run_name)
    with integrity.open_new(os.path.join(private_dir, "per_query.jsonl")) as f:
        for q, si, ci, yi in zip(qids, s, c, y):
            f.write(json.dumps({"qid": q, "agreement": int(si), "control": int(ci), "correct": bool(yi)}) + "\n")
    integrity.append_progress(progress, {"event": "done", "seconds": summary["seconds"]})
    print(json.dumps({k: summary[k] for k in ("n", "correct", "auroc_agreement", "auroc_agreement_ci95", "auroc_control",
                                              "auroc_diff", "auroc_diff_ci95")}))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    sys.exit(main(sys.argv[1]))
