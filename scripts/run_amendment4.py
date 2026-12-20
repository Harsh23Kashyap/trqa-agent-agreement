"""AMENDMENT-4: category-aware Ecommerce sensitivity check (category-cluster bootstrap, leave-one-category-out,
category-preserving and coupled permutations, k-by-correctness counts) and an answer-extractor audit of TRQA
Table 5 (unparsed-output classes, three alternative extractors, completion rates, agent rankings).

Usage: python scripts/run_amendment4.py <run-name>
Reuses the sealed scorer, units, null and the AMENDMENT-3 helpers (imported, not copied). Refuses to start if any
of the five seals is broken or an input hash differs, and never writes over an earlier run.
"""
import json
import math
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import run_amendment as ra  # noqa: E402
import run_amendment2 as r2  # noqa: E402
import run_amendment3 as r3  # noqa: E402
from run_amendment import cn, integrity, ts  # noqa: E402

SEALS = r3.SEALS + ["results/freeze-amendment-4.json"]
DECISIONS = "environment/amendment-4-decisions.json"
A3_SUMMARY = "results/amendment/a3-parse/summary.json"
ECOM = "ecommerce_test"
PERMUTATIONS = 10000
EXTRACTORS = ("sealed_first_number", "last_number", "scale_aware_first", "scale_aware_with_words")

SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12}
SCALE_AFTER = re.compile(r"\s*(?:\\text\{\s*|\\,|\\ )?\s*(thousand|million|billion|trillion)\b", re.I)
SCI_AFTER = re.compile(r"\s*(?:[eE]([-+]?\d+)|(?:\\times|×|x|\*)\s*10\s*\^\s*\{?\s*([-+]?\d+)\s*\}?)")
UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                    "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
REFUSAL = re.compile(r"(?i)(insufficient|unknown|not\s+(?:enough|available|determinable|determined|provided|possible|"
                     r"found|specified|applicable|clear|known)|cannot|can't|can not|unable|no\s+(?:data|information|"
                     r"answer|result|records?)|^\s*n/?a\s*$|^\s*null\s*$|undetermin|indetermin|i don't know|"
                     r"does not exist|doesn't exist|no such)")
PLACEHOLDER = re.compile(r"(?i)(your_answer|<answer>|\[answer\]|^\s*answer\s*$)")
CLASSES = ("empty", "refusal", "number_in_words", "placeholder", "non_numeric_answer")


def finite_or_none(x):
    return None if x is None or math.isnan(x) or math.isinf(x) else round(x, 3)


def to_float(token):
    try:
        return float(token.replace(",", ""))
    except ValueError:
        return None


def words_number(text):
    """First run of spelled-out number words (one to nineteen, tens, hundred, thousand, million, billion)."""
    toks = re.findall(r"[a-z]+", str(text).lower().replace("-", " "))
    total, cur, seen, started = 0, 0, False, False
    for tok in toks:
        if tok in UNITS:
            cur += UNITS[tok]; seen = started = True
        elif tok in TENS:
            cur += TENS[tok]; seen = started = True
        elif tok == "hundred" and started:
            cur = max(cur, 1) * 100; seen = True
        elif tok in SCALE and started:
            total += max(cur, 1) * SCALE[tok]; cur = 0; seen = True
        elif tok == "and" and started:
            continue
        elif started:
            break
    return float(total + cur) if seen else None


def extract(value, how):
    """Canonical value of a prediction under one extractor; the sealed one is ts.canonical."""
    if how == "sealed_first_number":
        return ts.canonical(value)
    if value is None or not str(value).strip():
        return None
    text = str(value)
    if how == "last_number":
        found = ts.NUMBER.findall(text)
        return finite_or_none(to_float(found[-1])) if found else ts.canonical(value)
    m = ts.NUMBER.search(text)
    if m is None:
        if how == "scale_aware_with_words":
            x = words_number(text)
            return finite_or_none(x) if x is not None else None
        return ts.canonical(value)
    x = to_float(m.group(0))
    if x is None:
        return ts.canonical(value)
    rest = text[m.end():]
    sci = SCI_AFTER.match(rest)
    if sci:
        x *= 10.0 ** int(sci.group(1) or sci.group(2))
    else:
        sc = SCALE_AFTER.match(rest)
        if sc:
            x *= SCALE[sc.group(1).lower()]
    return finite_or_none(x)


def classify_unparsed(value):
    if value is None or not str(value).strip():
        return "empty"
    text = str(value)
    if REFUSAL.search(text):
        return "refusal"
    if words_number(text) is not None:
        return "number_in_words"
    if PLACEHOLDER.search(text):
        return "placeholder"
    return "non_numeric_answer"


def parsed_format(value):
    """Format flags for an output the sealed extractor parses."""
    text = str(value)
    found = ts.NUMBER.findall(text)
    distinct = {to_float(f) for f in found} - {None}
    m = ts.NUMBER.search(text)
    rest = text[m.end():] if m else ""
    return {"multiple_numbers": len(distinct) > 1, "scale_word_after_first": bool(SCALE_AFTER.match(rest)),
            "scientific_after_first": bool(SCI_AFTER.match(rest)), "percent_sign": "%" in text}


def match_em(p, g):
    return p is not None and g is not None and p == g


def match_sm(p, g, pct):
    if p is None or g is None:
        return False
    return p == 0 if g == 0 else abs(p - g) <= (pct / 100.0) * abs(g)


def extractor_block(runs, qids, printed, n):
    """Per run and extractor: completion, EM and SM counts; per extractor: rankings and printed-cell matches."""
    out, arrays = {}, {}
    for run, rows in runs.items():
        gold = [ts.canonical(rows[q]["gt_answer"]) for q in qids]
        out[run] = {}
        for how in EXTRACTORS:
            pred = [extract(rows[q]["prediction"], how) for q in qids]
            em = np.array([match_em(p, g) for p, g in zip(pred, gold)])
            sm = {str(t): int(sum(match_sm(p, g, t) for p, g in zip(pred, gold))) for t in ts.TOLERANCES}
            parsed = int(sum(p is not None for p in pred))
            out[run][how] = {"parsed": parsed, "completion_rate": parsed / n, "em_count": int(em.sum()),
                             "em_pct": 100.0 * em.sum() / n, "sm_counts": sm,
                             "sm_pct": {k: 100.0 * v / n for k, v in sm.items()},
                             "em_among_parsed": (em.sum() / parsed) if parsed else None,
                             "changed_values_vs_sealed": None}
            arrays[(run, how)] = (em, pred)
        base = arrays[(run, "sealed_first_number")][1]
        for how in EXTRACTORS:
            out[run][how]["changed_values_vs_sealed"] = int(sum(a != b for a, b in zip(arrays[(run, how)][1], base)))
            out[run][how]["em_gained_vs_sealed"] = int((arrays[(run, how)][0] & ~arrays[(run, "sealed_first_number")][0]).sum())
            out[run][how]["em_lost_vs_sealed"] = int((~arrays[(run, how)][0] & arrays[(run, "sealed_first_number")][0]).sum())
    rankings = {}
    for how in EXTRACTORS:
        rankings[how] = {}
        for metric in ("em",) + tuple(str(t) for t in ts.TOLERANCES):
            for group, members in (("agents", ts.AGENTS), ("all_five", tuple(runs))):
                val = {r: (out[r][how]["em_count"] if metric == "em" else out[r][how]["sm_counts"][metric]) for r in members}
                rank = {r: 1 + sum(v > val[r] for v in val.values()) for r in members}
                rankings[how][f"{group}/{metric}"] = {"order": sorted(members, key=lambda r: (-val[r], r)), "rank": rank,
                                                      "counts": val}
    moved = []
    for how in EXTRACTORS[1:]:
        for key, node in rankings[how].items():
            if node["rank"] != rankings["sealed_first_number"][key]["rank"]:
                moved.append({"extractor": how, "ranking": key, "sealed_order": rankings["sealed_first_number"][key]["order"],
                              "new_order": node["order"], "sealed_counts": rankings["sealed_first_number"][key]["counts"],
                              "new_counts": node["counts"]})
    printed_match = {}
    for how in EXTRACTORS:
        hits_r = hits_t = 0
        for run, cells in printed.items():
            for cell, shown in cells.items():
                pct = out[run][how]["em_pct"] if cell == "em" else out[run][how]["sm_pct"][cell]
                hits_r += abs(round(pct + 1e-12, 2) - shown) < 1e-9
                hits_t += abs(r3.truncate2(pct) - shown) < 1e-9
        printed_match[how] = {"cells": sum(len(c) for c in printed.values()), "rounding_matches": int(hits_r),
                              "truncation_matches": int(hits_t)}
    return out, rankings, moved, printed_match, arrays


def em_pair_bootstrap(arrays, n, seed=1):
    """Paired question bootstrap of EM differences between agents under each extractor (seed 1, 10,000)."""
    w = cn.query_weights(n, ra.RESAMPLES, seed)
    out = {}
    for how in EXTRACTORS:
        for a, c in r3.PAIRS:
            d = arrays[(a, how)][0].astype(float) - arrays[(c, how)][0].astype(float)
            samples = (w @ d) / n
            lo, hi = ts.percentile_ci(samples)
            out[f"{how}/{r3.SHORT[a]}_minus_{r3.SHORT[c]}"] = {"point": float(d.mean()), "ci95": [lo, hi],
                                                                "resolved": bool(lo > 0 or hi < 0)}
    return out


def null_probs_cells(w, tcode, cells, peer_codes, ncodes, ncells):
    """cn.null_probs with the magnitude bin replaced by an arbitrary cell label (category times bin here)."""
    def key(code):
        return np.where(code >= 0, cells * (ncodes + 1) + code, -1)
    tkey = key(tcode)
    o1, o2 = peer_codes
    k1, k2 = key(o1), key(o2)
    kb = np.where((o1 == o2) & (o1 >= 0), k1, -1)
    present = np.unique(tkey[tkey >= 0])
    if len(present) == 0:
        present = np.array([-2])

    def column(keys):
        at = np.clip(np.searchsorted(present, keys), 0, len(present) - 1)
        return np.where((keys >= 0) & (present[at] == keys), at, -1)

    safe = np.where(column(tkey) >= 0, column(tkey), 0)

    def loo_count(okey):
        cw = cn.weighted_sums(w, cn.onehot(column(okey), len(present)))[:, safe]
        return cw - w * ((okey == tkey) & (tkey >= 0))[None, :]

    c1, c2, cb = loo_count(k1), loo_count(k2), loo_count(kb)
    tot = cn.weighted_sums(w, cn.onehot(cells, ncells))[:, cells] - w
    p = np.zeros(w.shape + (3,))
    ok = (tkey >= 0)[None, :] & (tot > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        p2 = np.where(ok, cb / tot, 0.0)
        p1 = np.where(ok, (c1 + c2 - 2 * cb) / tot, 0.0)
    p[:, :, 2], p[:, :, 1] = p2, p1
    p[:, :, 0] = 1.0 - p1 - p2
    return p


def cat_stats(w, units, ncodes, cat_idx, ncat):
    """Pooled and agent-stratified AUROC(k), both nulls and excesses, AUROC(b), AUROC(s) for one weight chunk."""
    nb = len(cn.BIN_NAMES)
    out, per, pairs = {}, {}, {}
    probs_bin, probs_cell = [], []
    for u in units:
        y, k, t = u["y"], u["k"], u["tcode"]
        every = np.ones(len(y), dtype=bool)
        ak, pw = r3.weighted_auc(w, k, y, every, 3)
        pb = cn.null_probs(w, t, u["bins"], u["peers"], ncodes)
        pc = null_probs_cells(w, t, cat_idx * nb + u["bins"], u["peers"], ncodes, ncat * nb)
        probs_bin.append(pb); probs_cell.append(pc)
        per[u["target"]] = {"auroc_k": ak, "null_bin": cn.expected_null_auroc(w, pb, y, every),
                            "null_catbin": cn.expected_null_auroc(w, pc, y, every)}
        pairs[u["target"]] = pw
    cols = np.concatenate([u["q"] for u in units])
    wu = w[:, cols]
    y = np.concatenate([u["y"] for u in units]); k = np.concatenate([u["k"] for u in units])
    b = (np.concatenate([u["tcode"] for u in units]) >= 0).astype(np.int64)
    every = np.ones(len(y), dtype=bool)
    ak, _ = r3.weighted_auc(wu, k, y, every, 3)
    ab, _ = r3.weighted_auc(wu, b, y, every, 2)
    asc, _ = r3.weighted_auc(wu, 3 * b + k, y, every, 6)
    nbin = cn.expected_null_auroc(wu, np.concatenate(probs_bin, axis=1), y, every)
    ncell = cn.expected_null_auroc(wu, np.concatenate(probs_cell, axis=1), y, every)
    out.update({"pooled/auroc_k": ak, "pooled/null_bin": nbin, "pooled/excess_bin": ak - nbin,
                "pooled/null_catbin": ncell, "pooled/excess_catbin": ak - ncell, "pooled/auroc_b": ab,
                "pooled/diff_s_minus_b": asc - ab})
    den = sum(pairs.values())
    with np.errstate(invalid="ignore", divide="ignore"):
        for key in ("auroc_k", "null_bin", "null_catbin"):
            num = sum(np.nan_to_num(per[a][key]) * pairs[a] for a in per)
            out[f"stratified/{key}"] = np.where(den > 0, num / den, np.nan)
    out["stratified/excess_bin"] = out["stratified/auroc_k"] - out["stratified/null_bin"]
    out["stratified/excess_catbin"] = out["stratified/auroc_k"] - out["stratified/null_catbin"]
    return out


def boot(units, ncodes, cat_idx, ncat, weight_fn):
    per_seed = {}
    for seed in ra.SEEDS:
        w_all = weight_fn(seed)
        acc = {}
        for start in range(0, ra.RESAMPLES, ra.CHUNK):
            with np.errstate(all="ignore"):
                part = cat_stats(w_all[start:start + ra.CHUNK], units, ncodes, cat_idx, ncat)
            for key, arr in part.items():
                acc.setdefault(key, []).append(arr)
        per_seed[seed] = {key: np.concatenate(v) for key, v in acc.items()}
    return per_seed


def permutations(units, label_fn, permutations_n, seed, coupled=None):
    """Monte Carlo null AUROC(k), pooled. Uncoupled: every target agent gets its own donor cycle inside the cells
    label_fn(u) gives. Coupled: one donor cycle per question (inside the labels `coupled`), shared by the three
    target agents, so the three units of a question take their peers from the same donor question."""
    rng = np.random.default_rng(seed)
    y = np.concatenate([u["y"] for u in units])
    out = np.empty(permutations_n)
    for t in range(permutations_n):
        shared = r3.donors(coupled, rng) if coupled is not None else None
        ks = [r3.null_k(u, shared if shared is not None else r3.donors(label_fn(u), rng)) for u in units]
        out[t] = r3.counts_auc(np.concatenate(ks), y)[0]
    return out


def ecommerce_block(pkg, results_dir, progress, started):
    runs = {nm: ts.load_run(results_dir, ECOM, nm) for nm in r3.RUNS}
    qids = sorted(set.intersection(*[set(r) for r in runs.values()]))
    n = len(qids)
    vals = {nm: [ts.canonical(runs[nm][q]["prediction"]) for q in qids] for nm in r3.RUNS}
    code_list, ncodes = cn.encode([vals[nm] for nm in r3.RUNS])
    codes = dict(zip(r3.RUNS, code_list))
    runs_y = {nm: ts.correctness(runs[nm], qids) for nm in r3.RUNS}
    units = [ra.units_for(a, codes, vals, runs_y, n) for a in ts.AGENTS]

    cats = [q.rsplit("_", 1)[1] if "_" in q else "" for q in qids]
    names, cat_idx = np.unique(np.array(cats), return_inverse=True)
    ncat = len(names)
    nb = len(cn.BIN_NAMES)
    correct_agents = sum(runs_y[a].astype(int) for a in ts.AGENTS)
    pos_q = correct_agents >= 1
    per_cat_q = np.bincount(cat_idx[pos_q], minlength=ncat)
    per_cat_u = np.bincount(cat_idx, weights=correct_agents, minlength=ncat).astype(int)
    order = np.argsort(-per_cat_u, kind="stable")
    spread = {"categories": int(ncat), "questions_per_category_min_max": [int(np.bincount(cat_idx).min()), int(np.bincount(cat_idx).max())],
              "positive_questions": int(pos_q.sum()), "positive_units": int(correct_agents.sum()),
              "categories_with_a_positive_question": int((per_cat_q > 0).sum()),
              "positive_questions_per_category_max": int(per_cat_q.max()),
              "positive_units_in_top_1_3_5_categories": [int(per_cat_u[order[:j]].sum()) for j in (1, 3, 5)],
              "histogram_positive_questions_per_category": {str(j): int((per_cat_q == j).sum()) for j in range(int(per_cat_q.max()) + 1)},
              "by_category": {str(names[i]): {"questions": int((cat_idx == i).sum()), "positive_questions": int(per_cat_q[i]),
                                              "positive_units": int(per_cat_u[i])} for i in order if per_cat_u[i] > 0}}

    table = {}
    for u in units:
        nm = r3.SHORT[u["target"]]
        table[nm] = {f"k={j}": {"correct": int(((u["k"] == j) & u["y"]).sum()), "wrong": int(((u["k"] == j) & ~u["y"]).sum())}
                     for j in range(3)}
    pooled = {f"k={j}": {key: sum(table[a][f"k={j}"][key] for a in table) for key in ("correct", "wrong")} for j in range(3)}
    carry_q = np.zeros(n, dtype=bool)
    for u in units:
        carry_q |= (u["k"] >= 1) & u["y"]
    carry_cats = np.unique(cat_idx[carry_q])
    k_table = {"pooled": pooled, "per_agent": table,
               "correct_units_with_k_ge_1": int(sum(pooled[f"k={j}"]["correct"] for j in (1, 2))),
               "distinct_questions_behind_them": int(carry_q.sum()),
               "categories_behind_them": [str(names[i]) for i in carry_cats]}

    ones = np.ones((1, n))
    with np.errstate(all="ignore"):
        point = {key: arr[0] for key, arr in cat_stats(ones, units, ncodes, cat_idx, ncat).items()}
    qboot = boot(units, ncodes, cat_idx, ncat, lambda s: cn.query_weights(n, ra.RESAMPLES, s))
    integrity.append_progress(progress, {"event": "query_bootstrap_done", "seconds": round(time.time() - started, 2)})
    cboot = boot(units, ncodes, cat_idx, ncat, lambda s: cn.cluster_weights(cat_idx, ra.RESAMPLES, s))
    integrity.append_progress(progress, {"event": "category_bootstrap_done", "seconds": round(time.time() - started, 2)})

    w_loco = (cat_idx[None, :] != np.arange(ncat)[:, None]).astype(float)
    with np.errstate(all="ignore"):
        loco = cat_stats(w_loco, units, ncodes, cat_idx, ncat)
    loco_ex = loco["pooled/excess_bin"]
    top = int(order[0])
    loco_summary = {"excess_bin_min": float(np.nanmin(loco_ex)), "excess_bin_max": float(np.nanmax(loco_ex)),
                    "categories_where_excess_le_0": int(np.sum(loco_ex <= 0)),
                    "min_category": str(names[int(np.nanargmin(loco_ex))]),
                    "drop_top_category": {"category": str(names[top]), "positive_units_dropped": int(per_cat_u[top]),
                                          "excess_bin": float(loco_ex[top]), "excess_catbin": float(loco["pooled/excess_catbin"][top])},
                    "excess_catbin_min": float(np.nanmin(loco["pooled/excess_catbin"])),
                    "per_category_excess_bin": {str(names[i]): float(loco_ex[i]) for i in range(ncat)}}
    integrity.append_progress(progress, {"event": "loco_done", "seconds": round(time.time() - started, 2)})

    def strict(u):
        return cat_idx * nb + u["bins"]

    def fallback(u):
        cell = cat_idx * nb + u["bins"]
        _, inv, cnt = np.unique(cell, return_inverse=True, return_counts=True)
        return np.where(cnt[inv] >= 2, cell, ncat * nb + u["bins"])

    alone = {}
    for name, fn in (("category_within_bin_strict", strict), ("category_within_bin_fallback", fallback)):
        tot = 0
        for u in units:
            _, inv, cnt = np.unique(fn(u), return_inverse=True, return_counts=True)
            tot += int((cnt[inv] == 1).sum())
        alone[name] = tot
    perms = {"within_bin_uncoupled_a3": permutations(units, lambda u: u["bins"], PERMUTATIONS, 1),
             "category_within_bin_strict": permutations(units, strict, PERMUTATIONS, 2),
             "category_within_bin_fallback": permutations(units, fallback, PERMUTATIONS, 3),
             "coupled_within_category": permutations(units, None, PERMUTATIONS, 4, coupled=cat_idx)}
    perm = {}
    for name, arr in perms.items():
        perm[name] = r3.perm_summary(point["pooled/auroc_k"], arr)
        perm[name]["units_alone_in_cell_k_forced_0"] = alone.get(name)
    integrity.append_progress(progress, {"event": "permutations_done", "seconds": round(time.time() - started, 2)})

    return {"n": n, "category_rule": "query id suffix after the last underscore", "spread": spread,
            "k_by_correctness": k_table, "query_bootstrap": r2.summarise_safe(point, qboot),
            "category_cluster_bootstrap": r2.summarise_safe(point, cboot), "leave_one_category_out": loco_summary,
            "permutation_null": perm}


def unparsed_block(runs, qids):
    out = {}
    for run, rows in runs.items():
        cls = {c: 0 for c in CLASSES}
        fmt = {"parsed": 0, "multiple_numbers": 0, "scale_word_after_first": 0, "scientific_after_first": 0, "percent_sign": 0}
        for q in qids:
            v = rows[q]["prediction"]
            if ts.canonical(v) is None:
                cls[classify_unparsed(v)] += 1
            else:
                fmt["parsed"] += 1
                for key, flag in parsed_format(v).items():
                    fmt[key] += int(flag)
        out[run] = {"unparsed": sum(cls.values()), "unparsed_classes": cls, "parsed_format": fmt}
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
    for split, listing in r3.SPLITS.items():
        bad = ra.check_inputs(pkg, listing, results_dir, split)
        if bad:
            print("input hash check failed: " + "; ".join(bad), file=sys.stderr)
            return 4
    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")
    started = time.time()
    integrity.append_progress(progress, {"event": "start", "run": run_name, "t": time.strftime("%Y-%m-%dT%H:%M:%S")})
    with open(os.path.join(pkg, r3.PRINTED)) as f:
        printed = json.load(f)["cells"]
    summary = {"run": run_name, "amendment": "AMENDMENT-4.md", "resamples": ra.RESAMPLES, "seeds": list(ra.SEEDS),
               "permutations": PERMUTATIONS, "extractors": list(EXTRACTORS), "unparsed_classes": list(CLASSES)}
    summary["ecommerce_category"] = ecommerce_block(pkg, results_dir, progress, started)

    summary["extractor_audit"] = {}
    for split in r3.SPLITS:
        runs = {nm: ts.load_run(results_dir, split, nm) for nm in r3.RUNS}
        qids = sorted(set.intersection(*[set(r) for r in runs.values()]))
        n = len(qids)
        cells, rankings, moved, printed_match, arrays = extractor_block(runs, qids, printed[split], n)
        summary["extractor_audit"][split] = {"n": n, "unparsed": unparsed_block(runs, qids), "cells": cells,
                                             "rankings": rankings, "rankings_that_move": moved,
                                             "printed_cell_matches": printed_match,
                                             "agent_em_differences": em_pair_bootstrap(arrays, n)}
    summary["rankings_that_move_all_splits"] = sum(len(s["rankings_that_move"]) for s in summary["extractor_audit"].values())
    integrity.append_progress(progress, {"event": "extractor_audit_done", "seconds": round(time.time() - started, 2)})

    with open(os.path.join(pkg, A3_SUMMARY)) as f:
        a3 = json.load(f)
    ours = summary["ecommerce_category"]["query_bootstrap"]["pooled"]
    theirs = a3["splits"][ECOM]["query_bootstrap"]["pooled"]
    summary["tie_to_a3"] = {
        "excess_k": {"a4_point": ours["excess_bin"]["point"], "a3_point": theirs["excess_k"]["point"],
                     "point_gap": abs(ours["excess_bin"]["point"] - theirs["excess_k"]["point"]),
                     "ci95_gap": max(abs(a - b) for a, b in zip(ours["excess_bin"]["ci95"], theirs["excess_k"]["ci95"]))},
        "auroc_k": {"point_gap": abs(ours["auroc_k"]["point"] - theirs["auroc_k"]["point"]),
                    "ci95_gap": max(abs(a - b) for a, b in zip(ours["auroc_k"]["ci95"], theirs["auroc_k"]["ci95"]))},
        "permutation_p_pooled": {"a4": summary["ecommerce_category"]["permutation_null"]["within_bin_uncoupled_a3"]["p_one_sided"],
                                 "a3": a3["splits"][ECOM]["permutation_null"]["pooled"]["p_one_sided"]}}

    with open(os.path.join(pkg, DECISIONS)) as f:
        rules = json.load(f)["decisions"]
    summary["decisions"] = r3.decide_all(summary, rules)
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
