"""Second implementation of the AMENDMENT-1 (Wiki2) and AMENDMENT-2 (Ecommerce) analyses.

Written from AMENDMENT-1.md, AMENDMENT-2.md, PROTOCOL.md and the released per-query files only; it imports
nothing from src/ or scripts/. For each run it checks input hashes and seals, the cohort, parse counts, the
per-query file (k, c, labels, bins, null probabilities, popularity, clusters), every point statistic in the
summary (exact null, excess AUROC, strata, within-value concordance, popularity, matched coverage, fallback
differences, decomposition, split-half coverage, re-scored EM and SM), the AMENDMENT-2 decisions, the
intervals by an independent bootstrap stream, and the permutation null by its own Monte Carlo cycles.
Then it plants corruptions and requires each to be rejected.

Usage: validate_amendment.py <wiki2-run> <ecommerce-run> <out.json>   (out.json must not exist)
"""
import copy
import hashlib
import json
import math
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(PKG, "private", "data", "trqa_results")
AGENTS = ["deep_research_react", "deep_research_search_o1", "deep_research_search_r1"]
CONTROLS = ["qwen-2.5-7b-instruct_no_retrieval", "qwen-2.5-7b-instruct_single_retrieval_e5"]
RUNS = AGENTS + CONTROLS
TARGET = "deep_research_search_o1"
SPLITS = {
    "wiki2_test": {"listing": "environment/inputs.sha256", "decisions": None,
                   "seals": ["results/freeze.json", "results/freeze-amendment-1.json"]},
    "ecommerce_test": {"listing": "environment/inputs-ecommerce.sha256", "decisions": "environment/amendment-2-decisions.json",
                       "seals": ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json"]},
}
MAIN_SUMMARY = "results/extension/main/summary.json"
RESAMPLES = 10000
CYCLES = 10000
CHUNK = 500
STREAM_SEED = 20261210
EXACT_TOL = 1e-9
BOOT_TOL = 0.01
BOOT_TOL_FEW = 0.03
FEW_POSITIVES = 30
NULL_TOL = 0.01
SM_KEYS = ["10.0", "20.0", "50.0", "90.0"]
MASKS = ["all", "target_parsed", "small_integer_0_to_100", "other_parsed"]
STRATA = ["small_integer_0_to_100", "other_parsed", "unparsed"]
SMALL = {"int_0", "int_1_9", "int_10_100"}
COVERAGES = ["k_ge_1", "k_eq_2", "c_ge_1", "c_eq_2", "fixed_5pct", "fixed_10pct", "fixed_25pct"]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def first_number(text):
    """Leftmost number: optional sign, digits with 3-digit comma groups, optional fraction (as validate_extension.py)."""
    if text is None:
        return None
    s = str(text).strip()
    n = len(s)
    for i in range(n):
        j = i
        if s[j] in "+-":
            j += 1
        start_digits = j
        while j < n and s[j].isdecimal():
            j += 1
        if j > start_digits:
            while j + 3 < n and s[j] == "," and all(ch.isdecimal() for ch in s[j + 1:j + 4]):
                j += 4
            if j + 1 < n and s[j] == "." and s[j + 1].isdecimal():
                j += 1
                while j < n and s[j].isdecimal():
                    j += 1
        elif j < n and s[j] == "." and j + 1 < n and s[j + 1].isdecimal():
            j += 1
            while j < n and s[j].isdecimal():
                j += 1
        else:
            continue
        try:
            return float(s[i:j].replace(",", ""))
        except ValueError:
            return None
    try:
        return float(s)
    except ValueError:
        return None


def canon(text):
    x = first_number(text)
    if x is None or math.isnan(x) or math.isinf(x):
        return None
    return round(x, 3)


def bin_of(v):
    if v is None:
        return "unparsed"
    if float(v).is_integer():
        if v < 0:
            return "int_negative"
        for hi, name in ((0, "int_0"), (9, "int_1_9"), (100, "int_10_100"), (999, "int_101_999"), (9999, "int_1000_9999")):
            if v <= hi:
                return name
        return "int_10000_plus"
    a = abs(v)
    return "frac_below_1" if a < 1 else ("frac_1_to_100" if a < 100 else "frac_100_plus")


def stratum_of(b):
    return "unparsed" if b == "unparsed" else ("small_integer_0_to_100" if b in SMALL else "other_parsed")


def cluster_of(qid):
    parts = qid.split("_")
    return "_".join(parts[:-1]) if len(parts) > 1 else qid


def raw_path(split, run):
    return os.path.join(DATA, split, f"generation_{run}", "evaluation_results_per_query_metrics.jsonl")


def load_raw(split):
    out = {}
    for run in RUNS:
        with open(raw_path(split, run), "rb") as f:
            out[run] = f.read()
    return out


def em_sm(pred, gold):
    p, g = canon(pred), canon(gold)
    if p is None or g is None:
        return False, {key: False for key in SM_KEYS}
    err = abs(p - g)
    return p == g, {key: (err <= float(key) / 100.0 * abs(g)) if g != 0 else err == 0 for key in SM_KEYS}


def build(raw):
    rows = {run: [json.loads(line) for line in b.decode("utf-8").splitlines() if line.strip()] for run, b in raw.items()}
    by = {run: {r["qid"]: r for r in rs} for run, rs in rows.items()}
    qids = sorted(set.intersection(*[set(d) for d in by.values()]))
    vals = {run: [canon(by[run][q]["prediction"]) for q in qids] for run in RUNS}
    codebook = {}
    for run in RUNS:
        for v in vals[run]:
            if v is not None and v not in codebook:
                codebook[v] = len(codebook)
    codes = {run: np.array([codebook[v] if v is not None else -1 for v in vals[run]], dtype=np.int64) for run in RUNS}
    stored_em = {run: np.array([by[run][q]["exact_match"] == 1.0 for q in qids]) for run in RUNS}
    own = {run: [em_sm(by[run][q]["prediction"], by[run][q]["gt_answer"]) for q in qids] for run in RUNS}
    own_em = {run: np.array([e for e, _ in own[run]]) for run in RUNS}
    sm_mismatch = {run: sum(1 for (e, sm), q in zip(own[run], qids)
                            if any(bool(sm[key]) != bool(by[run][q]["soft_matches"].get(key)) for key in SM_KEYS)) for run in RUNS}
    return {"rows": {run: len(rs) for run, rs in rows.items()}, "unique": {run: len(d) for run, d in by.items()},
            "qids": qids, "n": len(qids), "vals": vals, "codes": codes, "stored_em": stored_em, "own_em": own_em,
            "own_sm": {run: {key: int(sum(sm[key] for _, sm in own[run])) for key in SM_KEYS} for run in RUNS},
            "sm_mismatch": sm_mismatch, "gold": [canon(by[TARGET][q]["gt_answer"]) for q in qids]}


def make_unit(d, target):
    n = d["n"]
    t = d["codes"][target]
    parsed = t >= 0
    peers = [d["codes"][a] for a in AGENTS if a != target]
    ctrl = [d["codes"][c] for c in CONTROLS]
    k = sum(((p == t) & parsed).astype(int) for p in peers)
    c = sum(((q == t) & parsed).astype(int) for q in ctrl)

    def popularity(others):
        counts = {}
        for o in others:
            for v in o[o >= 0]:
                counts[int(v)] = counts.get(int(v), 0) + 1
        own_hits = sum(((o == t) & parsed).astype(int) for o in others)
        tot = np.array([counts.get(int(v), 0) if v >= 0 else 0 for v in t])
        return np.where(parsed, (tot - own_hits) / (len(others) * (n - 1)), 0.0)

    bins = np.array([bin_of(v) for v in d["vals"][target]])
    return {"target": target, "t": t, "peers": peers, "ctrl": ctrl, "k": k, "c": c, "y": d["stored_em"][target].copy(),
            "bins": bins, "strata": np.array([stratum_of(b) for b in bins]), "pop": popularity(peers), "pop_c": popularity(ctrl)}


def null_dists(Wq, u, key):
    """Leave-one-out within-bin null: P(k_null = m) for each unit under query weights Wq (r x n)."""
    r, n = Wq.shape
    out = np.zeros((r, n, 3))
    out[:, :, 0] = 1.0
    for b in np.unique(u["bins"]):
        idx = np.where(u["bins"] == b)[0]
        if b == "unparsed" or len(idx) < 2:
            continue
        t = u["t"][idx]
        K = sum((o[idx][None, :] == t[:, None]).astype(int) for o in u[key])
        off = ~np.eye(len(idx), dtype=bool)
        Wb = Wq[:, idx]
        den = Wb.sum(axis=1, keepdims=True) - Wb
        ok = den > 0
        safe = np.where(ok, den, 1.0)
        p1 = np.where(ok, (Wb @ ((K == 1) & off).T.astype(float)) / safe, 0.0)
        p2 = np.where(ok, (Wb @ ((K == 2) & off).T.astype(float)) / safe, 0.0)
        out[:, idx, 1], out[:, idx, 2], out[:, idx, 0] = p1, p2, 1.0 - p1 - p2
    return out


def auroc_levels(A, B):
    num = A[:, 1] * B[:, 0] + A[:, 2] * (B[:, 0] + B[:, 1]) + 0.5 * (A * B).sum(axis=1)
    den = A.sum(axis=1) * B.sum(axis=1)
    return np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)


def auroc_dist(W, y, P):
    if P.ndim == 2:
        return auroc_levels(W[:, y] @ P[y], W[:, ~y] @ P[~y])
    return auroc_levels(np.einsum("rn,rnl->rl", W[:, y], P[:, y]), np.einsum("rn,rnl->rl", W[:, ~y], P[:, ~y]))


def auroc_cont(W, y, s):
    levels, inv = np.unique(s, return_inverse=True)
    M = np.zeros((len(s), len(levels)))
    M[np.arange(len(s)), inv] = 1.0
    A, B = W[:, y] @ M[y], W[:, ~y] @ M[~y]
    num = (A * (np.cumsum(B, axis=1) - B)).sum(axis=1) + 0.5 * (A * B).sum(axis=1)
    den = A.sum(axis=1) * B.sum(axis=1)
    return np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)


def within_value(W, y, s, t):
    parsed = t >= 0
    vals = sorted(set(t[y & parsed].tolist()) & set(t[~y & parsed].tolist()))
    if not vals:
        return np.full(W.shape[0], np.nan)
    index = {v: i for i, v in enumerate(vals)}
    sel = parsed & np.isin(t, vals)
    cols = np.array([index[int(v)] for v in t[sel]]) * 3 + s[sel]
    M = np.zeros((int(sel.sum()), 3 * len(vals)))
    M[np.arange(int(sel.sum())), cols] = 1.0
    Ws, ys = W[:, sel], y[sel]
    A = (Ws[:, ys] @ M[ys]).reshape(W.shape[0], len(vals), 3)
    B = (Ws[:, ~ys] @ M[~ys]).reshape(W.shape[0], len(vals), 3)
    num = (A[:, :, 1] * B[:, :, 0] + A[:, :, 2] * (B[:, :, 0] + B[:, :, 1]) + 0.5 * (A * B).sum(axis=2)).sum(axis=1)
    den = (A.sum(axis=2) * B.sum(axis=2)).sum(axis=1)
    return np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)


def topm(W, y, s, f):
    m = f * W.sum(axis=1)
    rem, got = m.copy(), np.zeros(W.shape[0])
    for level in (2, 1, 0):
        T, C = W @ (s == level).astype(float), W @ ((s == level) & y).astype(float)
        take = np.minimum(T, np.maximum(rem, 0.0))
        got += np.where(T > 0, take / np.where(T > 0, T, 1.0) * C, 0.0)
        rem -= take
    return np.where(m > 0, got / np.where(m > 0, m, 1.0), np.nan)


def fallback(W, y, s):
    a, b = (s >= 1), (s == 0)
    na, nb = W @ a.astype(float), W @ b.astype(float)
    acc_a = np.where(na > 0, (W @ (a & y).astype(float)) / np.where(na > 0, na, 1.0), np.nan)
    acc_b = np.where(nb > 0, (W @ (b & y).astype(float)) / np.where(nb > 0, nb, 1.0), np.nan)
    return acc_a - acc_b


def masks_of(strata):
    return {"all": np.ones(len(strata), dtype=bool), "target_parsed": strata != "unparsed",
            "small_integer_0_to_100": strata == "small_integer_0_to_100", "other_parsed": strata == "other_parsed"}


def coverage_points(k, c):
    return {"k_ge_1": float(np.mean(k >= 1)), "k_eq_2": float(np.mean(k == 2)), "c_ge_1": float(np.mean(c >= 1)),
            "c_eq_2": float(np.mean(c == 2)), "fixed_5pct": 0.05, "fixed_10pct": 0.1, "fixed_25pct": 0.25}


def block_stats(Wq, units, covs):
    W = np.concatenate([Wq] * len(units), axis=1)
    cat = {key: np.concatenate([u[key] for u in units]) for key in ("y", "k", "c", "t", "strata", "pop", "pop_c")}
    y, k, c = cat["y"], cat["k"], cat["c"]
    Pk = np.concatenate([null_dists(Wq, u, "peers") for u in units], axis=1)
    Pc = np.concatenate([null_dists(Wq, u, "ctrl") for u in units], axis=1)
    hk, hc = np.eye(3)[k], np.eye(3)[c]
    out = {}
    for name, m in masks_of(cat["strata"]).items():
        Wm, ym = W[:, m], y[m]
        ak, ac = auroc_dist(Wm, ym, hk[m]), auroc_dist(Wm, ym, hc[m])
        nk, nc = auroc_dist(Wm, ym, Pk[:, m]), auroc_dist(Wm, ym, Pc[:, m])
        vk, vc = within_value(Wm, ym, k[m], cat["t"][m]), within_value(Wm, ym, c[m], cat["t"][m])
        pp, pc = auroc_cont(Wm, ym, cat["pop"][m]), auroc_cont(Wm, ym, cat["pop_c"][m])
        out.update({f"{name}/auroc_k": ak, f"{name}/auroc_c": ac, f"{name}/diff_k_minus_c": ak - ac,
                    f"{name}/null_auroc_k": nk, f"{name}/null_auroc_c": nc, f"{name}/excess_k": ak - nk,
                    f"{name}/excess_c": ac - nc, f"{name}/excess_k_minus_excess_c": (ak - nk) - (ac - nc),
                    f"{name}/within_value_k": vk, f"{name}/within_value_c": vc, f"{name}/within_value_k_minus_c": vk - vc,
                    f"{name}/auroc_popularity_peers": pp, f"{name}/auroc_popularity_control": pc,
                    f"{name}/diff_k_minus_popularity_peers": ak - pp})
    for name, f in covs.items():
        ck, cc = topm(W, y, k, f), topm(W, y, c, f)
        out.update({f"coverage/{name}/accuracy_k": ck, f"coverage/{name}/accuracy_c": cc, f"coverage/{name}/k_minus_c": ck - cc})
    out["rule_k_ge_1/accuracy_answered_minus_abstained"] = fallback(W, y, k)
    out["rule_c_ge_1/accuracy_answered_minus_abstained"] = fallback(W, y, c)
    return out


def bootstrap(units, covs, n, weights, R=RESAMPLES):
    acc = {}
    done = 0
    while done < R:
        r = min(CHUNK, R - done)
        for key, arr in block_stats(weights(r), units, covs).items():
            acc.setdefault(key, []).append(arr)
        done += r
    out = {}
    for key, parts in acc.items():
        arr = np.concatenate(parts)
        ok = np.sort(arr[~np.isnan(arr)])
        out[key] = {"ci95": [float(np.percentile(ok, 2.5)), float(np.percentile(ok, 97.5))] if len(ok) else [None, None],
                    "mc_band": [quantile_band(ok, 0.025), quantile_band(ok, 0.975)] if len(ok) else [None, None],
                    "nan": int(np.isnan(arr).sum())}
    return out


def quantile_band(sorted_vals, q):
    """Width of the 95% order-statistic interval for the q-quantile: the Monte Carlo uncertainty of one stream's bound."""
    m = len(sorted_vals)
    half = 1.96 * math.sqrt(m * q * (1 - q))
    lo, hi = max(int(math.floor(m * q - half)), 0), min(int(math.ceil(m * q + half)), m - 1)
    return float(sorted_vals[hi] - sorted_vals[lo])


def cycle_null(u, key, R, rng):
    n = len(u["y"])
    res = {name: [] for name in MASKS}
    masks = masks_of(u["strata"])
    done = 0
    while done < R:
        r = min(2000, R - done)
        kn = np.zeros((r, n), dtype=np.int64)
        for b in np.unique(u["bins"]):
            idx = np.where(u["bins"] == b)[0]
            if b == "unparsed" or len(idx) < 2:
                continue
            order = np.argsort(rng.random((r, len(idx))), axis=1)
            nxt = np.empty_like(order)
            np.put_along_axis(nxt, order, np.roll(order, -1, axis=1), axis=1)
            t = u["t"][idx]
            for o in u[key]:
                kn[:, idx] += (o[idx][nxt] == t[None, :]).astype(np.int64)
        for name, m in masks.items():
            y = u["y"][m]
            km = kn[:, m]
            A = np.stack([((km == a) & y).sum(axis=1) for a in range(3)], axis=1).astype(float)
            B = np.stack([((km == a) & ~y).sum(axis=1) for a in range(3)], axis=1).astype(float)
            res[name].append(auroc_levels(A, B))
        done += r
    return {name: np.concatenate(v) for name, v in res.items()}


def get(tree, pointer):
    node = tree
    for part in pointer.strip("/").split("/"):
        node = node[part]
    return node


def same(a, b, tol=EXACT_TOL):
    if a is None or b is None or (isinstance(a, float) and math.isnan(a)) or (isinstance(b, float) and math.isnan(b)):
        return (a is None or (isinstance(a, float) and math.isnan(a))) and (b is None or (isinstance(b, float) and math.isnan(b)))
    return abs(float(a) - float(b)) <= tol


def decide(est, lo, hi, null, tie, floor_ok):
    if not floor_ok:
        return "inconclusive (floor not met)"
    if any(v is None or (isinstance(v, float) and math.isnan(v)) for v in (est, lo, hi)):
        return "inconclusive (undefined)"
    if lo > null:
        return "supported"
    if hi < null:
        return "refuted"
    if lo >= null - tie and hi <= null + tie:
        return "tie"
    return "inconclusive"


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": detail})

    def failed(self):
        return [c for c in self.items if not c["ok"]]


def file_hashes(split, raw):
    listing = os.path.join(PKG, SPLITS[split]["listing"])
    want = {}
    with open(listing) as f:
        for line in f:
            if line.strip():
                h, rel = line.split(None, 1)
                want[rel.strip()] = h
    got = {f"{split}/generation_{run}/evaluation_results_per_query_metrics.jsonl": sha(b) for run, b in raw.items()}
    return {rel: (want.get(rel), h) for rel, h in got.items()}


def seal_hashes(split, overrides=None):
    out = {}
    for seal in SPLITS[split]["seals"]:
        with open(os.path.join(PKG, seal)) as f:
            files = json.load(f)["files"]
        for rel, h in files.items():
            if overrides and rel in overrides:
                b = overrides[rel]
            else:
                with open(os.path.join(PKG, rel), "rb") as f:
                    b = f.read()
            out[f"{seal}:{rel}"] = (h, sha(b))
    return out


def points_for(d):
    units = {a: make_unit(d, a) for a in AGENTS}
    tu = units[TARGET]
    n = d["n"]
    one = np.ones((1, n))
    covs_t = coverage_points(tu["k"], tu["c"])
    pooled = [units[a] for a in AGENTS]
    covs_p = coverage_points(np.concatenate([u["k"] for u in pooled]), np.concatenate([u["c"] for u in pooled]))
    pts = {"search_o1": {key: float(v[0]) for key, v in block_stats(one, [tu], covs_t).items()},
           "pooled_targets": {key: float(v[0]) for key, v in block_stats(one, pooled, covs_p).items()}}
    return units, covs_t, covs_p, pts


def per_query_expected(d, tu):
    p = null_dists(np.ones((1, d["n"])), tu, "peers")[0]
    return [{"qid": q, "k": int(tu["k"][i]), "c": int(tu["c"][i]), "correct": bool(tu["y"][i]), "bin": str(tu["bins"][i]),
             "null_p_k_ge_1": float(1 - p[i, 0]), "popularity": float(tu["pop"][i]), "cluster": cluster_of(q)}
            for i, q in enumerate(d["qids"])]


def descriptives(d, tu):
    y, k, c, st = tu["y"], tu["k"], tu["c"], tu["strata"]
    blocks, total = {}, int(y.sum() * (~y).sum())
    recomposed = 0.0
    for a in STRATA:
        for b in STRATA:
            pos, neg = y & (st == a), ~y & (st == b)
            pairs = int(pos.sum() * neg.sum())
            if pairs == 0:
                continue
            kp, kn = k[pos][:, None], k[neg][None, :]
            conc = float(((kp > kn).sum() + 0.5 * (kp == kn).sum()) / pairs)
            blocks[f"correct_{a}__wrong_{b}"] = {"pairs": pairs, "share_of_pairs": pairs / total, "concordance": conc}
            recomposed += pairs / total * conc
    half = np.array([int(hashlib.sha256(q.encode()).hexdigest(), 16) % 2 for q in d["qids"]])
    split = {}
    for h in (0, 1):
        for thr in (1, 2):
            m = half == h
            ans = int((k[m] >= thr).sum())
            split[f"half_{h}_threshold_{thr}"] = {"n": int(m.sum()), "answered": ans, "coverage": ans / int(m.sum()),
                                                  "eligible_coverage_10pct": ans / int(m.sum()) >= 0.10}
    parsed = tu["t"] >= 0
    sizes = {name: {"n": int(m.sum()), "correct": int(y[m].sum())} for name, m in masks_of(st).items()}
    by_value = {}
    for v, yy in zip(d["vals"][TARGET], y):
        if v is not None:
            e = by_value.setdefault(v, [0, 0])
            e[0 if yy else 1] += 1
    gold_small = sum(1 for g in d["gold"] if g is not None and float(g).is_integer() and 0 <= g <= 100)
    return {"decomposition": {"total_pairs": total, "recomposed_auroc": recomposed, "blocks": blocks},
            "split_half_coverage": split,
            "zero_agreement": {"k_eq_0_with_target_parsed": int(((k == 0) & parsed).sum()),
                               "c_eq_0_with_target_parsed": int(((c == 0) & parsed).sum())},
            "strata_sizes": sizes, "by_value": by_value, "gold_small": gold_small}


def check_run(split, run, summary, pq_rows, d, ctx, hashes, seals, ck):
    """Every check that does not need resampling, plus the stored independent intervals in ctx."""
    tag = f"{split}:{run}"
    units, covs_t, covs_p, pts = ctx["points"]
    tu = units[TARGET]
    bad = [rel for rel, (want, got) in hashes.items() if want != got]
    ck.add(f"{tag}: five input files match the sealed hash listing", not bad, "; ".join(bad) or "5 of 5 equal")
    bad = [k for k, (want, got) in seals.items() if want != got]
    ck.add(f"{tag}: seals {', '.join(SPLITS[split]['seals'])} intact", not bad, "; ".join(bad) or f"{len(seals)} files equal")
    ck.add(f"{tag}: no duplicate query ids in any raw file", all(d["rows"][r] == d["unique"][r] for r in RUNS),
           json.dumps({r: [d["rows"][r], d["unique"][r]] for r in RUNS}))
    meta = {"run": run, "split": split, "n": d["n"], "cohort_rule": "query ids present in all five runs",
            "resamples": 10000, "seeds": [1, 2, 3, 4, 5], "permutations": 10000}
    for key, want in meta.items():
        ck.add(f"{tag}: summary {key} = {want}", summary.get(key) == want, f"summary {summary.get(key)!r}")
    for r in RUNS:
        parsed = int((d["codes"][r] >= 0).sum())
        got = summary["parse_rates"][r]
        ck.add(f"{tag}: parse count {r}", got["parsed"] == parsed and got["n"] == d["n"] and same(got["rate"], parsed / d["n"]),
               f"recomputed {parsed} of {d['n']}, summary {got['parsed']} of {got['n']}")
    for r in RUNS:
        mism = int((d["own_em"][r] != d["stored_em"][r]).sum())
        ck.add(f"{tag}: own EM equals stored exact_match ({r})", mism == 0, f"{mism} mismatches")
    clusters = [cluster_of(q) for q in d["qids"]]
    sizes = np.unique(np.unique(clusters, return_counts=True)[1], return_counts=True)
    counts = np.unique(clusters, return_counts=True)[1]
    cl_want = {"rule": "query id without its last underscore segment", "clusters": int(len(counts)), "largest": int(counts.max()),
               "size_counts": {str(int(s)): int(nn) for s, nn in zip(*sizes)},
               "applied": bool(len(counts) >= 100 and counts.max() <= 0.10 * d["n"])}
    ck.add(f"{tag}: cluster counts and the 100-cluster, 10% guard", summary["clusters"] == cl_want, json.dumps(cl_want))

    want_rows = ctx["per_query"]
    ck.add(f"{tag}: per-query file has one row per cohort query, sorted by id", [r.get("qid") for r in pq_rows] == d["qids"],
           f"{len(pq_rows)} rows, cohort {d['n']}")
    bad = []
    for w, g in zip(want_rows, pq_rows):
        for key in ("qid", "k", "c", "correct", "bin", "cluster"):
            if g.get(key) != w[key]:
                bad.append(f"{w['qid']}:{key}")
        for key in ("null_p_k_ge_1", "popularity"):
            if not same(g.get(key), w[key]):
                bad.append(f"{w['qid']}:{key}")
    ck.add(f"{tag}: per-query k, c, label, bin, exact null P(k_null >= 1), popularity and cluster recomputed", not bad,
           f"{len(bad)} differing fields" + (f", first {bad[:3]}" if bad else ""))

    for block, units_n, covs in (("search_o1", 1, covs_t), ("pooled_targets", 3, covs_p)):
        sb = summary[block]
        y = tu["y"] if block == "search_o1" else np.concatenate([units[a]["y"] for a in AGENTS])
        ck.add(f"{tag}: {block} positives and units", sb["positives"] == int(y.sum()) and sb["units"] == d["n"] * units_n,
               f"recomputed {int(y.sum())} of {d['n'] * units_n}")
        ck.add(f"{tag}: {block} coverage points", all(same(sb["coverage_points"][key], covs[key]) for key in COVERAGES),
               json.dumps(covs))
        bad, n_cmp = [], 0
        for key, v in pts[block].items():
            leaf = get(sb["query_bootstrap"], key)
            n_cmp += 1
            if not same(leaf.get("point"), v):
                bad.append(f"{key}: summary {leaf.get('point')}, recomputed {v}")
        ck.add(f"{tag}: {block} {n_cmp} point statistics recomputed exactly (tolerance {EXACT_TOL})", not bad,
               "; ".join(bad[:4]) or f"{n_cmp} of {n_cmp} equal")
        for boot in ("query_bootstrap", "cluster_bootstrap"):
            if boot not in sb:
                continue
            bad = []
            for key in pts[block]:
                leaf = get(sb[boot], key)
                by_seed = leaf.get("ci95_by_seed", {})
                lows = [v[0] for v in by_seed.values() if v[0] is not None]
                highs = [v[1] for v in by_seed.values() if v[1] is not None]
                okk = leaf.get("ci95") == by_seed.get("1") and sorted(by_seed) == ["1", "2", "3", "4", "5"]
                if lows:
                    okk = okk and same(leaf.get("lower_min_over_seeds"), min(lows)) and same(leaf.get("upper_max_over_seeds"), max(highs))
                if boot == "cluster_bootstrap":
                    okk = okk and same(leaf.get("point"), get(sb["query_bootstrap"], key).get("point"))
                if not okk:
                    bad.append(key)
            ck.add(f"{tag}: {block} {boot}: seed-1 interval, seed extremes and points consistent", not bad, "; ".join(bad[:4]))
        for boot, mine in ctx["boot"].get(block, {}).items():
            bad, worst = [], 0.0
            for key, iv in mine.items():
                leaf = get(sb[boot], key)
                lo, hi = leaf.get("ci95", [None, None])
                if iv["ci95"][0] is None or lo is None:
                    if (iv["ci95"][0] is None) != (lo is None):
                        bad.append(f"{key}: defined in one implementation only")
                    continue
                mask = key.split("/")[0]
                pos = ctx["mask_positives"][block].get(mask, ctx["mask_positives"][block]["all"])
                base = BOOT_TOL if pos >= FEW_POSITIVES else BOOT_TOL_FEW
                gap_lo, gap_hi = abs(lo - iv["ci95"][0]), abs(hi - iv["ci95"][1])
                worst = max(worst, max(gap_lo, gap_hi) if pos >= FEW_POSITIVES else 0.0)
                if gap_lo > max(base, iv["mc_band"][0]) or gap_hi > max(base, iv["mc_band"][1]):
                    bad.append(f"{key}: summary [{lo:.4f}, {hi:.4f}], independent [{iv['ci95'][0]:.4f}, {iv['ci95'][1]:.4f}]")
            ck.add(f"{tag}: {block} {boot} intervals within {BOOT_TOL} (masks with {FEW_POSITIVES}+ positives) or {BOOT_TOL_FEW} "
                   f"(fewer) of an independent Philox stream, or within the stream's own order-statistic band where wider", not bad,
                   "; ".join(bad[:4]) or f"{len(mine)} intervals, largest gap at {FEW_POSITIVES}+ positives {worst:.4f}")

    perm = summary["search_o1"]["permutation_null"]
    bad = []
    for score in ("k", "c"):
        for name in MASKS:
            g = perm[score][name]
            obs = pts["search_o1"][f"{name}/auroc_{score}"]
            arr = ctx["cycles"][score][name]
            ok_arr = arr[~np.isnan(arr)]
            if not same(g["observed"], obs):
                bad.append(f"{score}/{name}: observed")
            if math.isnan(obs) or not len(ok_arr):
                continue
            mc_mean = float(ok_arr.mean())
            exact = pts["search_o1"][f"{name}/null_auroc_{score}"]
            pos = ctx["mask_positives"]["search_o1"][name]
            tol = NULL_TOL if pos >= FEW_POSITIVES else BOOT_TOL_FEW
            p_mine = float((1 + np.sum(ok_arr >= obs - 1e-12)) / (1 + len(ok_arr)))
            p_tol = max(0.01, 3 * math.sqrt(max(p_mine * (1 - p_mine), 1e-4) / len(ok_arr)))
            pct = [float(np.percentile(ok_arr, 2.5)), float(np.percentile(ok_arr, 97.5))]
            if abs(g["null_mean"] - mc_mean) > tol or abs(exact - mc_mean) > tol:
                bad.append(f"{score}/{name}: null mean summary {g['null_mean']:.4f}, own cycles {mc_mean:.4f}, exact {exact:.4f}")
            if max(abs(a - b) for a, b in zip(g["null_2_5_97_5"], pct)) > (BOOT_TOL_FEW if pos < FEW_POSITIVES else 2 * NULL_TOL):
                bad.append(f"{score}/{name}: null percentiles summary {g['null_2_5_97_5']}, own {pct}")
            if g["p_one_sided"] is not None and abs(g["p_one_sided"] - p_mine) > p_tol:
                bad.append(f"{score}/{name}: p summary {g['p_one_sided']:.5f}, own {p_mine:.5f}")
            if not same(g["excess_over_null_mean"], g["observed"] - g["null_mean"]):
                bad.append(f"{score}/{name}: excess identity")
    ck.add(f"{tag}: permutation null (observed exact; null mean, percentiles and p by {CYCLES} own cycles; exact null within "
           f"{NULL_TOL} of the cycle mean)", not bad, "; ".join(bad[:4]))

    desc, sd = ctx["desc"], summary["search_o1"]["descriptives"]
    dec = sd["pooled_auroc_k_decomposition"]
    blocks_ok = dec["total_pairs"] == desc["decomposition"]["total_pairs"] and same(dec["recomposed_auroc"], desc["decomposition"]["recomposed_auroc"])
    blocks_ok = blocks_ok and same(dec["recomposed_auroc"], pts["search_o1"]["all/auroc_k"])
    for name, b in dec["blocks"].items():
        w = desc["decomposition"]["blocks"].get(name)
        if b.get("pairs", 0) == 0 and w is None:
            continue
        blocks_ok = blocks_ok and w is not None and b["pairs"] == w["pairs"] and same(b["share_of_pairs"], w["share_of_pairs"]) \
            and same(b.get("concordance"), w["concordance"])
    blocks_ok = blocks_ok and all(name in dec["blocks"] for name in desc["decomposition"]["blocks"])
    ck.add(f"{tag}: AUROC decomposition blocks, shares, concordances and recomposition", blocks_ok,
           f"{len(desc['decomposition']['blocks'])} non-empty blocks, total pairs {desc['decomposition']['total_pairs']}")
    sh = sd["split_half_coverage"]
    ok = all(sh[key]["n"] == w["n"] and sh[key]["answered"] == w["answered"] and same(sh[key]["coverage"], w["coverage"])
             and sh[key]["eligible_coverage_10pct"] == w["eligible_coverage_10pct"] for key, w in desc["split_half_coverage"].items())
    ck.add(f"{tag}: split-half coverage by sha256(query id) mod 2", ok, json.dumps({key: w["answered"] for key, w in desc["split_half_coverage"].items()}))
    ck.add(f"{tag}: zero agreement among parsed target answers", sd["zero_agreement_with_target_parsed"] == desc["zero_agreement"],
           json.dumps(desc["zero_agreement"]))
    ck.add(f"{tag}: strata sizes and correct counts", sd["strata_sizes"] == desc["strata_sizes"], json.dumps(desc["strata_sizes"]))
    ck.add(f"{tag}: gold answers that are integers 0 to 100", summary["search_o1"]["gold_small_integer_0_to_100"] == desc["gold_small"],
           f"recomputed {desc['gold_small']}")
    top = summary["search_o1"]["most_common_target_answers"]
    bv = desc["by_value"]
    listed = {float(e["value"]) for e in top}
    ok = len(top) == min(12, len(bv)) and all(bv.get(float(e["value"])) == [e["correct"], e["wrong"]] for e in top)
    totals = [e["correct"] + e["wrong"] for e in top]
    rest = [sum(v) for val, v in bv.items() if val not in listed]
    ok = ok and totals == sorted(totals, reverse=True) and (not rest or min(totals) >= max(rest))
    ck.add(f"{tag}: 12 most common target answers and their correct and wrong counts", ok, f"top totals {totals[:5]}")

    if split == "wiki2_test":
        with open(os.path.join(PKG, MAIN_SUMMARY)) as f:
            main = json.load(f)
        qa = summary["search_o1"]["query_bootstrap"]["all"]
        ok = qa["auroc_k"]["ci95"] == main["auroc_agreement_ci95"] and qa["diff_k_minus_c"]["ci95"] == main["auroc_diff_ci95"] \
            and same(main["auroc_agreement"], pts["search_o1"]["all/auroc_k"]) and same(main["auroc_diff"], pts["search_o1"]["all/diff_k_minus_c"])
        gaps = summary["consistency"].get("sealed_main_interval_reproduced", {})
        ok = ok and all(v == 0.0 for v in gaps.values()) and len(gaps) == 3
        ck.add(f"{tag}: seed-1 intervals equal the sealed main run's (results/extension/main/summary.json)", ok,
               f"AUROC(k) {main['auroc_agreement_ci95']}, difference {main['auroc_diff_ci95']}")
    ck.add(f"{tag}: k and c consistency flags", summary["consistency"].get("k_equals_sealed_scorer") is True
           and summary["consistency"].get("c_equals_sealed_scorer") is True, json.dumps({k: v for k, v in summary["consistency"].items() if k.endswith("scorer")}))

    if "rescore" in summary or split == "ecommerce_test":
        bad = []
        for r in RUNS:
            g = summary.get("rescore", {}).get(r, {})
            em = int(d["own_em"][r].sum())
            want = {"em_count": em, "n": d["n"], "em_pct": round(100 * em / d["n"], 2),
                    "sm_pct": {key: round(100 * d["own_sm"][r][key] / d["n"], 2) for key in SM_KEYS},
                    "em_record_mismatches": int((d["own_em"][r] != d["stored_em"][r]).sum()), "sm_record_mismatches": d["sm_mismatch"][r]}
            if g != want:
                bad.append(f"{r}: summary {g}, recomputed {want}")
        ck.add(f"{tag}: EM and SM re-scored for all five runs (counts, percentages, record mismatches)", not bad, "; ".join(bad[:2]))

    rules_path = SPLITS[split]["decisions"]
    if rules_path:
        with open(os.path.join(PKG, rules_path)) as f:
            rules = json.load(f)["decisions"]
        got = summary.get("decisions", [])
        ck.add(f"{tag}: one decision per sealed rule, same names and order", [g.get("name") for g in got] == [r["name"] for r in rules],
               f"{len(got)} decisions, {len(rules)} rules")
        for rule, g in zip(rules, got):
            est, iv = get(summary, rule["estimate"]), get(summary, rule["interval"])
            floor_ok = all(get(summary, fl["pointer"]) >= fl["min"] for fl in rule.get("floors", []))
            own_rule = decide(est, iv[0], iv[1], rule["null_value"], rule["tie_margin"], floor_ok)
            ok = same(g.get("estimate"), est) and g.get("interval") == iv and g.get("outcome") == own_rule \
                and [fl.get("value") for fl in g.get("floors", [])] == [get(summary, fl["pointer"]) for fl in rule.get("floors", [])]
            ck.add(f"{tag}: decision '{rule['name'][:40]}' follows the sealed rule on the run's own numbers", ok,
                   f"recorded {g.get('outcome')}, rule gives {own_rule}")
            leaf_path = rule["interval"].rsplit("/", 1)[0]
            leaf = get(summary, leaf_path)
            seed_outcomes = {decide(est, v[0], v[1], rule["null_value"], rule["tie_margin"], floor_ok) for v in leaf["ci95_by_seed"].values()}
            block, _, key = rule["interval"].strip("/").partition("/query_bootstrap/")
            key = key.rsplit("/", 1)[0]
            mine = ctx["boot"][block]["query_bootstrap"][key]["ci95"]
            mine_point = pts[block][key]
            own = decide(mine_point, mine[0], mine[1], rule["null_value"], rule["tie_margin"], floor_ok)
            stable = len(seed_outcomes) == 1
            ck.add(f"{tag}: decision '{rule['name'][:40]}' on the independent stream" + ("" if stable else " (seed-sensitive, reported only)"),
                   (own == g.get("outcome")) if stable else True,
                   f"independent {own} on [{mine[0]:.4f}, {mine[1]:.4f}]; run seeds 1 to 5 give {sorted(seed_outcomes)}")


def prepare(split, run):
    raw = load_raw(split)
    d = build(raw)
    with open(os.path.join(PKG, "results", "amendment", run, "summary.json"), "rb") as f:
        summary_bytes = f.read()
    with open(os.path.join(PKG, "private", "runs", run, "per_query.jsonl"), "rb") as f:
        pq_bytes = f.read()
    units, covs_t, covs_p, pts = points_for(d)
    tu = units[TARGET]
    ctx = {"points": (units, covs_t, covs_p, pts), "per_query": per_query_expected(d, tu), "desc": descriptives(d, tu)}
    ctx["mask_positives"] = {
        "search_o1": {name: int(tu["y"][m].sum()) for name, m in masks_of(tu["strata"]).items()},
        "pooled_targets": {name: int(np.concatenate([units[a]["y"] for a in AGENTS])[m].sum())
                           for name, m in masks_of(np.concatenate([units[a]["strata"] for a in AGENTS])).items()}}
    return raw, d, summary_bytes, pq_bytes, ctx


def resample(split, d, ctx):
    units, covs_t, covs_p, _ = ctx["points"]
    n = d["n"]
    offset = 0 if split == "wiki2_test" else 100
    clusters = [cluster_of(q) for q in d["qids"]]
    labels, cidx = np.unique(clusters, return_inverse=True)
    out = {}
    for j, (block, us, covs) in enumerate((("search_o1", [units[TARGET]], covs_t), ("pooled_targets", [units[a] for a in AGENTS], covs_p))):
        rng = np.random.Generator(np.random.Philox(STREAM_SEED + offset + j))
        out[block] = {"query_bootstrap": bootstrap(us, covs, n, lambda r: rng.multinomial(n, np.full(n, 1.0 / n), size=r).astype(float))}
        if len(labels) >= 100 and np.bincount(cidx).max() <= 0.10 * n and len(labels) < n:
            rc = np.random.Generator(np.random.Philox(STREAM_SEED + offset + 10 + j))
            nc = len(labels)
            out[block]["cluster_bootstrap"] = bootstrap(us, covs, n, lambda r: rc.multinomial(nc, np.full(nc, 1.0 / nc), size=r)[:, cidx].astype(float))
    rng = np.random.Generator(np.random.Philox(STREAM_SEED + offset + 50))
    tu = units[TARGET]
    ctx["cycles"] = {"k": cycle_null(tu, "peers", CYCLES, rng), "c": cycle_null(tu, "ctrl", CYCLES, rng)}
    ctx["boot"] = out


def run_checks(split, run, raw, summary_bytes, pq_bytes, ctx, seal_override=None, recompute=False, hash_check=True):
    ck = Checks()
    d = build(raw)
    if recompute:
        units, covs_t, covs_p, pts = points_for(d)
        ctx = dict(ctx, points=(units, covs_t, covs_p, pts), per_query=per_query_expected(d, units[TARGET]),
                   desc=descriptives(d, units[TARGET]))
    try:
        summary = json.loads(summary_bytes)
        pq_rows = [json.loads(line) for line in pq_bytes.decode().splitlines() if line.strip()]
        hashes = file_hashes(split, raw) if hash_check else {}
        check_run(split, run, summary, pq_rows, d, ctx, hashes, seal_hashes(split, seal_override), ck)
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        ck.add(f"{split}:{run}: summary and per-query file readable with the expected structure", False, repr(exc)[:200])
    return ck


def corruptions(split, run, raw, summary_bytes, pq_bytes, ctx):
    s0 = json.loads(summary_bytes)
    rows0 = [json.loads(line) for line in pq_bytes.decode().splitlines() if line.strip()]

    def summ(fn):
        s = copy.deepcopy(s0)
        fn(s)
        return json.dumps(s).encode()

    def pq(fn):
        rows = copy.deepcopy(rows0)
        fn(rows)
        return ("\n".join(json.dumps(r) for r in rows) + "\n").encode()

    def raw_with(run_name, fn):
        lines = raw[run_name].decode().splitlines()
        new = dict(raw)
        new[run_name] = ("\n".join(fn(lines)) + "\n").encode()
        return new

    def flip_label(lines):
        out = list(lines)
        for i, line in enumerate(out):
            r = json.loads(line)
            if r["exact_match"] == 1.0:
                r["exact_match"] = 0.0
                out[i] = json.dumps(r)
                break
        return out

    def copy_peer_answer(lines):
        peer = {json.loads(x)["qid"]: json.loads(x)["prediction"] for x in raw["deep_research_search_r1"].decode().splitlines() if x.strip()}
        out = list(lines)
        for i, line in enumerate(out):
            r = json.loads(line)
            if canon(r["prediction"]) is not None and canon(peer.get(r["qid"])) is not None and canon(r["prediction"]) != canon(peer[r["qid"]]):
                r["prediction"] = peer[r["qid"]]
                out[i] = json.dumps(r)
                break
        return out

    def shift(path, delta):
        def fn(s):
            leaf = get(s, path)
            leaf["point"] = leaf["point"] + delta
        return fn

    def move_bound(path, delta):
        def fn(s):
            leaf = get(s, path)
            leaf["ci95"] = [leaf["ci95"][0] + delta, leaf["ci95"][1]]
            leaf["ci95_by_seed"]["1"] = list(leaf["ci95"])
            leaf["lower_min_over_seeds"] = min(v[0] for v in leaf["ci95_by_seed"].values())
        return fn

    def swap_points(a, b):
        def fn(s):
            la, lb = get(s, a), get(s, b)
            la["point"], lb["point"] = lb["point"], la["point"]
        return fn

    def flip_pq(rows):
        rows[0]["correct"] = not rows[0]["correct"]

    def set_key(i, key, value):
        def fn(rows):
            rows[i][key] = value(rows[i][key]) if callable(value) else value
        return fn

    def first_wrong_parsed(rows):
        return next(i for i, r in enumerate(rows) if r["bin"] != "unparsed" and not r["correct"])

    primary = "/pooled_targets/query_bootstrap/all/excess_k" if split == "ecommerce_test" else "/search_o1/query_bootstrap/all/excess_k"
    tests = [
        ("reorder: two per-query rows swapped", dict(pq_bytes=pq(lambda r: r.__setitem__(slice(0, 2), [r[1], r[0]])))),
        ("reorder: Search-o1 raw file lines reversed (hash check)", dict(raw=raw_with(TARGET, lambda ls: ls[::-1]))),
        ("swap two scores: AUROC(k) and AUROC(c) points exchanged", dict(summary_bytes=summ(swap_points(
            "/search_o1/query_bootstrap/all/auroc_k", "/search_o1/query_bootstrap/all/auroc_c")))),
        ("score change: primary excess AUROC point +0.01", dict(summary_bytes=summ(shift(primary, 0.01)))),
        ("score change: primary excess interval lower bound -0.05", dict(summary_bytes=summ(move_bound(primary, -0.05)))),
        ("score change: small-integer excess point +0.005", dict(summary_bytes=summ(shift("/search_o1/query_bootstrap/small_integer_0_to_100/excess_k", 0.005)))),
        ("score change: null AUROC of c point -0.002", dict(summary_bytes=summ(shift("/pooled_targets/query_bootstrap/all/null_auroc_c", -0.002)))),
        ("score change: matched-coverage accuracy of k at c >= 1 +0.01", dict(summary_bytes=summ(shift("/search_o1/query_bootstrap/coverage/c_ge_1/accuracy_k", 0.01)))),
        ("score change: within-value concordance point +0.01", dict(summary_bytes=summ(shift("/pooled_targets/query_bootstrap/all/within_value_k", 0.01)))),
        ("score change: permutation p-value set to 0.2", dict(summary_bytes=summ(lambda s: s["search_o1"]["permutation_null"]["k"]["all"].__setitem__("p_one_sided", 0.2)))),
        ("score change: per-query null P(k_null >= 1) +0.01", dict(pq_bytes=pq(set_key(5, "null_p_k_ge_1", lambda v: v + 0.01)))),
        ("score change: per-query k +1 on a wrong parsed answer", dict(pq_bytes=pq(lambda r: set_key(first_wrong_parsed(r), "k", lambda v: (v + 1) % 3)(r)))),
        ("membership change: one per-query row dropped", dict(pq_bytes=pq(lambda r: r.pop(3)))),
        ("membership change: one per-query id replaced", dict(pq_bytes=pq(set_key(7, "qid", "999999_x")))),
        ("membership change: per-query bin changed", dict(pq_bytes=pq(lambda r: set_key(first_wrong_parsed(r), "bin", "frac_100_plus")(r)))),
        ("membership change: positives count +1 (pooled)", dict(summary_bytes=summ(lambda s: s["pooled_targets"].__setitem__("positives", s["pooled_targets"]["positives"] + 1)))),
        ("membership change: strata size changed", dict(summary_bytes=summ(lambda s: s["search_o1"]["descriptives"]["strata_sizes"]["small_integer_0_to_100"].__setitem__("n", 1 + s["search_o1"]["descriptives"]["strata_sizes"]["small_integer_0_to_100"]["n"])))),
        ("membership change: Search-o1 parse count -1", dict(summary_bytes=summ(lambda s: s["parse_rates"][TARGET].__setitem__("parsed", s["parse_rates"][TARGET]["parsed"] - 1)))),
        ("membership change: one query dropped from the raw ReAct file (hash check)", dict(raw=raw_with("deep_research_react", lambda ls: ls[1:]))),
        ("membership change: one query dropped from the raw ReAct file (recomputation only)", dict(raw=raw_with("deep_research_react", lambda ls: ls[1:]), recompute=True, hash_check=False)),
        ("membership change: duplicated raw Search-R1 row (recomputation only)", dict(raw=raw_with("deep_research_search_r1", lambda ls: ls + ls[:1]), recompute=True, hash_check=False)),
        ("label flip: one per-query correct label", dict(pq_bytes=pq(flip_pq))),
        ("label flip: one stored Search-o1 exact_match (hash check)", dict(raw=raw_with(TARGET, flip_label))),
        ("label flip: one stored Search-o1 exact_match (recomputation only)", dict(raw=raw_with(TARGET, flip_label), recompute=True, hash_check=False)),
        ("prediction change: a Search-o1 answer replaced by Search-R1's (recomputation only)", dict(raw=raw_with(TARGET, copy_peer_answer), recompute=True, hash_check=False)),
        ("seal: one byte of src/chance_null.py changed", dict(seal_override={"src/chance_null.py": b"#" + open(os.path.join(PKG, "src", "chance_null.py"), "rb").read()})),
    ]
    if split == "ecommerce_test":
        tests += [
            ("decision flip: P1 recorded as refuted", dict(summary_bytes=summ(lambda s: s["decisions"][0].__setitem__("outcome", "refuted")))),
            ("decision flip: S7 floor ignored (recorded as supported)", dict(summary_bytes=summ(lambda s: s["decisions"][7].__setitem__("outcome", "supported")))),
            ("score change: re-scored Search-o1 EM count +1", dict(summary_bytes=summ(lambda s: s["rescore"][TARGET].__setitem__("em_count", s["rescore"][TARGET]["em_count"] + 1)))),
        ]
    else:
        tests += [("score change: sealed-interval gap set to 0.001", dict(summary_bytes=summ(lambda s: s["consistency"]["sealed_main_interval_reproduced"].__setitem__("diff_ci95_gap", 0.001))))]
    out = []
    for name, kw in tests:
        args = dict(raw=raw, summary_bytes=summary_bytes, pq_bytes=pq_bytes, seal_override=None, recompute=False, hash_check=True)
        args.update(kw)
        ck = run_checks(split, run, args["raw"], args["summary_bytes"], args["pq_bytes"], ctx, seal_override=args["seal_override"],
                        recompute=args["recompute"], hash_check=args["hash_check"])
        fails = ck.failed()
        out.append({"name": f"{split}: {name}", "rejected": bool(fails), "failed_checks": [f["name"] for f in fails][:3]})
    return out


def main(wiki2_run, ecommerce_run, out_path):
    started = time.time()
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    record = {"validator": "validate/validate_amendment.py", "label": "separately implemented local validation",
              "scope": "AMENDMENT-1 run on TRQA-Wiki2 and AMENDMENT-2 run on TRQA-Ecommerce; no import from src/ or scripts/",
              "independent_stream": f"numpy Philox, base seed {STREAM_SEED} (the runs use seeds 1 to 5 of their own generator)",
              "resamples": RESAMPLES, "cycles": CYCLES,
              "tolerances": {"point statistics and counts": f"{EXACT_TOL} (exact up to float summation order)",
                             "intervals, masks with 30 or more positives": BOOT_TOL, "intervals, fewer positives": BOOT_TOL_FEW,
                             "intervals, lumpy statistics": "the larger of the above and the width of the independent stream's 95% order-statistic interval for that percentile",
                             "exact null against own cycle mean": NULL_TOL},
              "assumptions": ["a query alone in its magnitude bin has no other query to draw from, so its null k is 0",
                              "inside a bootstrap resample, the null for query i draws from the resampled weights of the other "
                              "queries in its bin (copies of i excluded)",
                              "pooled targets form one set of units: pairs and coverage ranks run across the three targets"],
              "inputs": {}, "checks": [], "corruption_tests": [], "recomputed": {}}
    for split, run in (("wiki2_test", wiki2_run), ("ecommerce_test", ecommerce_run)):
        raw, d, summary_bytes, pq_bytes, ctx = prepare(split, run)
        for rel in (f"results/amendment/{run}/summary.json", f"private/runs/{run}/per_query.jsonl"):
            with open(os.path.join(PKG, rel), "rb") as f:
                record["inputs"][rel] = sha(f.read())
        for r in RUNS:
            record["inputs"][f"private/data/trqa_results/{split}/generation_{r}/evaluation_results_per_query_metrics.jsonl"] = sha(raw[r])
        resample(split, d, ctx)
        ck = run_checks(split, run, raw, summary_bytes, pq_bytes, ctx)
        record["checks"] += ck.items
        record["corruption_tests"] += corruptions(split, run, raw, summary_bytes, pq_bytes, ctx)
        pts = ctx["points"][3]
        boot = ctx["boot"]
        rec = {"n": d["n"], "positives_search_o1": int(ctx["points"][0][TARGET]["y"].sum()),
               "positives_pooled": int(sum(ctx["points"][0][a]["y"].sum() for a in AGENTS)),
               "parsed": {r: int((d["codes"][r] >= 0).sum()) for r in RUNS}}
        for block in ("search_o1", "pooled_targets"):
            for key in ("all/auroc_k", "all/auroc_c", "all/diff_k_minus_c", "all/null_auroc_k", "all/excess_k", "all/excess_k_minus_excess_c",
                        "all/within_value_k", "small_integer_0_to_100/auroc_k", "small_integer_0_to_100/excess_k", "other_parsed/auroc_k",
                        "other_parsed/excess_k", "target_parsed/diff_k_minus_c", "coverage/c_ge_1/k_minus_c"):
                rec[f"{block}/{key}"] = {"point": pts[block][key], "independent_ci95": boot[block]["query_bootstrap"][key]["ci95"]}
        if split == "ecommerce_test":
            rec["primary_endpoint"] = rec["pooled_targets/all/excess_k"]
        rec["permutation_null_k_all"] = {"exact_null": pts["search_o1"]["all/null_auroc_k"],
                                         "own_cycle_mean": float(np.nanmean(ctx["cycles"]["k"]["all"]))}
        record["recomputed"][split] = rec
    record["primary_endpoint"] = record["recomputed"]["ecommerce_test"]["primary_endpoint"]
    record["passed"] = all(c["ok"] for c in record["checks"]) and all(t["rejected"] for t in record["corruption_tests"])
    record["seconds"] = round(time.time() - started, 1)
    with open(out_path, "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    n_bad = sum(not c["ok"] for c in record["checks"])
    print(json.dumps({"passed": record["passed"], "n_checks": len(record["checks"]), "n_failed": n_bad,
                      "corruptions_rejected": sum(t["rejected"] for t in record["corruption_tests"]),
                      "corruptions": len(record["corruption_tests"]), "seconds": record["seconds"]}))
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3]))
