"""Second implementation of the AMENDMENT-3 analyses (parse-conditioned Table 5, parse baseline, stratified AUROC).

Written from AMENDMENT-3.md, environment/amendment-3-decisions.json, environment/table5-printed.json and the released
per-query files. It imports nothing from src/ or scripts/. The parser, the canonical value, the magnitude bins and the
exact within-magnitude null come from validate/validate_amendment.py, the separately written validator of AMENDMENT-1
and AMENDMENT-2 (itself free of producer imports). Everything new in AMENDMENT-3 is computed here: b, s = 3b + k,
pooled, parsed-only and agent-stratified AUROC (two ways for points: level counting and mid-rank Mann-Whitney), the
stratified null and excess, parse-conditioned EM with Clopper-Pearson intervals, the agent rankings, the distinct
questions behind the positives, the Table 5 rounding and truncation flags, the question-level within-bin permutation
null on its own Monte Carlo stream, and every interval on an independent Philox bootstrap stream.

Point values must agree to 1e-9. Intervals agree within 0.01, or 0.03 where the block has fewer than 30 positive
units, widened to the producer's own spread over its five seeds where that is larger. Permutation null means agree
within 0.005, null quantiles within 0.015, and p-values must give the same decision at 0.05 (and be equal when no
null draw reaches the observed value in either stream). Then planted corruptions must each be rejected.

Usage: validate_amendment3.py <a3-run> <out.json>   (out.json must not exist)
"""
import copy
import json
import math
import os
import sys
import time
from fractions import Fraction

import numpy as np
from scipy.stats import beta, rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_amendment as va  # noqa: E402

PKG = va.PKG
AGENTS = va.AGENTS
CONTROLS = va.CONTROLS
RUNS = va.RUNS
SHORT = {"deep_research_react": "react", "deep_research_search_o1": "search_o1", "deep_research_search_r1": "search_r1"}
PAIRS = {"react_minus_search_o1": ("deep_research_react", "deep_research_search_o1"),
         "search_r1_minus_search_o1": ("deep_research_search_r1", "deep_research_search_o1"),
         "react_minus_search_r1": ("deep_research_react", "deep_research_search_r1")}
SPLITS = {"wiki1_test": "environment/inputs.sha256", "wiki2_test": "environment/inputs.sha256",
          "ecommerce_test": "environment/inputs-ecommerce.sha256"}
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json"]
DECISIONS = "environment/amendment-3-decisions.json"
PRINTED = "environment/table5-printed.json"
A2_SUMMARY = "results/amendment/a2-ecommerce/summary.json"
CELLS = ["em", "10.0", "20.0", "50.0", "90.0"]
RESAMPLES = 10000
PERMS = 10000
CHUNK = 500
BOOT_SEED = 20261211
PERM_SEED = 20261212
EXACT = 1e-9
BOOT_TOL, BOOT_TOL_FEW, FEW = 0.01, 0.03, 30
PERM_MEAN_TOL, PERM_Q_TOL = 0.005, 0.015
METRICS = ["auroc_k", "auroc_b", "auroc_s", "auroc_k_parsed_only", "null_auroc_k", "diff_k_minus_b", "diff_s_minus_b",
           "excess_k"]



def load_split(split, overrides=None):
    raw = {}
    for run in RUNS:
        key = (split, run)
        if overrides and key in overrides:
            raw[run] = overrides[key]
        else:
            with open(va.raw_path(split, run), "rb") as f:
                raw[run] = f.read()
    return raw


def listing_hashes(split, raw):
    want = {}
    with open(os.path.join(PKG, SPLITS[split])) as f:
        for line in f:
            if line.strip():
                h, rel = line.split(None, 1)
                want[rel.strip()] = h
    return {f"{split}/generation_{run}/evaluation_results_per_query_metrics.jsonl":
            (want.get(f"{split}/generation_{run}/evaluation_results_per_query_metrics.jsonl"), va.sha(b))
            for run, b in raw.items()}


def seal_hashes(overrides=None):
    out = {}
    for seal in SEALS:
        if overrides and seal in overrides:
            files = overrides[seal]
        else:
            with open(os.path.join(PKG, seal)) as f:
                files = json.load(f)["files"]
        for rel, h in files.items():
            with open(os.path.join(PKG, rel), "rb") as f:
                out[f"{seal}:{rel}"] = (h, va.sha(f.read()))
    return out


def prepare(raw):
    d = va.build(raw)
    rows = {run: {json.loads(x)["qid"]: json.loads(x) for x in b.decode("utf-8").splitlines() if x.strip()}
            for run, b in raw.items()}
    d["sm_stored"] = {run: {key: np.array([bool(rows[run][q]["soft_matches"].get(key)) for q in d["qids"]])
                            for key in CELLS[1:]} for run in RUNS}
    d["parsed"] = {run: d["codes"][run] >= 0 for run in RUNS}
    units = {}
    for a in AGENTS:
        u = va.make_unit(d, a)
        u["b"] = d["parsed"][a].astype(int)
        u["s"] = 3 * u["b"] + u["k"]
        units[a] = u
    d["common"] = np.logical_and.reduce([d["parsed"][a] for a in AGENTS])
    return d, units



def onehot(s):
    levels, inv = np.unique(s, return_inverse=True)
    M = np.zeros((len(s), len(levels)))
    M[np.arange(len(s)), inv] = 1.0
    return M


def wauroc_parts(W, y, s, mask=None):
    """Weighted AUROC numerator and denominator over (positive, negative) pairs; W is r x n."""
    if mask is not None:
        W, y, s = W[:, mask], y[mask], s[mask]
    if y.sum() == 0 or (~y).sum() == 0:
        r = W.shape[0]
        return np.zeros(r), np.zeros(r)
    M = onehot(s)
    A, B = W[:, y] @ M[y], W[:, ~y] @ M[~y]
    num = (A * (np.cumsum(B, axis=1) - B)).sum(axis=1) + 0.5 * (A * B).sum(axis=1)
    return num, A.sum(axis=1) * B.sum(axis=1)


def level_auroc(A, B):
    num = A[:, 1] * B[:, 0] + A[:, 2] * (B[:, 0] + B[:, 1]) + 0.5 * (A * B).sum(axis=1)
    return num, A.sum(axis=1) * B.sum(axis=1)


def null_levels(W, u):
    """Expected weighted counts of null k levels (0, 1, 2) among positive and among negative units."""
    P = va.null_dists(W, u, "peers")
    return np.einsum("rn,rnl->rl", W[:, u["y"]], P[:, u["y"]]), np.einsum("rn,rnl->rl", W[:, ~u["y"]], P[:, ~u["y"]])


def ratio(num, den):
    return np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)


def mann_whitney(y, s):
    pos, neg = int(y.sum()), int((~y).sum())
    if pos == 0 or neg == 0:
        return float("nan")
    r = rankdata(s)
    return float((r[y].sum() - pos * (pos + 1) / 2) / (pos * neg))


def block_stats(W, units, d):
    """All AUROC statistics for each agent, pooled and stratified, under query weights W (r x n)."""
    out, parts = {}, {}
    for a in AGENTS:
        u = units[a]
        p = {"k": wauroc_parts(W, u["y"], u["k"]), "b": wauroc_parts(W, u["y"], u["b"]),
             "s": wauroc_parts(W, u["y"], u["s"]), "kp": wauroc_parts(W, u["y"], u["k"], u["b"] == 1),
             "levels": null_levels(W, u)}
        p["null"] = level_auroc(*p["levels"])
        parts[a] = p
        m = {"auroc_k": ratio(*p["k"]), "auroc_b": ratio(*p["b"]), "auroc_s": ratio(*p["s"]),
             "auroc_k_parsed_only": ratio(*p["kp"]), "null_auroc_k": ratio(*p["null"])}
        m["diff_k_minus_b"] = m["auroc_k"] - m["auroc_b"]
        m["diff_s_minus_b"] = m["auroc_s"] - m["auroc_b"]
        m["excess_k"] = m["auroc_k"] - m["null_auroc_k"]
        out[SHORT[a]] = m
    Wp = np.hstack([W] * len(AGENTS))
    yp = np.concatenate([units[a]["y"] for a in AGENTS])
    cat = {key: np.concatenate([units[a][key] for a in AGENTS]) for key in ("k", "b", "s", "t")}
    pooled = {"auroc_k": ratio(*wauroc_parts(Wp, yp, cat["k"])), "auroc_b": ratio(*wauroc_parts(Wp, yp, cat["b"])),
              "auroc_s": ratio(*wauroc_parts(Wp, yp, cat["s"])),
              "auroc_k_parsed_only": ratio(*wauroc_parts(Wp, yp, cat["k"], cat["b"] == 1))}
    PA = sum(parts[a]["levels"][0] for a in AGENTS)
    PB = sum(parts[a]["levels"][1] for a in AGENTS)
    pooled["null_auroc_k"] = ratio(*level_auroc(PA, PB))
    pooled["excess_k"] = pooled["auroc_k"] - pooled["null_auroc_k"]
    pooled["diff_k_minus_b"] = pooled["auroc_k"] - pooled["auroc_b"]
    pooled["diff_s_minus_b"] = pooled["auroc_s"] - pooled["auroc_b"]
    pooled["within_value_k"] = va.within_value(Wp, yp, cat["k"], cat["t"])
    out["pooled"] = pooled
    strat = {}
    for name, key in (("auroc_k", "k"), ("auroc_b", "b"), ("auroc_s", "s"), ("auroc_k_parsed_only", "kp"),
                      ("null_auroc_k", "null")):
        strat[name] = ratio(sum(parts[a][key][0] for a in AGENTS), sum(parts[a][key][1] for a in AGENTS))
    strat["excess_k"] = strat["auroc_k"] - strat["null_auroc_k"]
    strat["diff_k_minus_b"] = strat["auroc_k"] - strat["auroc_b"]
    strat["diff_s_minus_b"] = strat["auroc_s"] - strat["auroc_b"]
    out["stratified"] = strat

    em, emd = {}, {}
    for run in RUNS:
        y, pr = d["stored_em"][run].astype(float), d["parsed"][run].astype(float)
        c = d["common"].astype(float)
        em[run] = {"overall": ratio(W @ y, W.sum(axis=1)), "parsed": ratio(W @ (y * pr), W @ pr),
                   "common_parsed": ratio(W @ (y * c), W @ c)}
    for name, (a, b) in PAIRS.items():
        emd[name] = {k: em[a][k] - em[b][k] for k in ("overall", "parsed", "common_parsed")}
    out["em"], out["em_diff"] = em, emd
    return out



def cp(x, n):
    lo = 0.0 if x == 0 else float(beta.ppf(0.025, x, n - x + 1))
    hi = 1.0 if x == n else float(beta.ppf(0.975, x + 1, n - x))
    return [lo, hi]


def round_half_up_2(fr):
    return math.floor(fr * 100 + Fraction(1, 2)) / 100


def trunc_2(fr):
    return math.floor(fr * 100) / 100


def points(split, d, units, printed):
    n = d["n"]
    one = np.ones((1, n))
    st = block_stats(one, units, d)
    flat = {blk: {m: float(v[0]) for m, v in vals.items()} for blk, vals in st.items() if blk not in ("em", "em_diff")}
    pos = {a: int(units[a]["y"].sum()) for a in AGENTS}
    ncorrect = sum(units[a]["y"].astype(int) for a in AGENTS)
    positives = {"positive_units": sum(pos.values()), "questions_with_a_correct_agent": int((ncorrect > 0).sum()),
                 "questions_by_number_of_correct_agents": {str(m): int((ncorrect == m).sum()) for m in range(4)},
                 "positives_per_agent": {SHORT[a]: pos[a] for a in AGENTS}}
    pce = {}
    for run in RUNS:
        y, pr, c = d["stored_em"][run], d["parsed"][run], d["common"]
        blk = {}
        for name, mask in (("overall", np.ones(n, bool)), ("among_parsed", pr), ("among_all_three_agents_parsed", c)):
            x, m = int((y & mask).sum()), int(mask.sum())
            blk[name] = {"count": x, "n": m, "rate": x / m if m else float("nan"), "cp95": cp(x, m)}
        blk["correct_but_unparsed"] = int((y & ~pr).sum())
        pce[run] = blk
    ranking = {}
    for name in ("overall", "among_parsed", "among_all_three_agents_parsed"):
        order = sorted(range(len(AGENTS)), key=lambda i: (-pce[AGENTS[i]][name]["rate"], i))
        ranking[name] = [SHORT[AGENTS[i]] for i in order]
    cells = []
    for run in printed[split]:  # row order of the printed table
        for cell in CELLS:
            hits = d["stored_em"][run] if cell == "em" else d["sm_stored"][run][cell]
            x = int(hits.sum())
            fr = Fraction(100 * x, n)
            pv = printed[split][run][cell]
            r2, t2 = round_half_up_2(fr), trunc_2(fr)
            cells.append({"run": run, "cell": cell, "count": x, "n": n, "exact_pct": float(fr), "printed": pv,
                          "rounded_2dp": r2, "truncated_2dp": t2, "rounding_matches": abs(r2 - pv) < 1e-9,
                          "truncation_matches": abs(t2 - pv) < 1e-9})
    counts = {"cells": len(cells), "rounding_matches": sum(c["rounding_matches"] for c in cells),
              "truncation_matches": sum(c["truncation_matches"] for c in cells),
              "both_match": sum(c["rounding_matches"] and c["truncation_matches"] for c in cells),
              "neither_matches": sum(not (c["rounding_matches"] or c["truncation_matches"]) for c in cells)}
    mism = {run: int((d["stored_em"][run] != d["own_em"][run]).sum()) + int(d["sm_mismatch"][run]) for run in RUNS}
    em_pts = {run: {k: float(v[0]) for k, v in st["em"][run].items()} for run in RUNS}
    emd_pts = {p: {k: float(v[0]) for k, v in st["em_diff"][p].items()} for p in PAIRS}
    mw = {SHORT[a]: {"auroc_k": mann_whitney(units[a]["y"], units[a]["k"]),
                     "auroc_b": mann_whitney(units[a]["y"], units[a]["b"]),
                     "auroc_s": mann_whitney(units[a]["y"], units[a]["s"])} for a in AGENTS}
    yp = np.concatenate([units[a]["y"] for a in AGENTS])
    mw["pooled"] = {m: mann_whitney(yp, np.concatenate([units[a][key] for a in AGENTS]))
                    for m, key in (("auroc_k", "k"), ("auroc_b", "b"), ("auroc_s", "s"))}
    return {"n": n, "stats": flat, "positives": positives, "pce": pce, "ranking": ranking, "cells": cells,
            "cell_counts": counts, "mismatch": mism, "em": em_pts, "em_diff": emd_pts, "mann_whitney": mw}



def bootstrap(d, units):
    n = d["n"]
    rng = np.random.Generator(np.random.Philox(BOOT_SEED))
    acc = {}

    def push(path, arr):
        acc.setdefault(path, []).append(arr)

    for start in range(0, RESAMPLES, CHUNK):
        r = min(CHUNK, RESAMPLES - start)
        W = rng.multinomial(n, np.full(n, 1.0 / n), size=r).astype(float)
        st = block_stats(W, units, d)
        for blk, vals in st.items():
            if blk in ("em", "em_diff"):
                for run, mm in vals.items():
                    for k, v in mm.items():
                        push((blk, run, k), v)
            else:
                for m, v in vals.items():
                    push((blk, m), v)
    out = {}
    for path, parts in acc.items():
        v = np.concatenate(parts)
        ok = v[~np.isnan(v)]
        out[path] = {"ci95": [float(np.percentile(ok, 2.5)), float(np.percentile(ok, 97.5))] if len(ok) else [None, None],
                     "nan": int(np.isnan(v).sum())}
    return out


def perm_k(u, rng):
    """Question-level within-bin cycle: each question takes the peer answers of the next question in its bin."""
    n = len(u["t"])
    src = np.arange(n)
    for b in np.unique(u["bins"]):
        if b == "unparsed":
            continue
        idx = np.where(u["bins"] == b)[0]
        if len(idx) < 2:
            src[idx] = -1
            continue
        order = rng.permutation(idx)
        src[order] = np.roll(order, -1)
    t, parsed = u["t"], u["t"] >= 0
    k = np.zeros(n, dtype=int)
    ok = parsed & (src >= 0)
    for p in u["peers"]:
        k[ok] += (p[src[ok]] == t[ok]).astype(int)
    return k


def permutation(units, observed):
    rng = np.random.Generator(np.random.Philox(PERM_SEED))
    one = np.ones((1, len(units[AGENTS[0]]["t"])))
    null = {key: np.empty(PERMS) for key in ("pooled", "stratified", "react", "search_o1", "search_r1")}
    yp = np.concatenate([units[a]["y"] for a in AGENTS])
    Wp = np.hstack([one] * len(AGENTS))
    for i in range(PERMS):
        ks = {a: perm_k(units[a], rng) for a in AGENTS}
        parts = {a: wauroc_parts(one, units[a]["y"], ks[a]) for a in AGENTS}
        for a in AGENTS:
            null[SHORT[a]][i] = ratio(*parts[a])[0]
        null["stratified"][i] = ratio(sum(parts[a][0] for a in AGENTS), sum(parts[a][1] for a in AGENTS))[0]
        null["pooled"][i] = ratio(*wauroc_parts(Wp, yp, np.concatenate([ks[a] for a in AGENTS])))[0]
    out = {}
    for key, v in null.items():
        obs = observed[key]
        ge = int((v >= obs - 1e-12).sum())
        out[key] = {"observed": obs, "null_mean": float(v.mean()),
                    "null_2_5_97_5": [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))],
                    "exceed": ge, "p_one_sided": (1 + ge) / (PERMS + 1)}
    return out



def num_eq(a, b, tol=EXACT):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, float) and math.isnan(a) or isinstance(b, float) and math.isnan(b):
        return isinstance(a, float) and math.isnan(a) and isinstance(b, float) and math.isnan(b)
    return abs(float(a) - float(b)) <= tol


def decide(est, lo, hi, null, tie, floor_ok):
    if not floor_ok:
        return "inconclusive (floor not met)"
    if lo > null:
        return "supported"
    if hi < null:
        return "refuted"
    if tie is not None and lo >= null - tie and hi <= null + tie:
        return "tie"
    return "inconclusive"


def check_points(ck, split, s, e):
    tag = split
    ck.add(f"{tag}: cohort size", s["n"] == e["n"], f"{s['n']} vs {e['n']}")
    ck.add(f"{tag}: positives block", s["positives"] == e["positives"], json.dumps(e["positives"]))
    for run in RUNS:
        for name in ("overall", "among_parsed", "among_all_three_agents_parsed"):
            a, b = s["parse_conditioned_em"][run][name], e["pce"][run][name]
            ok = a["count"] == b["count"] and a["n"] == b["n"] and num_eq(a["rate"], b["rate"]) and \
                all(num_eq(x, y, 1e-9) for x, y in zip(a["cp95"], b["cp95"]))
            ck.add(f"{tag}: parse-conditioned EM {run} {name}", ok, f"{b['count']} of {b['n']}")
        ck.add(f"{tag}: correct but unparsed {run}", s["parse_conditioned_em"][run]["correct_but_unparsed"] ==
               e["pce"][run]["correct_but_unparsed"], str(e["pce"][run]["correct_but_unparsed"]))
        ck.add(f"{tag}: record mismatches {run}", s["record_mismatches"][run] == e["mismatch"][run], str(e["mismatch"][run]))
    ck.add(f"{tag}: agent rankings", s["agent_ranking_by_em"] == e["ranking"], json.dumps(e["ranking"]))
    ok_cells = len(s["table5_cells"]) == len(e["cells"])
    bad = []
    for a, b in zip(s["table5_cells"], e["cells"]):
        same = all(a[key] == b[key] for key in ("run", "cell", "count", "n", "rounding_matches", "truncation_matches")) \
            and all(num_eq(a[key], b[key]) for key in ("exact_pct", "printed", "rounded_2dp", "truncated_2dp"))
        if not same:
            bad.append(f"{b['run']}/{b['cell']}")
    ck.add(f"{tag}: Table 5 cells (count, exact, rounding, truncation, flags)", ok_cells and not bad, ",".join(bad[:5]))
    ck.add(f"{tag}: Table 5 cell counts", s["table5_cell_counts"] == e["cell_counts"], json.dumps(e["cell_counts"]))
    qb = s["query_bootstrap"]
    for blk, vals in e["stats"].items():
        for m, v in vals.items():
            got = qb.get(blk, {}).get(m, {}).get("point")
            ck.add(f"{tag}: point {blk}/{m}", num_eq(got, v), f"summary {got} vs {v}")
    for blk, vals in e["mann_whitney"].items():
        for m, v in vals.items():
            ck.add(f"{tag}: Mann-Whitney {blk}/{m}", num_eq(qb[blk][m]["point"], v), f"{v}")
    for run in RUNS:
        for k, v in e["em"][run].items():
            ck.add(f"{tag}: point em {run}/{k}", num_eq(qb["em"][run][k]["point"], v), f"{v}")
    for p in PAIRS:
        for k, v in e["em_diff"][p].items():
            ck.add(f"{tag}: point em_diff {p}/{k}", num_eq(qb["em_diff"][p][k]["point"], v), f"{v}")
    for key in ("pooled", "stratified", "react", "search_o1", "search_r1"):
        obs = e["stats"][key]["auroc_k"]
        ck.add(f"{tag}: permutation observed {key}", num_eq(s["permutation_null"][key]["observed"], obs), f"{obs}")


def interval_tol(entry, few):
    tol = BOOT_TOL_FEW if few else BOOT_TOL
    seeds = entry.get("ci95_by_seed", {})
    if seeds:
        lo = [v[0] for v in seeds.values() if v[0] is not None]
        hi = [v[1] for v in seeds.values() if v[1] is not None]
        if lo and hi:
            tol = max(tol, 1.5 * (max(lo) - min(lo)), 1.5 * (max(hi) - min(hi)))
    return tol


def check_intervals(ck, split, s, boot, e):
    qb = s["query_bootstrap"]
    pos = e["positives"]
    for path, res in boot.items():
        if path[0] in ("em", "em_diff"):
            entry = qb[path[0]][path[1]][path[2]]
            few = False
        else:
            entry = qb[path[0]][path[1]]
            nposit = pos["positive_units"] if path[0] in ("pooled", "stratified") else pos["positives_per_agent"][path[0]]
            few = nposit < FEW
        tol = interval_tol(entry, few)
        got = entry["ci95"]
        ok = res["ci95"][0] is not None and all(abs(a - b) <= tol for a, b in zip(got, res["ci95"]))
        ok = ok and got == entry["ci95_by_seed"]["1"]
        ck.add(f"{split}: interval {'/'.join(path)}", ok,
               f"summary {[round(x, 4) for x in got]} vs independent {[round(x, 4) for x in res['ci95']]} tol {tol:.3f}")


def check_permutation(ck, split, s, perm):
    for key, res in perm.items():
        a = s["permutation_null"][key]
        ok = abs(a["null_mean"] - res["null_mean"]) <= PERM_MEAN_TOL and \
            all(abs(x - y) <= PERM_Q_TOL for x, y in zip(a["null_2_5_97_5"], res["null_2_5_97_5"])) and \
            (a["p_one_sided"] < 0.05) == (res["p_one_sided"] < 0.05) and a["permutations"] == PERMS
        if res["exceed"] == 0:
            ok = ok and num_eq(a["p_one_sided"], 1 / (PERMS + 1))
        ck.add(f"{split}: permutation null {key}", ok,
               f"summary mean {a['null_mean']:.4f} p {a['p_one_sided']:.5f}; independent mean {res['null_mean']:.4f} "
               f"p {res['p_one_sided']:.5f} ({res['exceed']} of {PERMS} at or above)")


def pointer(tree, p):
    node = tree
    for part in p.strip("/").split("/"):
        node = node[part]
    return node


def check_decisions(ck, summary, boots):
    with open(os.path.join(PKG, DECISIONS)) as f:
        rules = json.load(f)["decisions"]
    got = summary["decisions"]
    ck.add("decisions: count and order", [r["name"] for r in rules] == [g["name"] for g in got], f"{len(rules)} rules")
    for rule, g in zip(rules, got):
        if rule.get("kind") == "p_value":
            p = pointer(summary, rule["p"])
            want = "supported" if p < rule["alpha"] else "not supported"
            ck.add(f"decision {rule['name'][:2]}", g.get("outcome") == want and num_eq(g.get("p"), p), f"{want}, p {p}")
            continue
        est, ci = pointer(summary, rule["estimate"]), pointer(summary, rule["interval"])
        floor_ok = all(pointer(summary, fl["pointer"]) >= fl["min"] for fl in rule.get("floors", []))
        want = decide(est, ci[0], ci[1], rule["null_value"], rule.get("tie_margin"), floor_ok)
        seeds = pointer(summary, rule["interval"].rsplit("/", 1)[0] + "/ci95_by_seed")
        per_seed = [decide(est, seeds[str(i)][0], seeds[str(i)][1], rule["null_value"], rule.get("tie_margin"), True)
                    for i in range(1, 6)]
        ok = g["outcome"] == want and num_eq(g["estimate"], est) and g["interval"] == ci and \
            g.get("outcomes_seeds_1_to_5_ignoring_floors") == per_seed
        ck.add(f"decision {rule['name'][:2]}", ok, f"{want}; seeds {per_seed}")
        parts = rule["interval"].strip("/").split("/")
        split, rest = parts[1], parts[3:-1]
        path = tuple(rest)
        if split in boots and path in boots[split]:
            mine = boots[split][path]["ci95"]
            indep = decide(est, mine[0], mine[1], rule["null_value"], rule.get("tie_margin"), floor_ok)
            ck.add(f"decision {rule['name'][:2]} on the independent stream (informational)", True,
                   f"{indep} with {[round(x, 4) for x in mine]}" + ("" if indep == want else "; differs at the boundary"))


def check_hashes(ck, hashes, seals):
    for rel, (want, got) in hashes.items():
        ck.add(f"input hash {rel}", want == got, got[:12])
    for key, (want, got) in seals.items():
        ck.add(f"seal {key}", want == got, got[:12])


def check_tie(ck, summary):
    with open(os.path.join(PKG, A2_SUMMARY)) as f:
        a2 = json.load(f)["pooled_targets"]["query_bootstrap"]["all"]
    a3 = summary["splits"]["ecommerce_test"]["query_bootstrap"]["pooled"]
    for m in ("auroc_k", "excess_k", "null_auroc_k", "within_value_k"):
        ok = a3[m]["point"] == a2[m]["point"] and a3[m]["ci95"] == a2[m]["ci95"]
        rec = summary["tie_to_a2"][m]
        ok = ok and rec["point_gap"] == 0.0 and rec["ci95_gap"] == 0.0 and rec["a2_point"] == a2[m]["point"]
        ck.add(f"tie to AMENDMENT-2 pooled {m} (point and seed-1 interval equal)", ok, f"{a2[m]['point']}")


def check_all_splits(ck, summary):
    allc = summary["table5_all_splits"]
    cells = [c for sp in summary["splits"].values() for c in sp["table5_cells"]]
    want = {"cells": len(cells), "rounding_matches": sum(c["rounding_matches"] for c in cells),
            "truncation_matches": sum(c["truncation_matches"] for c in cells),
            "neither_matches": sum(not (c["rounding_matches"] or c["truncation_matches"]) for c in cells)}
    ck.add("Table 5 totals over the three splits", allc == want, json.dumps(want))
    ck.add("run settings (10,000 resamples, seeds 1 to 5, 10,000 permutations)",
           summary["resamples"] == RESAMPLES and summary["seeds"] == [1, 2, 3, 4, 5] and summary["permutations"] == PERMS,
           "")


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": detail})

    def failed(self):
        return [c for c in self.items if not c["ok"]]


def evaluate(summary, raw_overrides=None, seal_overrides=None, printed=None, boots=None, perms=None, run_name=None):
    ck = Checks()
    if printed is None:
        with open(os.path.join(PKG, PRINTED)) as f:
            printed = json.load(f)["cells"]
    ck.add("run name", summary.get("run") == run_name, str(summary.get("run")))
    check_hashes(ck, {}, seal_hashes(seal_overrides))
    for split in SPLITS:
        raw = load_split(split, raw_overrides)
        check_hashes(ck, listing_hashes(split, raw), {})
        d, units = prepare(raw)
        e = points(split, d, units, printed)
        s = summary["splits"][split]
        check_points(ck, split, s, e)
        if boots is not None:
            check_intervals(ck, split, s, boots[split], e)
        if perms is not None:
            check_permutation(ck, split, s, perms[split])
    check_decisions(ck, summary, boots or {})
    check_tie(ck, summary)
    check_all_splits(ck, summary)
    return ck



def edit_rows(raw_bytes, fn):
    rows = [json.loads(x) for x in raw_bytes.decode("utf-8").splitlines() if x.strip()]
    rows = fn(rows)
    return ("\n".join(json.dumps(r) for r in rows) + "\n").encode("utf-8")


def corruptions(summary, run_name, boots, perms):
    """Each corruption must make evaluate() fail. Raw-file corruptions skip the hash check by re-listing the hash."""
    out = []

    def raw_case(name, split, run, fn, keep_hash_check=False):
        b = edit_rows(load_split(split)[run], fn)
        over = {(split, run): b}
        global listing_hashes
        real = listing_hashes
        if not keep_hash_check:
            listing_hashes = lambda sp, raw: {k: (v[1], v[1]) for k, v in real(sp, raw).items()}  # noqa: E731
        try:
            ck = evaluate(summary, raw_overrides=over, run_name=run_name)
        finally:
            listing_hashes = real
        out.append({"name": name, "rejected": bool(ck.failed()), "caught_by": [c["name"] for c in ck.failed()][:3]})

    def first(rows, cond):
        return next(i for i, r in enumerate(rows) if cond(r))

    def rotate_predictions(rows):
        preds = [r["prediction"] for r in rows]
        for r, p in zip(rows, preds[1:] + preds[:1]):
            r["prediction"] = p
        return rows

    def flip_wrong_to_right(rows):
        i = first(rows, lambda r: r["exact_match"] == 0.0 and va.canon(r["prediction"]) is not None)
        rows[i]["exact_match"] = 1.0
        return rows

    def flip_right_to_wrong(rows):
        i = first(rows, lambda r: r["exact_match"] == 1.0)
        rows[i]["exact_match"] = 0.0
        return rows

    def drop_one(rows):
        return rows[1:]

    def unparse_correct(rows):
        i = first(rows, lambda r: r["exact_match"] == 1.0)
        rows[i]["prediction"] = "I cannot determine this."
        return rows

    react_w2 = {json.loads(x)["qid"]: json.loads(x) for x in load_split("wiki2_test")["deep_research_react"]
                .decode("utf-8").splitlines() if x.strip()}

    def change_prediction(rows):
        """A wrong Search-o1 answer replaced by ReAct's different parsed answer to the same question (new agreement)."""
        i = first(rows, lambda r: r["exact_match"] == 0.0 and r["qid"] in react_w2
                  and va.canon(react_w2[r["qid"]]["prediction"]) is not None
                  and va.canon(react_w2[r["qid"]]["prediction"]) != va.canon(r["prediction"])
                  and react_w2[r["qid"]]["exact_match"] == 0.0)
        rows[i]["prediction"] = react_w2[rows[i]["qid"]]["prediction"]
        return rows

    def flip_soft_match(rows):
        rows[0]["soft_matches"]["50.0"] = not rows[0]["soft_matches"].get("50.0")
        return rows

    def trailing_space(rows):
        rows[0]["query"] = rows[0]["query"] + " "
        return rows

    raw_case("reorder: predictions of Search-o1 rotated by one question (Ecommerce)", "ecommerce_test",
             "deep_research_search_o1", rotate_predictions)
    raw_case("label flip: one parsed wrong ReAct answer marked correct (Ecommerce)", "ecommerce_test",
             "deep_research_react", flip_wrong_to_right)
    raw_case("label flip: one correct Search-R1 answer marked wrong (Wiki2)", "wiki2_test",
             "deep_research_search_r1", flip_right_to_wrong)
    raw_case("membership change: one question dropped from the Search-R1 run (Wiki2)", "wiki2_test",
             "deep_research_search_r1", drop_one)
    raw_case("score change: a correct ReAct prediction made unparseable (Wiki1)", "wiki1_test",
             "deep_research_react", unparse_correct)
    raw_case("score change: a wrong Search-o1 prediction set to ReAct's answer to the same question (Wiki2)", "wiki2_test",
             "deep_research_search_o1", change_prediction)
    raw_case("label flip: one SM50 flag of the closed-book run flipped (Ecommerce)", "ecommerce_test",
             "qwen-2.5-7b-instruct_no_retrieval", flip_soft_match)
    raw_case("input hash: one query string edited, hash check on (Wiki1)", "wiki1_test",
             "deep_research_search_o1", trailing_space, keep_hash_check=True)

    def sum_case(name, fn):
        s = copy.deepcopy(summary)
        fn(s)
        ck = evaluate(s, boots=boots, perms=perms, run_name=run_name)
        out.append({"name": name, "rejected": bool(ck.failed()), "caught_by": [c["name"] for c in ck.failed()][:3]})

    E = lambda s: s["splits"]["ecommerce_test"]  # noqa: E731
    W2 = lambda s: s["splits"]["wiki2_test"]  # noqa: E731

    def swap_agents(s):
        qb = E(s)["query_bootstrap"]
        qb["react"], qb["search_r1"] = qb["search_r1"], qb["react"]

    def bump(path, delta):
        def fn(s):
            node = s
            for p in path[:-1]:
                node = node[p]
            node[path[-1]] = node[path[-1]] + delta
        return fn

    def bump_ci(path, i, delta):
        def fn(s):
            node = s
            for p in path:
                node = node[p]
            node["ci95"][i] += delta
            node["ci95_by_seed"]["1"][i] += delta
        return fn

    sum_case("score change: pooled Ecommerce AUROC(b) point +0.001", bump(
        ["splits", "ecommerce_test", "query_bootstrap", "pooled", "auroc_b", "point"], 0.001))
    sum_case("score change: stratified Ecommerce excess lower bound +0.05", bump_ci(
        ["splits", "ecommerce_test", "query_bootstrap", "stratified", "excess_k"], 0, 0.05))
    sum_case("reorder: ReAct and Search-R1 bootstrap blocks swapped (Ecommerce)", swap_agents)
    sum_case("reorder: Wiki2 among-parsed ranking reversed",
             lambda s: W2(s)["agent_ranking_by_em"]["among_parsed"].reverse())
    sum_case("reorder: two Table 5 cells swapped (Wiki2)",
             lambda s: W2(s)["table5_cells"].__setitem__(slice(0, 2), W2(s)["table5_cells"][1::-1]))
    sum_case("label flip: one Table 5 truncation flag flipped (Ecommerce)",
             lambda s: E(s)["table5_cells"][1].__setitem__("truncation_matches", not E(s)["table5_cells"][1]["truncation_matches"]))
    sum_case("score change: one Table 5 count +1 (Wiki1)",
             lambda s: s["splits"]["wiki1_test"]["table5_cells"][3].__setitem__("count", s["splits"]["wiki1_test"]["table5_cells"][3]["count"] + 1))
    sum_case("membership change: distinct questions with a correct agent +1 (Ecommerce)", bump(
        ["splits", "ecommerce_test", "positives", "questions_with_a_correct_agent"], 1))
    sum_case("label flip: W1 outcome set to supported",
             lambda s: s["decisions"][8].__setitem__("outcome", "supported"))
    sum_case("score change: pooled Ecommerce permutation p set to 0.06",
             lambda s: E(s)["permutation_null"]["pooled"].__setitem__("p_one_sided", 0.06))
    sum_case("score change: ReAct Wiki2 parsed EM Clopper-Pearson upper bound +0.01",
             lambda s: W2(s)["parse_conditioned_em"]["deep_research_react"]["among_parsed"]["cp95"].__setitem__(1, W2(s)["parse_conditioned_em"]["deep_research_react"]["among_parsed"]["cp95"][1] + 0.01))
    sum_case("score change: Wiki2 parsed EM difference ReAct minus Search-o1 point +0.002", bump(
        ["splits", "wiki2_test", "query_bootstrap", "em_diff", "react_minus_search_o1", "parsed", "point"], 0.002))
    sum_case("score change: Table 5 rounding total over splits 61 to 60", bump(["table5_all_splits", "rounding_matches"], -1))
    sum_case("score change: tie to AMENDMENT-2 point gap set nonzero",
             lambda s: s["tie_to_a2"]["auroc_k"].__setitem__("point_gap", 0.001))
    sum_case("membership change: Search-o1 parsed count 1,020 to 1,021 (Wiki2)",
             lambda s: W2(s)["parse_conditioned_em"]["deep_research_search_o1"]["among_parsed"].__setitem__("n", 1021))
    sum_case("score change: pooled Ecommerce permutation null mean +0.02", bump(
        ["splits", "ecommerce_test", "permutation_null", "pooled", "null_mean"], 0.02))
    sum_case("run name changed", lambda s: s.__setitem__("run", "other"))

    with open(os.path.join(PKG, "results", "freeze-amendment-3.json")) as f:
        files = dict(json.load(f)["files"])
    files["scripts/run_amendment3.py"] = "0" * 64
    ck = evaluate(summary, seal_overrides={"results/freeze-amendment-3.json": files}, run_name=run_name)
    out.append({"name": "seal: recorded hash of scripts/run_amendment3.py changed", "rejected": bool(ck.failed()),
                "caught_by": [c["name"] for c in ck.failed()][:3]})
    with open(os.path.join(PKG, PRINTED)) as f:
        printed = json.load(f)["cells"]
    printed["wiki2_test"]["deep_research_react"]["em"] = 5.33
    ck = evaluate(summary, printed=printed, run_name=run_name)
    out.append({"name": "score change: printed Wiki2 ReAct EM cell 5.32 to 5.33", "rejected": bool(ck.failed()),
                "caught_by": [c["name"] for c in ck.failed()][:3]})
    return out


def main(run_name, out_path):
    t0 = time.time()
    out_abs = os.path.join(PKG, out_path) if not os.path.isabs(out_path) else out_path
    if os.path.exists(out_abs):
        raise SystemExit(f"{out_path} exists")
    spath = os.path.join(PKG, "results", "amendment", run_name, "summary.json")
    with open(spath, "rb") as f:
        sbytes = f.read()
    summary = json.loads(sbytes)
    boots, perms, recomputed = {}, {}, {}
    with open(os.path.join(PKG, PRINTED)) as f:
        printed = json.load(f)["cells"]
    for split in SPLITS:
        d, units = prepare(load_split(split))
        boots[split] = bootstrap(d, units)
        e = points(split, d, units, printed)
        perms[split] = permutation(units, {k: e["stats"][k]["auroc_k"] for k in
                                           ("pooled", "stratified", "react", "search_o1", "search_r1")})
        recomputed[split] = {"positives": e["positives"], "auroc": e["stats"]["pooled"],
                             "stratified": e["stats"]["stratified"], "table5_cell_counts": e["cell_counts"],
                             "parse_conditioned_em": {r: {k: e["pce"][r][k]["count"] for k in
                                                          ("overall", "among_parsed", "among_all_three_agents_parsed")}
                                                      | {"n_parsed": e["pce"][r]["among_parsed"]["n"]} for r in RUNS},
                             "ranking": e["ranking"],
                             "bootstrap_ci95_independent": {"/".join(p): v["ci95"] for p, v in boots[split].items()
                                                            if p[0] in ("pooled", "stratified", "em_diff")},
                             "permutation_independent": perms[split]}
    ck = evaluate(summary, boots=boots, perms=perms, run_name=run_name)
    corr = corruptions(summary, run_name, boots, perms)
    e_ec = recomputed["ecommerce_test"]
    rec = {
        "validator": "validate/validate_amendment3.py",
        "scope": f"AMENDMENT-3 run {run_name}: every point statistic, count and flag in its summary recomputed from the "
                 "released per-query files; intervals on an independent Philox stream; permutation null on its own cycles",
        "inputs": {os.path.relpath(spath, PKG): va.sha(sbytes)}
        | {f"{sp}/{run}": va.sha(b) for sp in SPLITS for run, b in load_split(sp).items()}
        | {p: va.sha(open(os.path.join(PKG, p), "rb").read()) for p in (DECISIONS, PRINTED, A2_SUMMARY)},
        "imports": "numpy, scipy, validate/validate_amendment.py (parser, bins, exact null); nothing from src/ or scripts/",
        "streams": {"bootstrap": f"Philox({BOOT_SEED}), {RESAMPLES} multinomial question resamples",
                    "permutation": f"Philox({PERM_SEED}), {PERMS} question-level within-bin cycles"},
        "tolerances": {"points": EXACT, "intervals": f"{BOOT_TOL} ({BOOT_TOL_FEW} under {FEW} positive units), or 1.5 times "
                       "the producer's spread over seeds 1 to 5 where larger", "permutation_mean": PERM_MEAN_TOL,
                       "permutation_quantiles": PERM_Q_TOL, "permutation_p": "same decision at 0.05; equal when no draw "
                       "reaches the observed value"},
        "passed": not ck.failed() and all(c["rejected"] for c in corr),
        "n_checks": len(ck.items),
        "n_failed": len(ck.failed()),
        "checks": ck.items,
        "corruption_tests": corr,
        "recomputed": {"primary_endpoint": {
            "name": "pooled Ecommerce AUROC(s) minus AUROC(b) (E1) and AUROC(k) minus AUROC(b) (E2)",
            "diff_s_minus_b": e_ec["auroc"]["diff_s_minus_b"], "diff_k_minus_b": e_ec["auroc"]["diff_k_minus_b"],
            "auroc_b": e_ec["auroc"]["auroc_b"], "auroc_k": e_ec["auroc"]["auroc_k"],
            "stratified_excess_k": e_ec["stratified"]["excess_k"]}, "splits": recomputed},
        "seconds": round(time.time() - t0, 1),
    }
    with open(out_abs, "x") as f:
        json.dump(rec, f, indent=1, default=float)
        f.write("\n")
    print(json.dumps({"passed": rec["passed"], "n_checks": rec["n_checks"], "n_failed": rec["n_failed"],
                      "corruptions_rejected": sum(c["rejected"] for c in corr), "corruptions": len(corr),
                      "seconds": rec["seconds"]}))
    for c in ck.failed()[:30]:
        print("FAIL", c["name"], c["detail"])
    for c in corr:
        if not c["rejected"]:
            print("NOT REJECTED", c["name"])
    return 0 if rec["passed"] else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
