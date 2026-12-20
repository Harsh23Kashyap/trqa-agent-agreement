"""Discriminating-power check on the development slice (TRQA-Wiki1 test) before the protocol is sealed."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))

import trqa_score as ts  # noqa: E402

RESULTS = os.path.join(PKG, "private", "data", "trqa_results")
SPLIT = "wiki1_test"
PROJECTED_N = 1258
RESAMPLES = 2000


def design(target_name, peer_names, control_names, runs, qids):
    target = runs[target_name]
    y = ts.correctness(target, qids)
    s = ts.agreement_scores(target, [runs[p] for p in peer_names], qids)
    c = ts.agreement_scores(target, [runs[p] for p in control_names], qids)
    out = {"target": target_name, "n": len(qids), "correct": int(y.sum()),
           "auroc_agreement": ts.auroc(s, y), "auroc_control": ts.auroc(c, y),
           "agreement_by_label": {str(k): [int(((s == k) & y).sum()), int(((s == k) & ~y).sum())] for k in (0, 1, 2)},
           "control_by_label": {str(k): [int(((c == k) & y).sum()), int(((c == k) & ~y).sum())] for k in (0, 1, 2)}}
    n = len(qids)

    def stat(idx):
        return ts.auroc(s[idx], y[idx]), ts.auroc(c[idx], y[idx])

    b = ts.bootstrap(stat, n, RESAMPLES, seed=20261209)
    out["auroc_agreement_ci95"] = ts.percentile_ci(b[:, 0])
    out["auroc_control_ci95"] = ts.percentile_ci(b[:, 1])
    out["auroc_diff"] = out["auroc_agreement"] - out["auroc_control"]
    out["auroc_diff_ci95"] = ts.percentile_ci(b[:, 0] - b[:, 1])

    rng = np.random.default_rng(7)
    proj = []
    for _ in range(RESAMPLES):
        idx = rng.integers(0, n, PROJECTED_N)
        proj.append((ts.auroc(s[idx], y[idx]), ts.auroc(c[idx], y[idx])))
    proj = np.array(proj)
    lo, hi = ts.percentile_ci(proj[:, 0])
    dlo, dhi = ts.percentile_ci(proj[:, 0] - proj[:, 1])
    out["projected_at_n"] = PROJECTED_N
    out["projected_auroc_halfwidth"] = (hi - lo) / 2
    out["projected_diff_halfwidth"] = (dhi - dlo) / 2
    out["gate_k_ge_1"] = ts.gate_rule(s, y, 1)
    out["gate_k_ge_2"] = ts.gate_rule(s, y, 2)
    return out


def main(out_path):
    names = list(ts.AGENTS) + list(ts.NON_AGENTIC)
    runs = {n: ts.load_run(RESULTS, SPLIT, n) for n in names}
    qids = sorted(set.intersection(*[set(r) for r in runs.values()]))
    report = {"split": SPLIT, "n_common": len(qids), "designs": []}
    em = {a: ts.correctness(runs[a], qids) for a in ts.AGENTS}
    report["em_counts"] = {a: int(v.sum()) for a, v in em.items()}
    o1 = em["deep_research_search_o1"]
    report["discordant_vs_search_o1"] = {a: [int((o1 & ~em[a]).sum()), int((~o1 & em[a]).sum())] for a in ts.AGENTS if a != "deep_research_search_o1"}
    for target in ts.AGENTS:
        peers = [a for a in ts.AGENTS if a != target]
        report["designs"].append(design(target, peers, list(ts.NON_AGENTIC), runs, qids))
    with open(out_path, "x") as f:
        json.dump(report, f, indent=1)
        f.write("\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
