"""AMENDMENT-3: parse-conditioned re-read of TRQA Table 5, target-parseability baseline, agent-stratified AUROC,
distinct-question counts and a question-level within-bin permutation p, on the released predictions.

Usage: python scripts/run_amendment3.py <run-name>
Reuses the sealed scorer, the sealed agreement rule, the AMENDMENT-1 units and null, and the AMENDMENT-2 safe
summary and decision helpers (imported, not copied). Refuses to start if any of the four seals is broken or an
input hash differs, and never writes over an earlier run.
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
import run_amendment2 as r2  # noqa: E402
from run_amendment import cn, integrity, ts  # noqa: E402

SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json"]
SPLITS = {"wiki1_test": "environment/inputs.sha256", "wiki2_test": "environment/inputs.sha256",
          "ecommerce_test": "environment/inputs-ecommerce.sha256"}
DECISIONS = "environment/amendment-3-decisions.json"
PRINTED = "environment/table5-printed.json"
A2_SUMMARY = "results/amendment/a2-ecommerce/summary.json"
RUNS = tuple(ts.AGENTS) + tuple(ra.CONTROL)
SHORT = {"deep_research_react": "react", "deep_research_search_o1": "search_o1", "deep_research_search_r1": "search_r1"}
PAIRS = (("deep_research_react", "deep_research_search_o1"), ("deep_research_search_r1", "deep_research_search_o1"),
         ("deep_research_react", "deep_research_search_r1"))
PERMUTATIONS = 10000


def truncate2(x):
    return math.floor(x * 100 + 1e-9) / 100


def table5_cells(rescored, printed):
    """Per printed cell: the exact percentage from the re-scored count, its 2-decimal rounding and truncation."""
    rows = []
    for run, cells in printed.items():
        r = rescored[run]
        for cell, shown in cells.items():
            count = r["em_count"] if cell == "em" else r["sm_counts"][cell]
            exact = 100.0 * count / r["n"]
            rnd, trn = round(exact + 1e-12, 2), truncate2(exact)
            rows.append({"run": run, "cell": cell, "count": count, "n": r["n"], "exact_pct": exact, "printed": shown,
                         "rounded_2dp": rnd, "truncated_2dp": trn, "rounding_matches": abs(rnd - shown) < 1e-9,
                         "truncation_matches": abs(trn - shown) < 1e-9})
    return rows


def weighted_auc(w, level, y, mask, levels):
    pos, neg = cn.level_counts(w, level, y, mask, levels)
    return cn.auroc_from_counts(pos, neg), pos.sum(1) * neg.sum(1)


def unit_stats(w, u, ncodes):
    """Statistics for one target agent's units; also returns the pair counts needed for stratification."""
    y, k, t = u["y"], u["k"], u["tcode"]
    b = (t >= 0).astype(np.int64)
    s = 3 * b + k
    every = np.ones(len(y), dtype=bool)
    ak, pairs = weighted_auc(w, k, y, every, 3)
    ab, _ = weighted_auc(w, b, y, every, 2)
    asc, _ = weighted_auc(w, s, y, every, 6)
    akp, pairs_p = weighted_auc(w, k, y, b == 1, 3)
    p = cn.null_probs(w, t, u["bins"], u["peers"], ncodes)
    nk = cn.expected_null_auroc(w, p, y, every)
    return {"auroc_k": ak, "auroc_b": ab, "auroc_s": asc, "auroc_k_parsed_only": akp, "null_auroc_k": nk}, pairs, pairs_p, p


def stats(w, units, ncodes, runs_y, runs_parsed):
    out = {}
    per, pair_w, pair_wp, probs = {}, {}, {}, []
    for u in units:
        st, pairs, pairs_p, p = unit_stats(w, u, ncodes)
        per[u["target"]], pair_w[u["target"]], pair_wp[u["target"]] = st, pairs, pairs_p
        probs.append(p)
        name = SHORT[u["target"]]
        for key, val in st.items():
            out[f"{name}/{key}"] = val
        out[f"{name}/diff_k_minus_b"] = st["auroc_k"] - st["auroc_b"]
        out[f"{name}/diff_s_minus_b"] = st["auroc_s"] - st["auroc_b"]
        out[f"{name}/excess_k"] = st["auroc_k"] - st["null_auroc_k"]

    cols = np.concatenate([u["q"] for u in units])
    wu = w[:, cols]
    cat = {key: np.concatenate([u[key] for u in units]) for key in ("k", "y", "tcode")}
    y, k = cat["y"], cat["k"]
    b = (cat["tcode"] >= 0).astype(np.int64)
    every = np.ones(len(y), dtype=bool)
    ak, _ = weighted_auc(wu, k, y, every, 3)
    ab, _ = weighted_auc(wu, b, y, every, 2)
    asc, _ = weighted_auc(wu, 3 * b + k, y, every, 6)
    akp, _ = weighted_auc(wu, k, y, b == 1, 3)
    nk = cn.expected_null_auroc(wu, np.concatenate(probs, axis=1), y, every)
    wv, _ = cn.within_value(wu, k, y, cat["tcode"], every, 3, ncodes)
    out.update({"pooled/auroc_k": ak, "pooled/auroc_b": ab, "pooled/auroc_s": asc, "pooled/auroc_k_parsed_only": akp,
                "pooled/null_auroc_k": nk, "pooled/excess_k": ak - nk, "pooled/diff_k_minus_b": ak - ab,
                "pooled/diff_s_minus_b": asc - ab, "pooled/within_value_k": wv})

    for key in ("auroc_k", "auroc_b", "auroc_s", "null_auroc_k", "auroc_k_parsed_only"):
        weights = pair_wp if key == "auroc_k_parsed_only" else pair_w
        num = sum(np.nan_to_num(per[a][key]) * weights[a] for a in per)
        den = sum(weights[a] for a in per)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[f"stratified/{key}"] = np.where(den > 0, num / den, np.nan)
    out["stratified/excess_k"] = out["stratified/auroc_k"] - out["stratified/null_auroc_k"]
    out["stratified/diff_k_minus_b"] = out["stratified/auroc_k"] - out["stratified/auroc_b"]
    out["stratified/diff_s_minus_b"] = out["stratified/auroc_s"] - out["stratified/auroc_b"]

    n = w.shape[1]
    em = {}
    common = np.logical_and.reduce([runs_parsed[a] for a in ts.AGENTS])
    for run in RUNS:
        yy, pp = runs_y[run].astype(float), runs_parsed[run].astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            em[run] = {"overall": (w @ yy) / n, "parsed": (w @ yy) / (w @ pp),
                       "common_parsed": (w @ (yy * common)) / (w @ common.astype(float))}
        for key, val in em[run].items():
            out[f"em/{run}/{key}"] = val
    for a, c in PAIRS:
        for key in ("overall", "parsed", "common_parsed"):
            out[f"em_diff/{SHORT[a]}_minus_{SHORT[c]}/{key}"] = em[a][key] - em[c][key]
    return out


def run_bootstrap(n, units, ncodes, runs_y, runs_parsed):
    per_seed = {}
    for seed in ra.SEEDS:
        w_all = cn.query_weights(n, ra.RESAMPLES, seed)
        acc = {}
        for start in range(0, ra.RESAMPLES, ra.CHUNK):
            with np.errstate(all="ignore"):
                part = stats(w_all[start:start + ra.CHUNK], units, ncodes, runs_y, runs_parsed)
            for key, arr in part.items():
                acc.setdefault(key, []).append(arr)
        per_seed[seed] = {key: np.concatenate(v) for key, v in acc.items()}
    return per_seed


def donors(bins, rng):
    """A random cycle inside each magnitude bin, so no question keeps its own peers; a question alone in its bin
    keeps index -1 and gets k = 0, as in the AMENDMENT-1 null."""
    donor = np.full(len(bins), -1)
    for b in np.unique(bins):
        idx = np.nonzero(bins == b)[0]
        if len(idx) > 1:
            order = rng.permutation(idx)
            donor[order] = np.roll(order, -1)
    return donor


def null_k(u, donor):
    t = u["tcode"]
    ok = (t >= 0) & (donor >= 0)
    safe = np.where(donor >= 0, donor, 0)
    return sum(((o[safe] == t) & ok).astype(int) for o in u["peers"])


def counts_auc(k, y, levels=3):
    pos = np.bincount(k[y], minlength=levels)[None, :].astype(float)
    neg = np.bincount(k[~y], minlength=levels)[None, :].astype(float)
    return cn.auroc_from_counts(pos, neg)[0], pos.sum() * neg.sum()


def permutation_null(units, permutations, seed):
    """Question-level within-bin permutation: every target agent's peer answers come from another question whose
    target answer is in the same magnitude bin. Returns null AUROCs pooled, agent-stratified and per agent."""
    rng = np.random.default_rng(seed)
    y = np.concatenate([u["y"] for u in units])
    pooled, strat = np.empty(permutations), np.empty(permutations)
    per = {SHORT[u["target"]]: np.empty(permutations) for u in units}
    for t in range(permutations):
        ks, num, den = [], 0.0, 0.0
        for u in units:
            kn = null_k(u, donors(u["bins"], rng))
            ks.append(kn)
            auc, pairs = counts_auc(kn, u["y"])
            per[SHORT[u["target"]]][t] = auc
            if pairs > 0:
                num += auc * pairs
                den += pairs
        pooled[t] = counts_auc(np.concatenate(ks), y)[0]
        strat[t] = num / den if den > 0 else np.nan
    return {"pooled": pooled, "stratified": strat, **per}


def perm_summary(observed, arr):
    if observed is None or not np.isfinite(observed) or not np.isfinite(arr).any():
        return {"observed": None, "null_mean": None, "null_2_5_97_5": [None, None], "p_one_sided": None}
    arr = arr[np.isfinite(arr)]
    return {"observed": float(observed), "null_mean": float(arr.mean()),
            "null_2_5_97_5": [float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))],
            "p_one_sided": float((1 + np.sum(arr >= observed - 1e-12)) / (1 + len(arr))), "permutations": int(len(arr))}


def cp_node(k, n):
    lo, hi = ts.clopper_pearson(k, n)
    return {"count": int(k), "n": int(n), "rate": (k / n) if n else None, "cp95": [lo, hi] if n else [None, None]}


def split_block(pkg, results_dir, split, printed, progress, started):
    runs = {nm: ts.load_run(results_dir, split, nm) for nm in RUNS}
    qids = sorted(set.intersection(*[set(r) for r in runs.values()]))
    n = len(qids)
    vals = {nm: [ts.canonical(runs[nm][q]["prediction"]) for q in qids] for nm in RUNS}
    code_list, ncodes = cn.encode([vals[nm] for nm in RUNS])
    codes = dict(zip(RUNS, code_list))
    runs_y = {nm: ts.correctness(runs[nm], qids) for nm in RUNS}
    runs_parsed = {nm: codes[nm] >= 0 for nm in RUNS}
    units = [ra.units_for(a, codes, vals, runs_y, n) for a in ts.AGENTS]

    rescored = {nm: ts.rescore(runs[nm]) for nm in RUNS}
    cells = table5_cells(rescored, printed[split])
    common = np.logical_and.reduce([runs_parsed[a] for a in ts.AGENTS])
    parse_em = {}
    for nm in RUNS:
        y, p = runs_y[nm], runs_parsed[nm]
        parse_em[nm] = {"overall": cp_node(y.sum(), n), "among_parsed": cp_node((y & p).sum(), p.sum()),
                        "among_all_three_agents_parsed": cp_node((y & common).sum(), common.sum()),
                        "correct_but_unparsed": int((y & ~p).sum())}
    agent_rank = {key: sorted(ts.AGENTS, key=lambda a: -parse_em[a][key]["rate"])
                  for key in ("overall", "among_parsed", "among_all_three_agents_parsed")}

    correct_agents = sum(runs_y[a].astype(int) for a in ts.AGENTS)
    distinct = {"positive_units": int(correct_agents.sum()), "questions_with_a_correct_agent": int((correct_agents >= 1).sum()),
                "questions_by_number_of_correct_agents": {str(j): int((correct_agents == j).sum()) for j in range(4)},
                "positives_per_agent": {SHORT[a]: int(runs_y[a].sum()) for a in ts.AGENTS}}

    ones = np.ones((1, n))
    with np.errstate(all="ignore"):
        point = {key: arr[0] for key, arr in stats(ones, units, ncodes, runs_y, runs_parsed).items()}
    per_seed = run_bootstrap(n, units, ncodes, runs_y, runs_parsed)
    integrity.append_progress(progress, {"event": f"{split}_bootstrap_done", "seconds": round(time.time() - started, 2)})

    null = permutation_null(units, PERMUTATIONS, 1)
    perm = {"pooled": perm_summary(point["pooled/auroc_k"], null["pooled"]),
            "stratified": perm_summary(point["stratified/auroc_k"], null["stratified"])}
    for u in units:
        nm = SHORT[u["target"]]
        perm[nm] = perm_summary(point[f"{nm}/auroc_k"], null[nm])
    integrity.append_progress(progress, {"event": f"{split}_permutation_done", "seconds": round(time.time() - started, 2)})

    return {"n": n, "cohort_rule": "query ids present in all five runs", "positives": distinct,
            "parse_conditioned_em": parse_em, "agent_ranking_by_em": {k: [SHORT[a] for a in v] for k, v in agent_rank.items()},
            "table5_cells": cells,
            "table5_cell_counts": {"cells": len(cells), "rounding_matches": sum(c["rounding_matches"] for c in cells),
                                   "truncation_matches": sum(c["truncation_matches"] for c in cells),
                                   "both_match": sum(c["rounding_matches"] and c["truncation_matches"] for c in cells),
                                   "neither_matches": sum(not c["rounding_matches"] and not c["truncation_matches"] for c in cells)},
            "query_bootstrap": r2.summarise_safe(point, per_seed), "permutation_null": perm,
            "record_mismatches": {nm: len(rescored[nm]["em_record_mismatches"]) + len(rescored[nm]["sm_record_mismatches"]) for nm in RUNS}}


def decide_all(summary, rules):
    out = []
    for rule in rules:
        if rule.get("kind") == "p_value":
            p = cn.resolve(summary, rule["p"])
            outcome = "inconclusive (undefined)" if p is None else ("supported" if p < rule["alpha"] else "not supported")
            out.append({"name": rule["name"], "p": p, "alpha": rule["alpha"], "outcome": outcome})
            continue
        d = r2.decide_safe(summary, rule)
        by_seed = []
        for s in ra.SEEDS:
            alt = dict(rule, interval=rule["interval"].replace("/ci95", f"/ci95_by_seed/{s}"), floors=[])
            by_seed.append(r2.decide_safe(summary, alt)["outcome"])
        d["outcomes_seeds_1_to_5_ignoring_floors"] = by_seed
        out.append(d)
    return out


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
    for split, listing in SPLITS.items():
        bad = ra.check_inputs(pkg, listing, results_dir, split)
        if bad:
            print("input hash check failed: " + "; ".join(bad), file=sys.stderr)
            return 4
    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")
    started = time.time()
    integrity.append_progress(progress, {"event": "start", "run": run_name, "t": time.strftime("%Y-%m-%dT%H:%M:%S")})
    with open(os.path.join(pkg, PRINTED)) as f:
        printed = json.load(f)["cells"]
    summary = {"run": run_name, "amendment": "AMENDMENT-3.md", "resamples": ra.RESAMPLES, "seeds": list(ra.SEEDS),
               "permutations": PERMUTATIONS, "splits": {}}
    for split in SPLITS:
        summary["splits"][split] = split_block(pkg, results_dir, split, printed, progress, started)
    all_cells = [c for s in summary["splits"].values() for c in s["table5_cells"]]
    summary["table5_all_splits"] = {"cells": len(all_cells), "rounding_matches": sum(c["rounding_matches"] for c in all_cells),
                                    "truncation_matches": sum(c["truncation_matches"] for c in all_cells),
                                    "neither_matches": sum(not c["rounding_matches"] and not c["truncation_matches"] for c in all_cells)}

    with open(os.path.join(pkg, A2_SUMMARY)) as f:
        a2 = json.load(f)
    ours = summary["splits"]["ecommerce_test"]["query_bootstrap"]["pooled"]
    theirs = a2["pooled_targets"]["query_bootstrap"]["all"]
    summary["tie_to_a2"] = {key: {"a3_point": ours[key]["point"], "a2_point": theirs[key]["point"],
                                  "point_gap": abs(ours[key]["point"] - theirs[key]["point"]),
                                  "ci95_gap": max(abs(a - b) for a, b in zip(ours[key]["ci95"], theirs[key]["ci95"]))}
                            for key in ("auroc_k", "excess_k", "null_auroc_k", "within_value_k")}

    with open(os.path.join(pkg, DECISIONS)) as f:
        rules = json.load(f)["decisions"]
    summary["decisions"] = decide_all(summary, rules)
    summary["seconds"] = round(time.time() - started, 2)
    with integrity.open_new(os.path.join(out_dir, "summary.json")) as f:
        json.dump(summary, f, indent=1)
        f.write("\n")
    integrity.append_progress(progress, {"event": "done", "seconds": summary["seconds"]})
    print(json.dumps({"decisions": [(d["name"], d["outcome"]) for d in summary["decisions"]], "seconds": summary["seconds"]}))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    sys.exit(main(sys.argv[1]))
