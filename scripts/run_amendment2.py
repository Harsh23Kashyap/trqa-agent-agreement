"""AMENDMENT-2 confirmatory run on TRQA-Ecommerce test.

Usage: python scripts/run_amendment2.py <run-name>
Uses the statistics of the AMENDMENT-1 runner unchanged (imported, not copied). Differences from that runner:
statistics that are undefined in the full cohort (a stratum with no correct or no wrong answer) are written as
null instead of crashing the percentile step, a permutation p-value is null when the observed AUROC is
undefined, and a decision on an undefined value is "inconclusive (undefined)".
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import run_amendment as ra  # noqa: E402
from run_amendment import cn, integrity, ts  # noqa: E402

SPLIT = "ecommerce_test"
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json"]
INPUTS = "environment/inputs-ecommerce.sha256"
DECISIONS = "environment/amendment-2-decisions.json"


def finite(x):
    return x is not None and not (isinstance(x, float) and math.isnan(x))


def summarise_safe(point, per_seed):
    out = {}
    first_seed = min(per_seed)
    for key, value in point.items():
        cis = {}
        for s in per_seed:
            arr = per_seed[s][key]
            cis[str(s)] = list(ts.percentile_ci(arr)) if np.isfinite(arr).any() else [None, None]
        first = cis[str(first_seed)]
        lows = [c[0] for c in cis.values() if c[0] is not None]
        highs = [c[1] for c in cis.values() if c[1] is not None]
        node = {"point": float(value) if np.isfinite(value) else None, "ci95": first, "ci95_by_seed": cis,
                "lower_min_over_seeds": min(lows) if lows else None, "upper_max_over_seeds": max(highs) if highs else None,
                "resamples_with_nan": int(np.isnan(per_seed[first_seed][key]).sum())}
        cursor = out
        parts = key.split("/")
        for p in parts[:-1]:
            cursor = cursor.setdefault(p, {})
        cursor[parts[-1]] = node
    return out


def decide_safe(summary, rule):
    try:
        est = cn.resolve(summary, rule["estimate"])
        lo, hi = cn.resolve(summary, rule["interval"])
    except (KeyError, IndexError, TypeError):
        return {"name": rule["name"], "outcome": "inconclusive (undefined)", "reason": "pointer missing"}
    if not (finite(est) and finite(lo) and finite(hi)):
        return {"name": rule["name"], "estimate": est, "interval": [lo, hi], "null_value": rule["null_value"],
                "outcome": "inconclusive (undefined)"}
    return cn.decide(summary, rule)


def main(run_name, pkg=PKG, results_dir=None):
    for seal in SEALS:
        if not os.path.exists(os.path.join(pkg, seal)):
            print(f"seal missing: {seal}", file=sys.stderr)
            return 2
        problems = integrity.check_seal(pkg, seal)
        if problems:
            print(f"seal check failed ({seal}): " + "; ".join(problems), file=sys.stderr)
            return 2
    results_dir = results_dir or os.path.join(pkg, "private", "data", "trqa_results")
    out_dir = os.path.join(pkg, "results", "amendment", run_name)
    if os.path.exists(out_dir):
        print(f"refusing to overwrite {out_dir}", file=sys.stderr)
        return 3
    bad = ra.check_inputs(pkg, INPUTS, results_dir, SPLIT)
    if bad:
        print("input hash check failed: " + "; ".join(bad), file=sys.stderr)
        return 4
    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")
    started = time.time()
    integrity.append_progress(progress, {"event": "start", "run": run_name, "split": SPLIT, "t": time.strftime("%Y-%m-%dT%H:%M:%S")})

    names = list(ts.AGENTS) + list(ra.CONTROL)
    runs = {nm: ts.load_run(results_dir, SPLIT, nm) for nm in names}
    qids = sorted(set.intersection(*[set(r) for r in runs.values()]))
    n = len(qids)
    vals = {nm: [ts.canonical(runs[nm][q]["prediction"]) for q in qids] for nm in names}
    code_list, ncodes = cn.encode([vals[nm] for nm in names])
    codes = dict(zip(names, code_list))
    correct = {a: ts.correctness(runs[a], qids) for a in ts.AGENTS}
    integrity.append_progress(progress, {"event": "loaded", "n_common": n, "per_run_ids": {nm: len(r) for nm, r in runs.items()}})

    target = ra.units_for(ra.TARGET, codes, vals, correct, n)
    pooled = [ra.units_for(a, codes, vals, correct, n) for a in ts.AGENTS]
    check_k = ts.agreement_scores(runs[ra.TARGET], [runs[p] for p in ts.AGENTS if p != ra.TARGET], qids)
    check_c = ts.agreement_scores(runs[ra.TARGET], [runs[c] for c in ra.CONTROL], qids)
    consistency = {"k_equals_sealed_scorer": bool(np.array_equal(check_k, target["k"])),
                   "c_equals_sealed_scorer": bool(np.array_equal(check_c, target["c"]))}
    clusters = [ra.cluster_of(q) for q in qids]
    sizes = np.unique(clusters, return_counts=True)[1]
    cluster_ok = len(sizes) >= 100 and sizes.max() <= 0.10 * n
    cluster_info = {"rule": "query id without its last underscore segment", "clusters": int(len(sizes)),
                    "largest": int(sizes.max()), "size_counts": {str(s): int((sizes == s).sum()) for s in np.unique(sizes)},
                    "applied": bool(cluster_ok)}
    replay = {}
    for agent in ts.AGENTS + ra.CONTROL:
        r = ts.rescore(runs[agent])
        replay[agent] = {"em_count": r["em_count"], "n": r["n"], "em_pct": r["em_pct"], "sm_pct": r["sm_pct"],
                         "em_record_mismatches": len(r["em_record_mismatches"]), "sm_record_mismatches": len(r["sm_record_mismatches"])}

    summary = {"run": run_name, "split": SPLIT, "n": n, "cohort_rule": "query ids present in all five runs",
               "resamples": ra.RESAMPLES, "seeds": list(ra.SEEDS), "permutations": ra.PERMUTATIONS,
               "parse_rates": {nm: {"parsed": int((codes[nm] >= 0).sum()), "n": n, "rate": float((codes[nm] >= 0).mean())}
                               for nm in names},
               "consistency": consistency, "clusters": cluster_info, "rescore": replay}
    ones = np.ones((1, n))
    for label, units in (("search_o1", [target]), ("pooled_targets", pooled)):
        covs = ra.coverage_points({"k": np.concatenate([u["k"] for u in units]), "c": np.concatenate([u["c"] for u in units])})
        with np.errstate(all="ignore"):
            point = {key: arr[0] for key, arr in ra.stats(ones, units, ncodes, covs).items()}
            per_seed = ra.run_bootstrap(units, ncodes, covs, lambda s: cn.query_weights(n, ra.RESAMPLES, s), ra.SEEDS)
        block = {"positives": int(sum(u["y"].sum() for u in units)), "units": int(n * len(units)),
                 "coverage_points": covs, "query_bootstrap": summarise_safe(point, per_seed)}
        integrity.append_progress(progress, {"event": f"{label}_query_bootstrap_done", "seconds": round(time.time() - started, 2)})
        if cluster_ok:
            with np.errstate(all="ignore"):
                per_seed_c = ra.run_bootstrap(units, ncodes, covs, lambda s: cn.cluster_weights(clusters, ra.RESAMPLES, s), ra.SEEDS)
            block["cluster_bootstrap"] = summarise_safe(point, per_seed_c)
            integrity.append_progress(progress, {"event": f"{label}_cluster_bootstrap_done", "seconds": round(time.time() - started, 2)})
        summary[label] = block

    masks = ra.masks_for(target)
    perm = {}
    for score, peer_codes in (("k", target["peers"]), ("c", target["ctrl"])):
        observed = target["k"] if score == "k" else target["c"]
        with np.errstate(all="ignore"):
            null = cn.shuffle_null(target["tcode"], target["bins"], peer_codes, target["y"], masks, ra.PERMUTATIONS, 1)
        perm[score] = {}
        for name, m in masks.items():
            obs = ts.auroc(observed[m], target["y"][m])
            arr = null[name]
            if not np.isfinite(obs) or not np.isfinite(arr).any():
                perm[score][name] = {"observed": None, "null_mean": None, "null_2_5_97_5": [None, None], "p_one_sided": None,
                                     "excess_over_null_mean": None}
                continue
            perm[score][name] = {"observed": obs, "null_mean": float(np.nanmean(arr)),
                                 "null_2_5_97_5": [float(np.nanpercentile(arr, 2.5)), float(np.nanpercentile(arr, 97.5))],
                                 "p_one_sided": float((1 + np.sum(arr >= obs - 1e-12)) / (1 + len(arr))),
                                 "excess_over_null_mean": obs - float(np.nanmean(arr))}
    summary["search_o1"]["permutation_null"] = perm
    integrity.append_progress(progress, {"event": "permutation_null_done", "seconds": round(time.time() - started, 2)})

    try:
        desc = ra.descriptives(target, qids)
    except ZeroDivisionError:
        desc = {"error": "no correct or no wrong Search-o1 answer; decomposition undefined"}
    by_value = desc.pop("by_value_code", {})
    summary["search_o1"]["descriptives"] = desc
    gold_vals = [ts.canonical(runs[ra.TARGET][q]["gt_answer"]) for q in qids]
    summary["search_o1"]["gold_small_integer_0_to_100"] = int(sum(1 for v in gold_vals if v is not None and float(v).is_integer() and 0 <= v <= 100))
    inverse = {}
    for nm in names:
        for v, cde in zip(vals[nm], codes[nm]):
            if cde >= 0:
                inverse[int(cde)] = v
    top = sorted(by_value.items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:12]
    summary["search_o1"]["most_common_target_answers"] = [{"value": inverse[cde], "correct": a, "wrong": b} for cde, (a, b) in top]

    with open(os.path.join(pkg, DECISIONS)) as f:
        rules = json.load(f)
    summary["decisions"] = [decide_safe(summary, r) for r in rules["decisions"]]
    summary["seconds"] = round(time.time() - started, 2)
    with integrity.open_new(os.path.join(out_dir, "summary.json")) as f:
        json.dump(summary, f, indent=1)
        f.write("\n")
    private_dir = os.path.join(pkg, "private", "runs", run_name)
    p_full = cn.null_probs(ones, target["tcode"], target["bins"], target["peers"], ncodes)[0]
    with integrity.open_new(os.path.join(private_dir, "per_query.jsonl")) as f:
        for i, q in enumerate(qids):
            f.write(json.dumps({"qid": q, "k": int(target["k"][i]), "c": int(target["c"][i]), "correct": bool(target["y"][i]),
                                "bin": cn.BIN_NAMES[target["bins"][i]], "null_p_k_ge_1": float(1 - p_full[i, 0]),
                                "popularity": float(target["pop"][i]), "cluster": clusters[i]}) + "\n")
    integrity.append_progress(progress, {"event": "done", "seconds": summary["seconds"]})
    print(json.dumps({"n": n, "positives_pooled": summary["pooled_targets"]["positives"],
                      "decisions": [(d["name"], d["outcome"]) for d in summary["decisions"]], "seconds": summary["seconds"]}))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    sys.exit(main(sys.argv[1]))
