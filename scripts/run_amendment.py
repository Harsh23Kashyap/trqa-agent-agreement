"""Amendment runs: chance-collision null, prediction strata, matched coverage, parse rates, cluster bootstrap.

Usage: python scripts/run_amendment.py <split> <run-name>
<split> is wiki2_test (AMENDMENT-1, exploratory) or ecommerce_test (AMENDMENT-2, confirmatory).
Refuses to start if a required seal is broken or an input hash differs, and never writes over an earlier run.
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

import chance_null as cn  # noqa: E402
import trqa_score as ts  # noqa: E402
from prt import integrity  # noqa: E402

TARGET = "deep_research_search_o1"
CONTROL = ts.NON_AGENTIC
SEEDS = (1, 2, 3, 4, 5)
RESAMPLES = 10000
CHUNK = 1000
PERMUTATIONS = 10000
FIXED_COVERAGES = (0.05, 0.10, 0.25)
SPLITS = {
    "wiki2_test": {"seals": ["results/freeze.json", "results/freeze-amendment-1.json"],
                   "inputs": "environment/inputs.sha256", "decisions": None},
    "ecommerce_test": {"seals": ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json"],
                       "inputs": "environment/inputs-ecommerce.sha256", "decisions": "environment/amendment-2-decisions.json"},
}
MAIN_SUMMARY = "results/extension/main/summary.json"


def cluster_of(qid):
    parts = qid.split("_")
    return "_".join(parts[:-1]) if len(parts) > 1 else qid


def half_of(qid):
    return int(hashlib.sha256(qid.encode()).hexdigest(), 16) % 2


def units_for(target, codes, vals, correct, n):
    peers = [a for a in ts.AGENTS if a != target]
    t = codes[target]
    peer_codes = [codes[p] for p in peers]
    ctrl_codes = [codes[c] for c in CONTROL]
    k = sum(((p == t) & (t >= 0)).astype(int) for p in peer_codes)
    c = sum(((p == t) & (t >= 0)).astype(int) for p in ctrl_codes)
    bins = np.array([cn.magnitude_bin(v) for v in vals[target]], dtype=np.int64)
    return {"target": target, "tcode": t, "bins": bins, "peers": peer_codes, "ctrl": ctrl_codes, "k": k, "c": c,
            "y": correct[target], "pop": cn.popularity(t, peer_codes), "pop_c": cn.popularity(t, ctrl_codes),
            "q": np.arange(n)}


def masks_for(u):
    b = u["bins"]
    return {"all": np.ones(len(b), dtype=bool), "target_parsed": u["tcode"] >= 0,
            "small_integer_0_to_100": np.isin(b, cn.STRATA["small_integer_0_to_100"]),
            "other_parsed": np.isin(b, cn.STRATA["other_parsed"])}


def coverage_points(u):
    n = len(u["k"])
    pts = {"k_ge_1": float((u["k"] >= 1).sum() / n), "k_eq_2": float((u["k"] == 2).sum() / n),
           "c_ge_1": float((u["c"] >= 1).sum() / n), "c_eq_2": float((u["c"] == 2).sum() / n)}
    pts.update({f"fixed_{int(round(100 * f))}pct": f for f in FIXED_COVERAGES})
    return pts


def stats(w, units, ncodes, covs):
    """All bootstrap statistics for one weight chunk; units is a list of per-target dicts (pooled when longer)."""
    cols = np.concatenate([u["q"] for u in units])
    wu = w[:, cols]
    cat = {key: np.concatenate([u[key] for u in units]) for key in ("k", "c", "y", "tcode", "pop", "pop_c")}
    pk = np.concatenate([cn.null_probs(w, u["tcode"], u["bins"], u["peers"], ncodes) for u in units], axis=1)
    pc = np.concatenate([cn.null_probs(w, u["tcode"], u["bins"], u["ctrl"], ncodes) for u in units], axis=1)
    y = cat["y"]
    out = {}
    masks = {}
    for u in units:
        for name, m in masks_for(u).items():
            masks.setdefault(name, []).append(m)
    masks = {name: np.concatenate(ms) for name, ms in masks.items()}
    lev_pop, npop = cn.to_levels(cat["pop"])
    lev_popc, npopc = cn.to_levels(cat["pop_c"])
    for name, m in masks.items():
        kp, kn = cn.level_counts(wu, cat["k"], y, m, 3)
        cp, cneg = cn.level_counts(wu, cat["c"], y, m, 3)
        ak, ac = cn.auroc_from_counts(kp, kn), cn.auroc_from_counts(cp, cneg)
        nk, nc = cn.expected_null_auroc(wu, pk, y, m), cn.expected_null_auroc(wu, pc, y, m)
        wv, _ = cn.within_value(wu, cat["k"], y, cat["tcode"], m, 3, ncodes)
        wvc, _ = cn.within_value(wu, cat["c"], y, cat["tcode"], m, 3, ncodes)
        pp, pn = cn.level_counts(wu, lev_pop, y, m, npop)
        qp, qn = cn.level_counts(wu, lev_popc, y, m, npopc)
        apop, apopc = cn.auroc_from_counts(pp, pn), cn.auroc_from_counts(qp, qn)
        out.update({f"{name}/auroc_k": ak, f"{name}/auroc_c": ac, f"{name}/diff_k_minus_c": ak - ac,
                    f"{name}/null_auroc_k": nk, f"{name}/null_auroc_c": nc,
                    f"{name}/excess_k": ak - nk, f"{name}/excess_c": ac - nc,
                    f"{name}/excess_k_minus_excess_c": (ak - nk) - (ac - nc),
                    f"{name}/within_value_k": wv, f"{name}/within_value_c": wvc,
                    f"{name}/within_value_k_minus_c": wv - wvc,
                    f"{name}/auroc_popularity_peers": apop, f"{name}/auroc_popularity_control": apopc,
                    f"{name}/diff_k_minus_popularity_peers": ak - apop})
        if name == "all":
            for cname, frac in covs.items():
                acc_k, acc_c = cn.topm_accuracy(kp, kn, frac), cn.topm_accuracy(cp, cneg, frac)
                out.update({f"coverage/{cname}/accuracy_k": acc_k, f"coverage/{cname}/accuracy_c": acc_c,
                            f"coverage/{cname}/k_minus_c": acc_k - acc_c})
            for sname, (sp, sn) in (("k", (kp, kn)), ("c", (cp, cneg))):
                with np.errstate(invalid="ignore", divide="ignore"):
                    ans = sp[:, 1:].sum(1) / (sp[:, 1:].sum(1) + sn[:, 1:].sum(1))
                    abst = sp[:, 0] / (sp[:, 0] + sn[:, 0])
                out[f"rule_{sname}_ge_1/accuracy_answered_minus_abstained"] = ans - abst
    return out


def run_bootstrap(units, ncodes, covs, weight_fn, seeds):
    per_seed = {}
    for seed in seeds:
        acc = {}
        w_all = weight_fn(seed)
        for start in range(0, RESAMPLES, CHUNK):
            for key, arr in stats(w_all[start:start + CHUNK], units, ncodes, covs).items():
                acc.setdefault(key, []).append(arr)
        per_seed[seed] = {key: np.concatenate(v) for key, v in acc.items()}
    return per_seed


def summarise(point, per_seed):
    out = {}
    for key, value in point.items():
        cis = {str(s): list(ts.percentile_ci(per_seed[s][key])) for s in per_seed}
        first = cis[str(min(per_seed))]
        node = {"point": float(value), "ci95": first, "ci95_by_seed": cis,
                "lower_min_over_seeds": min(c[0] for c in cis.values()),
                "upper_max_over_seeds": max(c[1] for c in cis.values()),
                "resamples_with_nan": int(np.isnan(per_seed[min(per_seed)][key]).sum())}
        cursor = out
        parts = key.split("/")
        for p in parts[:-1]:
            cursor = cursor.setdefault(p, {})
        cursor[parts[-1]] = node
    return out


def descriptives(u, qids):
    y, k, c, t = u["y"], u["k"], u["c"], u["tcode"]
    masks = masks_for(u)
    blocks = {}
    names = ("small_integer_0_to_100", "other_parsed", "unparsed")
    strat = np.select([masks["small_integer_0_to_100"], masks["other_parsed"]], [0, 1], 2)
    total_pairs = int(y.sum()) * int((~y).sum())
    total_num = 0.0
    for a in range(3):
        for b in range(3):
            pos, neg = k[y & (strat == a)], k[~y & (strat == b)]
            if len(pos) == 0 or len(neg) == 0:
                continue
            num = sum(float(((p > neg).sum()) + 0.5 * (p == neg).sum()) for p in pos)
            total_num += num
            blocks[f"correct_{names[a]}__wrong_{names[b]}"] = {
                "pairs": len(pos) * len(neg), "share_of_pairs": len(pos) * len(neg) / total_pairs,
                "concordance": num / (len(pos) * len(neg))}
    halves = np.array([half_of(q) for q in qids])
    split = {}
    for h in (0, 1):
        for thr in (1, 2):
            sel = halves == h
            split[f"half_{h}_threshold_{thr}"] = {"n": int(sel.sum()), "answered": int((k[sel] >= thr).sum()),
                                                 "coverage": float((k[sel] >= thr).mean()),
                                                 "eligible_coverage_10pct": bool((k[sel] >= thr).mean() >= 0.10)}
    reasons = {}
    for name, cond in (("k", k), ("c", c)):
        sel = (t >= 0) & (cond == 0)
        reasons[f"{name}_eq_0_with_target_parsed"] = int(sel.sum())
    by_value = {}
    for v in np.unique(t[t >= 0]):
        m = t == v
        by_value[int(v)] = (int((m & y).sum()), int((m & ~y).sum()))
    return {"pooled_auroc_k_decomposition": {"total_pairs": total_pairs, "recomposed_auroc": total_num / total_pairs,
                                             "blocks": blocks},
            "split_half_coverage": split, "zero_agreement_with_target_parsed": reasons,
            "strata_sizes": {name: {"n": int(m.sum()), "correct": int((m & y).sum())} for name, m in masks.items()},
            "by_value_code": by_value}


def check_inputs(pkg, listing, results_dir, split):
    bad = []
    with open(os.path.join(pkg, listing)) as f:
        for line in f:
            digest, rel = line.split()
            if rel.startswith(split + "/"):
                path = os.path.join(results_dir, rel)
                if not os.path.exists(path) or integrity.sha256_file(path) != digest:
                    bad.append(rel)
    return bad


def main(split, run_name, pkg=PKG, results_dir=None):
    if split not in SPLITS:
        print(__doc__, file=sys.stderr)
        return 1
    spec = SPLITS[split]
    for seal in spec["seals"]:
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
    bad = check_inputs(pkg, spec["inputs"], results_dir, split)
    if bad:
        print("input hash check failed: " + "; ".join(bad), file=sys.stderr)
        return 4
    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")
    started = time.time()
    integrity.append_progress(progress, {"event": "start", "run": run_name, "split": split, "t": time.strftime("%Y-%m-%dT%H:%M:%S")})

    names = list(ts.AGENTS) + list(CONTROL)
    runs = {nm: ts.load_run(results_dir, split, nm) for nm in names}
    qids = sorted(set.intersection(*[set(r) for r in runs.values()]))
    n = len(qids)
    vals = {nm: [ts.canonical(runs[nm][q]["prediction"]) for q in qids] for nm in names}
    code_list, ncodes = cn.encode([vals[nm] for nm in names])
    codes = dict(zip(names, code_list))
    correct = {a: ts.correctness(runs[a], qids) for a in ts.AGENTS}
    integrity.append_progress(progress, {"event": "loaded", "n_common": n, "per_run_ids": {nm: len(r) for nm, r in runs.items()}})

    target = units_for(TARGET, codes, vals, correct, n)
    pooled = [units_for(a, codes, vals, correct, n) for a in ts.AGENTS]
    check_k = ts.agreement_scores(runs[TARGET], [runs[p] for p in ts.AGENTS if p != TARGET], qids)
    check_c = ts.agreement_scores(runs[TARGET], [runs[c] for c in CONTROL], qids)
    consistency = {"k_equals_sealed_scorer": bool(np.array_equal(check_k, target["k"])),
                   "c_equals_sealed_scorer": bool(np.array_equal(check_c, target["c"]))}
    clusters = [cluster_of(q) for q in qids]
    sizes = np.unique(clusters, return_counts=True)[1]
    cluster_info = {"rule": "query id without its last underscore segment", "clusters": int(len(sizes)),
                    "largest": int(sizes.max()), "size_counts": {str(s): int((sizes == s).sum()) for s in np.unique(sizes)}}
    cluster_ok = len(sizes) >= 100 and sizes.max() <= 0.10 * n
    cluster_info["applied"] = bool(cluster_ok)

    summary = {"run": run_name, "split": split, "n": n, "cohort_rule": "query ids present in all five runs",
               "resamples": RESAMPLES, "seeds": list(SEEDS), "permutations": PERMUTATIONS,
               "parse_rates": {nm: {"parsed": int((codes[nm] >= 0).sum()), "n": n, "rate": float((codes[nm] >= 0).mean())}
                               for nm in names},
               "consistency": consistency, "clusters": cluster_info}
    ones = np.ones((1, n))

    for label, units in (("search_o1", [target]), ("pooled_targets", pooled)):
        covs = coverage_points(target) if label == "search_o1" else coverage_points({"k": np.concatenate([u["k"] for u in units]),
                                                                                       "c": np.concatenate([u["c"] for u in units])})
        point = {key: arr[0] for key, arr in stats(ones, units, ncodes, covs).items()}
        per_seed = run_bootstrap(units, ncodes, covs, lambda s: cn.query_weights(n, RESAMPLES, s), SEEDS)
        block = {"positives": int(sum(u["y"].sum() for u in units)), "units": int(n * len(units)),
                 "coverage_points": covs, "query_bootstrap": summarise(point, per_seed)}
        integrity.append_progress(progress, {"event": f"{label}_query_bootstrap_done", "seconds": round(time.time() - started, 2)})
        if cluster_ok:
            per_seed_c = run_bootstrap(units, ncodes, covs, lambda s: cn.cluster_weights(clusters, RESAMPLES, s), SEEDS)
            block["cluster_bootstrap"] = summarise(point, per_seed_c)
            integrity.append_progress(progress, {"event": f"{label}_cluster_bootstrap_done", "seconds": round(time.time() - started, 2)})
        summary[label] = block

    masks = masks_for(target)
    perm = {}
    for score, peer_codes in (("k", target["peers"]), ("c", target["ctrl"])):
        observed_k = target["k"] if score == "k" else target["c"]
        null = cn.shuffle_null(target["tcode"], target["bins"], peer_codes, target["y"], masks, PERMUTATIONS, 1)
        perm[score] = {}
        for name, m in masks.items():
            obs = ts.auroc(observed_k[m], target["y"][m])
            arr = null[name]
            perm[score][name] = {"observed": obs, "null_mean": float(np.nanmean(arr)),
                                 "null_2_5_97_5": [float(np.nanpercentile(arr, 2.5)), float(np.nanpercentile(arr, 97.5))],
                                 "p_one_sided": float((1 + np.sum(arr >= obs - 1e-12)) / (1 + len(arr))),
                                 "excess_over_null_mean": obs - float(np.nanmean(arr))}
    summary["search_o1"]["permutation_null"] = perm
    integrity.append_progress(progress, {"event": "permutation_null_done", "seconds": round(time.time() - started, 2)})

    summary["search_o1"]["descriptives"] = descriptives(target, qids)
    gold_vals = [ts.canonical(runs[TARGET][q]["gt_answer"]) for q in qids]
    summary["search_o1"]["gold_small_integer_0_to_100"] = int(sum(1 for v in gold_vals if v is not None and float(v).is_integer() and 0 <= v <= 100))
    inverse = {}
    for nm in names:
        for v, cde in zip(vals[nm], codes[nm]):
            if cde >= 0:
                inverse[int(cde)] = v
    top = sorted(summary["search_o1"]["descriptives"].pop("by_value_code").items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:12]
    summary["search_o1"]["most_common_target_answers"] = [{"value": inverse[cde], "correct": a, "wrong": b} for cde, (a, b) in top]

    if os.path.exists(os.path.join(pkg, MAIN_SUMMARY)) and split == "wiki2_test":
        with open(os.path.join(pkg, MAIN_SUMMARY)) as f:
            main_summary = json.load(f)
        ours = summary["search_o1"]["query_bootstrap"]["all"]
        summary["consistency"]["sealed_main_interval_reproduced"] = {
            "auroc_k_ci95_gap": max(abs(a - b) for a, b in zip(ours["auroc_k"]["ci95"], main_summary["auroc_agreement_ci95"])),
            "diff_ci95_gap": max(abs(a - b) for a, b in zip(ours["diff_k_minus_c"]["ci95"], main_summary["auroc_diff_ci95"])),
            "auroc_k_point_gap": abs(ours["auroc_k"]["point"] - main_summary["auroc_agreement"])}

    if spec["decisions"]:
        with open(os.path.join(pkg, spec["decisions"])) as f:
            rules = json.load(f)
        summary["decisions"] = [cn.decide(summary, r) for r in rules["decisions"]]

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
    qb = summary["search_o1"]["query_bootstrap"]
    print(json.dumps({"n": n, "auroc_k": qb["all"]["auroc_k"]["point"], "excess_k": qb["all"]["excess_k"]["point"],
                      "excess_k_ci95": qb["all"]["excess_k"]["ci95"], "seconds": summary["seconds"]}))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    sys.exit(main(sys.argv[1], sys.argv[2]))
