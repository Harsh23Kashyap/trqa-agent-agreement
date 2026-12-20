"""Second implementation of the AMENDMENT-4 analyses (category-aware Ecommerce check, answer-extractor audit of Table 5).

Written from AMENDMENT-4.md, environment/amendment-4-decisions.json, environment/table5-printed.json and the released
per-query files. It imports nothing from src/ or scripts/. The sealed parser, canonical value, magnitude bins, exact
within-magnitude null and the weighted soft-match rule come from validate/validate_amendment.py (itself free of
producer imports); the weighted AUROC helpers come from validate/validate_amendment3.py. Everything new in AMENDMENT-4
is written here: the category rule, spread, k-by-correctness table, the category-within-bin null, the category-cluster
bootstrap, leave-one-category-out, four permutation schemes (vectorised random cycles on an own Monte Carlo stream),
the three alternative answer extractors, the unparsed-output classes, the re-scored Table 5 cells, the rankings and
the paired EM differences.

Tolerances: counts, flags, ranks and point values exact (1e-9). Intervals within 0.01, widened to 1.5 times the
producer's own spread over seeds 1 to 5 where larger. Permutation null means within 0.005, quantiles within 0.015,
the same decision at 0.05 and p equal when no draw of either stream reaches the observed value. Unparsed classes:
the unparsed total per run must be exact; the per-class split is compared with this file's own classifier, written
from the class list in AMENDMENT-4.md, and must agree on at least 95% of unparsed outputs per split; every
disagreement is listed in the record (the class list ends in "and similar", so the split is rule dependent).

Usage: validate_amendment4.py <a4-run> <out.json>   (out.json must not exist)
"""
import copy
import json
import math
import os
import re
import sys
import time
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_amendment as va  # noqa: E402
import validate_amendment3 as v3  # noqa: E402

PKG = va.PKG
AGENTS, RUNS = va.AGENTS, va.RUNS
SHORT = v3.SHORT
PAIRS = v3.PAIRS
SPLITS = v3.SPLITS
SEALS = v3.SEALS + ["results/freeze-amendment-4.json"]
DECISIONS = "environment/amendment-4-decisions.json"
PRINTED = "environment/table5-printed.json"
A3_SUMMARY = "results/amendment/a3-parse/summary.json"
CELLS = ["em", "10.0", "20.0", "50.0", "90.0"]
EXTRACTORS = ["sealed_first_number", "last_number", "scale_aware_first", "scale_aware_with_words"]
CLASSES = ["empty", "refusal", "number_in_words", "placeholder", "non_numeric_answer"]
RESAMPLES, PERMS, CHUNK = 10000, 10000, 500
BOOT_SEED, CLUSTER_SEED, PERM_SEED, EMD_SEED = 20261221, 20261222, 20261223, 20261224
EXACT = 1e-9
BOOT_TOL = 0.01
PERM_MEAN_TOL, PERM_Q_TOL = 0.005, 0.015
CLASS_AGREE = 0.95
FIRST_RUN_SHA = "6df8e02f60fe9018193bc3b83c29fb957b3f4fd958280dd5e99d20b935572cab"


def number_spans(text):
    """Every number in left-to-right order, same pattern as the sealed rule (va.first_number), as (value, start, end)."""
    if text is None:
        return []
    s = str(text).strip()
    n, i, out = len(s), 0, []
    while i < n:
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
            i += 1
            continue
        try:
            out.append((float(s[i:j].replace(",", "")), i, j))
        except ValueError:
            pass
        i = j
    return out


def r3(x):
    if x is None or math.isnan(x) or math.isinf(x):
        return None
    return round(x, 3)


SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12}
SCALE_RE = re.compile(r"\s*(?:\\text\s*\{\s*)?(thousand|million|billion|trillion)\b", re.I)
SCI_RE = re.compile(r"(?:[eE]([+-]?\d+)\b|\s*(?:\\times|\\cdot|×)\s*10\s*\^\s*\{?\s*([+-]?\d+)\s*\}?)")
# exponent may touch letters ("3E7Z"); words may not start with "hundred"
SCI_RE_LOOSE = re.compile(r"(?:[eE]([+-]?\d+)|\s*(?:\\times|\\cdot|×)\s*10\s*\^\s*\{?\s*([+-]?\d+)\s*\}?)")
READING = {"name": "first"}
UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                    "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
BIG = {"thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9}


def scale_after(text, end):
    s = str(text).strip()
    rest = s[end:]
    m = SCALE_RE.match(rest)
    if m:
        return SCALE[m.group(1).lower()], "scale"
    m = (SCI_RE if READING["name"] == "first" else SCI_RE_LOOSE).match(rest)
    if m:
        return 10.0 ** int(m.group(1) or m.group(2)), "sci"
    return 1.0, None


def words_value(text):
    """First run of spelled-out number words (hyphen or space separated) and its value, or None."""
    if text is None:
        return None
    toks = re.findall(r"[a-z]+", str(text).lower())
    run = []
    for t in toks:
        if t in UNITS or t in TENS or t == "hundred" or t in BIG:
            run.append(t)
        elif run:
            break
    if not run or (READING["name"] == "second" and run[0] not in UNITS and run[0] not in TENS):
        return None
    total, cur = 0, 0
    for t in run:
        if t in UNITS:
            cur += UNITS[t]
        elif t in TENS:
            cur += TENS[t]
        elif t == "hundred":
            cur = max(cur, 1) * 100
        else:
            total += max(cur, 1) * BIG[t]
            cur = 0
    return float(total + cur)


def extract(name, text):
    spans = number_spans(text)
    if name == "sealed_first_number":
        return va.canon(text)
    if name == "last_number":
        return r3(spans[-1][0]) if spans else None
    if not spans:
        if name == "scale_aware_with_words" and not re.search(r"\d", str(text or "")):
            return r3(words_value(text))
        return None
    v, _, end = spans[0]
    mult, _ = scale_after(text, end)
    return r3(v * mult)


REFUSAL_RE = re.compile(
    r"insufficient|unknown|unknowable|indeterminate|undetermin|cannot|can't|can not|unable|impossible|unclear"
    r"|not\s+(?:\w+\s+){0,3}?(?:available|determinable|determined|provided|specified|known|found|stated|given|clear"
    r"|possible|computable|calculable|answerable)"
    r"|\bno\s+(?:\w+\s+){0,3}?(?:data|information|info|answer)\b|not enough|\bn/?a\b|\bnull\b|\bnan\b|don't know"
    r"|no ?info|need(?:ed)? more", re.I)
PLACEHOLDER_RE = re.compile(r"^\W*(?:your[_ ]?answer|answer[_ ]?here|final[_ ]?answer|insert[_ ]?answer)\W*$", re.I)


def unparsed_class(text):
    s = "" if text is None else str(text).strip()
    if not s:
        return "empty"
    if REFUSAL_RE.search(s):
        return "refusal"
    if words_value(s) is not None:
        return "number_in_words"
    if PLACEHOLDER_RE.match(s):
        return "placeholder"
    return "non_numeric_answer"


def parsed_format(text):
    spans = number_spans(text)
    vals = {r3(v) for v, _, _ in spans}
    _, kind = scale_after(text, spans[0][2])
    return {"multiple_numbers": len(vals) >= 2, "scale_word_after_first": kind == "scale",
            "scientific_after_first": kind == "sci", "percent_sign": "%" in str(text)}


def soft(p, g):
    if p is None or g is None:
        return False, {k: False for k in CELLS[1:]}
    err = abs(p - g)
    return p == g, {k: (err <= float(k) / 100.0 * abs(g)) if g != 0 else err == 0 for k in CELLS[1:]}


def load_rows(raw):
    return {run: {json.loads(x)["qid"]: json.loads(x) for x in b.decode("utf-8").splitlines() if x.strip()}
            for run, b in raw.items()}


def category_of(qid):
    return qid.rsplit("_", 1)[1]


def prepare(raw):
    d, units = v3.prepare(raw)
    d["cat"] = np.array([category_of(q) for q in d["qids"]])
    for a in AGENTS:
        u = units[a]
        u["catbins"] = np.array(["unparsed" if b == "unparsed" else f"{c}|{b}" for c, b in zip(d["cat"], u["bins"])])
    return d, units


def level_counts(W, u, k):
    """Weighted counts of k levels 0, 1, 2 among positive and negative units (r x 3 each)."""
    y = u["y"]
    A = np.stack([W[:, y] @ (k[y] == lv).astype(float) for lv in range(3)], axis=1)
    B = np.stack([W[:, ~y] @ (k[~y] == lv).astype(float) for lv in range(3)], axis=1)
    return A, B


def null_levels(W, u, key):
    P = va.null_dists(W, u, "peers") if key == "bins" else va.null_dists(W, {**u, "bins": u["catbins"]}, "peers")
    y = u["y"]
    return np.einsum("rn,rnl->rl", W[:, y], P[:, y]), np.einsum("rn,rnl->rl", W[:, ~y], P[:, ~y])


def stats(W, units):
    lv = {a: {"k": level_counts(W, units[a], units[a]["k"]), "bin": null_levels(W, units[a], "bins"),
              "catbin": null_levels(W, units[a], "catbins")} for a in AGENTS}
    out = {"pooled": {}, "stratified": {}}
    for key, name in (("k", "auroc_k"), ("bin", "null_bin"), ("catbin", "null_catbin")):
        A = sum(lv[a][key][0] for a in AGENTS)
        B = sum(lv[a][key][1] for a in AGENTS)
        out["pooled"][name] = v3.ratio(*v3.level_auroc(A, B))
        parts = [v3.level_auroc(*lv[a][key]) for a in AGENTS]
        out["stratified"][name] = v3.ratio(sum(p[0] for p in parts), sum(p[1] for p in parts))
    for blk in ("pooled", "stratified"):
        o = out[blk]
        o["excess_bin"] = o["auroc_k"] - o["null_bin"]
        o["excess_catbin"] = o["auroc_k"] - o["null_catbin"]
    Wp = np.hstack([W] * len(AGENTS))
    yp = np.concatenate([units[a]["y"] for a in AGENTS])
    b = np.concatenate([units[a]["b"] for a in AGENTS])
    s = np.concatenate([units[a]["s"] for a in AGENTS])
    out["pooled"]["auroc_b"] = v3.ratio(*v3.wauroc_parts(Wp, yp, b))
    out["pooled"]["diff_s_minus_b"] = v3.ratio(*v3.wauroc_parts(Wp, yp, s)) - out["pooled"]["auroc_b"]
    return out


def cluster_matrix(cat):
    levels, inv = np.unique(cat, return_inverse=True)
    return levels, inv


def boot(d, units, kind):
    n = d["n"]
    levels, inv = cluster_matrix(d["cat"])
    rng = np.random.Generator(np.random.Philox(BOOT_SEED if kind == "query" else CLUSTER_SEED))
    acc = {}
    for start in range(0, RESAMPLES, CHUNK):
        r = min(CHUNK, RESAMPLES - start)
        if kind == "query":
            W = rng.multinomial(n, np.full(n, 1.0 / n), size=r).astype(float)
        else:
            C = rng.multinomial(len(levels), np.full(len(levels), 1.0 / len(levels)), size=r).astype(float)
            W = C[:, inv]
        st = stats(W, units)
        for blk, vals in st.items():
            for m, v in vals.items():
                acc.setdefault((blk, m), []).append(v)
    out = {}
    for path, parts in acc.items():
        v = np.concatenate(parts)
        ok = v[~np.isnan(v)]
        out[path] = [float(np.percentile(ok, 2.5)), float(np.percentile(ok, 97.5))]
    return out


def spread(d, units):
    y = {a: units[a]["y"] for a in AGENTS}
    ncor = sum(y[a].astype(int) for a in AGENTS)
    cats = sorted(set(d["cat"]))
    per = {}
    for c in cats:
        m = d["cat"] == c
        per[c] = {"questions": int(m.sum()), "positive_questions": int(((ncor > 0) & m).sum()),
                  "positive_units": int(ncor[m].sum())}
    sizes = [v["questions"] for v in per.values()]
    pos_units_sorted = sorted((v["positive_units"] for v in per.values()), reverse=True)
    hist = {}
    for v in per.values():
        hist[str(v["positive_questions"])] = hist.get(str(v["positive_questions"]), 0) + 1
    return {"categories": len(cats), "questions_per_category_min_max": [min(sizes), max(sizes)],
            "positive_questions": int((ncor > 0).sum()), "positive_units": int(ncor.sum()),
            "categories_with_a_positive_question": sum(1 for v in per.values() if v["positive_questions"] > 0),
            "positive_questions_per_category_max": max(v["positive_questions"] for v in per.values()),
            "positive_units_in_top_1_3_5_categories": [sum(pos_units_sorted[:t]) for t in (1, 3, 5)],
            "histogram_positive_questions_per_category": dict(sorted(hist.items())),
            "by_category": {c: v for c, v in per.items() if v["positive_questions"] > 0}}


def k_table(d, units):
    def tab(y, k):
        return {f"k={lv}": {"correct": int((y & (k == lv)).sum()), "wrong": int((~y & (k == lv)).sum())} for lv in range(3)}
    per = {SHORT[a]: tab(units[a]["y"], units[a]["k"]) for a in AGENTS}
    yp = np.concatenate([units[a]["y"] for a in AGENTS])
    kp = np.concatenate([units[a]["k"] for a in AGENTS])
    q = np.concatenate([np.arange(d["n"])] * len(AGENTS))
    sel = yp & (kp >= 1)
    qs = sorted(set(q[sel].tolist()))
    return {"pooled": tab(yp, kp), "per_agent": per, "correct_units_with_k_ge_1": int(sel.sum()),
            "distinct_questions_behind_them": len(qs), "categories_behind_them": sorted({d["cat"][i] for i in qs})}


def loco(d, units, sp):
    cats = sorted(set(d["cat"]))
    W = np.stack([(d["cat"] != c).astype(float) for c in cats])
    st = stats(W, units)["pooled"]
    eb = {c: float(v) for c, v in zip(cats, st["excess_bin"])}
    ec = {c: float(v) for c, v in zip(cats, st["excess_catbin"])}
    top = max(sp["by_category"].items(), key=lambda kv: kv[1]["positive_units"])[0]
    return {"excess_bin_min": min(eb.values()), "excess_bin_max": max(eb.values()),
            "categories_where_excess_le_0": sum(1 for v in eb.values() if v <= 0),
            "min_category": min(eb, key=eb.get), "excess_catbin_min": min(ec.values()),
            "drop_top_category": {"category": top, "positive_units_dropped": sp["by_category"][top]["positive_units"],
                                  "excess_bin": eb[top], "excess_catbin": ec[top]},
            "per_category_excess_bin": eb, "ties_for_top_category": [c for c, v in sp["by_category"].items()
                                                                      if v["positive_units"] == sp["by_category"][top]["positive_units"]]}


def cycle_src(groups, valid, rng):
    """src[i] = next element of i's group in a uniformly random cycle; -1 for invalid units and singleton groups."""
    n = len(groups)
    src = np.full(n, -1)
    idx = np.where(valid)[0]
    if len(idx) == 0:
        return src
    g = groups[idx]
    order = idx[np.lexsort((rng.random(len(idx)), g))]
    gs = groups[order]
    start = np.r_[True, gs[1:] != gs[:-1]]
    gid = np.cumsum(start) - 1
    first = np.where(start)[0]
    last = np.r_[first[1:] - 1, len(order) - 1]
    pos = np.arange(len(order))
    nxt = np.where(pos == last[gid], first[gid], pos + 1)
    single = first[gid] == last[gid]
    src[order] = np.where(single, -1, order[nxt])
    return src


def k_from_src(u, src):
    t = u["t"]
    ok = (t >= 0) & (src >= 0)
    k = np.zeros(len(t), dtype=int)
    for p in u["peers"]:
        k[ok] += (p[src[ok]] == t[ok]).astype(int)
    return k


def pooled_auroc_levels(ys, ks):
    y, k = np.concatenate(ys), np.concatenate(ks)
    A = np.bincount(k[y], minlength=3)[:3].astype(float)
    B = np.bincount(k[~y], minlength=3)[:3].astype(float)
    return (A[1] * B[0] + A[2] * (B[0] + B[1]) + 0.5 * (A * B).sum()) / (A.sum() * B.sum())


def codes(x):
    return np.unique(x, return_inverse=True)[1]


def perm_groups(d, units):
    """Group codes per scheme and agent, and the count of parsed units alone in their cell."""
    out = {}
    for a in AGENTS:
        u = units[a]
        parsed = u["t"] >= 0
        cell = u["catbins"]
        sizes = {}
        for c in cell[parsed]:
            sizes[c] = sizes.get(c, 0) + 1
        alone = np.array([parsed[i] and sizes.get(cell[i], 0) == 1 for i in range(len(cell))])
        merged = np.where(alone, np.array([f"merged|{b}" for b in u["bins"]]), cell)
        msizes = {}
        for c in merged[parsed]:
            msizes[c] = msizes.get(c, 0) + 1
        ucell = np.array([f"{c}|unparsed" for c in d["cat"]])[~parsed]
        usz = {}
        for c in ucell:
            usz[c] = usz.get(c, 0) + 1
        out[a] = {"a3": codes(u["bins"]), "strict": codes(cell), "fallback": codes(merged), "parsed": parsed,
                  "unparsed_alone": sum(1 for c in ucell if usz[c] == 1),
                  "alone_strict": int(alone.sum()),
                  "alone_fallback": int(sum(1 for i in range(len(merged)) if parsed[i] and msizes[merged[i]] == 1))}
    return out


def permutations(d, units, observed):
    rng = np.random.Generator(np.random.Philox(PERM_SEED))
    G = perm_groups(d, units)
    catc = codes(d["cat"])
    ys = [units[a]["y"] for a in AGENTS]
    null = {s: np.empty(PERMS) for s in ("within_bin_uncoupled_a3", "category_within_bin_strict",
                                         "category_within_bin_fallback", "coupled_within_category")}
    allq = np.ones(d["n"], bool)
    for i in range(PERMS):
        for name, key in (("within_bin_uncoupled_a3", "a3"), ("category_within_bin_strict", "strict"),
                          ("category_within_bin_fallback", "fallback")):
            ks = [k_from_src(units[a], cycle_src(G[a][key], G[a]["parsed"], rng)) for a in AGENTS]
            null[name][i] = pooled_auroc_levels(ys, ks)
        src = cycle_src(catc, allq, rng)
        null["coupled_within_category"][i] = pooled_auroc_levels(ys, [k_from_src(units[a], src) for a in AGENTS])
    out = {}
    for name, v in null.items():
        ge = int((v >= observed - 1e-12).sum())
        out[name] = {"observed": observed, "null_mean": float(v.mean()),
                     "null_2_5_97_5": [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))],
                     "exceed": ge, "p_one_sided": (1 + ge) / (PERMS + 1)}
    out["category_within_bin_strict"]["units_alone"] = sum(G[a]["alone_strict"] for a in AGENTS)
    out["category_within_bin_fallback"]["units_alone"] = sum(G[a]["alone_fallback"] for a in AGENTS)
    out["category_within_bin_strict"]["unparsed_alone"] = sum(G[a]["unparsed_alone"] for a in AGENTS)
    out["category_within_bin_fallback"]["unparsed_alone"] = 0
    return out


def comp_rank(counts):
    return {r: 1 + sum(1 for o in counts.values() if o > c) for r, c in counts.items()}


def extractor_audit(split, raw, qids, printed, boot_emd=True):
    rows = load_rows(raw)
    n = len(qids)
    vals = {e: {run: [extract(e, rows[run][q]["prediction"]) for q in qids] for run in RUNS} for e in EXTRACTORS}
    gold = {run: [va.canon(rows[run][q]["gt_answer"]) for q in qids] for run in RUNS}
    hits = {e: {run: [soft(p, g) for p, g in zip(vals[e][run], gold[run])] for run in RUNS} for e in EXTRACTORS}
    cells, unparsed, classes_of = {}, {}, {}
    for run in RUNS:
        cells[run] = {}
        for e in EXTRACTORS:
            em = np.array([h[0] for h in hits[e][run]])
            parsed = sum(v is not None for v in vals[e][run])
            sealed = vals["sealed_first_number"][run]
            sem = np.array([h[0] for h in hits["sealed_first_number"][run]])
            smc = {k: int(sum(h[1][k] for h in hits[e][run])) for k in CELLS[1:]}
            cells[run][e] = {"parsed": parsed, "completion_rate": parsed / n, "em_count": int(em.sum()),
                             "em_pct": 100 * int(em.sum()) / n, "sm_counts": smc,
                             "sm_pct": {k: 100 * v / n for k, v in smc.items()},
                             "em_among_parsed": int(em.sum()) / parsed if parsed else float("nan"),
                             "changed_values_vs_sealed": sum(a != b for a, b in zip(vals[e][run], sealed)),
                             "em_gained_vs_sealed": int((em & ~sem).sum()), "em_lost_vs_sealed": int((~em & sem).sum())}
        preds = [rows[run][q]["prediction"] for q in qids]
        un = [p for p, v in zip(preds, vals["sealed_first_number"][run]) if v is None]
        cl = [unparsed_class(p) for p in un]
        classes_of[run] = list(zip(un, cl))
        fm = [parsed_format(p) for p, v in zip(preds, vals["sealed_first_number"][run]) if v is not None]
        unparsed[run] = {"unparsed": len(un), "unparsed_classes": {c: cl.count(c) for c in CLASSES},
                         "parsed_format": {"parsed": len(fm), **{k: sum(f[k] for f in fm) for k in
                                           ("multiple_numbers", "scale_word_after_first", "scientific_after_first",
                                            "percent_sign")}}}
    matches = {}
    for e in EXTRACTORS:
        rm = tm = tot = 0
        for run in printed[split]:
            for cell in CELLS:
                x = cells[run][e]["em_count"] if cell == "em" else cells[run][e]["sm_counts"][cell]
                fr = Fraction(100 * x, n)
                pv = printed[split][run][cell]
                rm += abs(v3.round_half_up_2(fr) - pv) < 1e-9
                tm += abs(v3.trunc_2(fr) - pv) < 1e-9
                tot += 1
        matches[e] = {"cells": tot, "rounding_matches": rm, "truncation_matches": tm}
    rankings = {}
    for e in EXTRACTORS:
        rankings[e] = {}
        for cell in CELLS:
            for group, members in (("agents", AGENTS), ("all_five", RUNS)):
                cnt = {r: (cells[r][e]["em_count"] if cell == "em" else cells[r][e]["sm_counts"][cell]) for r in members}
                rankings[e][f"{group}/{cell}"] = {"rank": comp_rank(cnt), "counts": cnt}
    moves = [{"extractor": e, "ranking": key} for e in EXTRACTORS[1:] for key in rankings[e]
             if rankings[e][key]["rank"] != rankings["sealed_first_number"][key]["rank"]]
    emd = {}
    if boot_emd:
        rng = np.random.Generator(np.random.Philox(EMD_SEED))
        Ws = [rng.multinomial(n, np.full(n, 1.0 / n), size=min(CHUNK, RESAMPLES - s)).astype(float)
              for s in range(0, RESAMPLES, CHUNK)]
        for e in EXTRACTORS:
            em = {a: np.array([h[0] for h in hits[e][a]], dtype=float) for a in AGENTS}
            for name, (a, b) in PAIRS.items():
                dlt = em[a] - em[b]
                dist = np.concatenate([(W @ dlt) / W.sum(axis=1) for W in Ws])
                lo, hi = float(np.percentile(dist, 2.5)), float(np.percentile(dist, 97.5))
                emd[f"{e}/{name}"] = {"point": float(dlt.mean()), "ci95": [lo, hi], "resolved": lo > 0 or hi < 0}
    return {"n": n, "cells": cells, "unparsed": unparsed, "classes_of": classes_of, "printed_cell_matches": matches,
            "rankings": rankings, "rankings_that_move": moves, "agent_em_differences": emd}


class Checks(v3.Checks):
    pass


def num_eq(a, b, tol=EXACT):
    return v3.num_eq(a, b, tol)


def interval_ok(entry, mine):
    tol = v3.interval_tol(entry, False)
    got = entry["ci95"]
    ok = all(abs(a - b) <= tol for a, b in zip(got, mine)) and got == entry["ci95_by_seed"]["1"]
    return ok, f"summary {[round(x, 4) for x in got]} vs independent {[round(x, 4) for x in mine]} tol {tol:.3f}"


def check_category(ck, s, d, units, boots, perms):
    e = s["ecommerce_category"]
    ck.add("Ecommerce cohort size", e["n"] == d["n"] == 900, str(d["n"]))
    sp = spread(d, units)
    for key, val in sp.items():
        ck.add(f"spread {key}", e["spread"].get(key) == val, json.dumps(val)[:120])
    kt = k_table(d, units)
    for key, val in kt.items():
        ck.add(f"k-by-correctness {key}", e["k_by_correctness"].get(key) == val, json.dumps(val)[:160])
    one = np.ones((1, d["n"]))
    st = stats(one, units)
    for bname in ("query_bootstrap", "category_cluster_bootstrap"):
        for blk, vals in st.items():
            for m, v in vals.items():
                got = e[bname][blk][m]["point"]
                ck.add(f"point {bname}/{blk}/{m}", num_eq(got, float(v[0])), f"summary {got} vs {float(v[0])}")
    mw = v3.mann_whitney(np.concatenate([units[a]["y"] for a in AGENTS]), np.concatenate([units[a]["k"] for a in AGENTS]))
    ck.add("pooled AUROC(k) by mid-rank Mann-Whitney", num_eq(e["query_bootstrap"]["pooled"]["auroc_k"]["point"], mw), f"{mw}")
    if boots is not None:
        for bname, key in (("query_bootstrap", "query"), ("category_cluster_bootstrap", "cluster")):
            for (blk, m), mine in boots[key].items():
                ok, det = interval_ok(e[bname][blk][m], mine)
                ck.add(f"interval {bname}/{blk}/{m}", ok, det)
    lo = loco(d, units, sp)
    got = e["leave_one_category_out"]
    for key in ("excess_bin_min", "excess_bin_max", "excess_catbin_min"):
        ck.add(f"leave-one-category-out {key}", num_eq(got[key], lo[key]), f"{lo[key]}")
    for key in ("categories_where_excess_le_0", "min_category"):
        ck.add(f"leave-one-category-out {key}", got[key] == lo[key], f"{lo[key]}")
    top_ok = got["drop_top_category"]["category"] == lo["drop_top_category"]["category"] and \
        got["drop_top_category"]["positive_units_dropped"] == lo["drop_top_category"]["positive_units_dropped"] and \
        all(num_eq(got["drop_top_category"][k], lo["drop_top_category"][k]) for k in ("excess_bin", "excess_catbin"))
    ck.add("leave-one-category-out drop top category", top_ok and len(lo["ties_for_top_category"]) == 1,
           json.dumps(lo["drop_top_category"]))
    per_ok = set(got["per_category_excess_bin"]) == set(lo["per_category_excess_bin"]) and \
        all(num_eq(got["per_category_excess_bin"][c], v) for c, v in lo["per_category_excess_bin"].items())
    ck.add("leave-one-category-out per-category excess (63 values)", per_ok, f"{len(lo['per_category_excess_bin'])}")
    if perms is not None:
        obs = float(st["pooled"]["auroc_k"][0])
        for name, res in perms.items():
            a = e["permutation_null"][name]
            ok = num_eq(a["observed"], obs) and abs(a["null_mean"] - res["null_mean"]) <= PERM_MEAN_TOL and \
                all(abs(x - y) <= PERM_Q_TOL for x, y in zip(a["null_2_5_97_5"], res["null_2_5_97_5"])) and \
                (a["p_one_sided"] < 0.05) == (res["p_one_sided"] < 0.05) and a["permutations"] == PERMS
            if res["exceed"] == 0:
                ok = ok and num_eq(a["p_one_sided"], 1 / (PERMS + 1))
            if "units_alone" in res:
                # the summary's count includes unparsed targets alone in a (category, unparsed) cell, whose k is 0 anyway
                ok = ok and a["units_alone_in_cell_k_forced_0"] == res["units_alone"] + res["unparsed_alone"]
            ck.add(f"permutation {name}", ok,
                   f"summary mean {a['null_mean']:.4f} {[round(x, 4) for x in a['null_2_5_97_5']]} p {a['p_one_sided']:.5f}; "
                   f"independent mean {res['null_mean']:.4f} {[round(x, 4) for x in res['null_2_5_97_5']]} "
                   f"p {res['p_one_sided']:.5f} ({res['exceed']} at or above)"
                   + (f"; parsed units alone {res['units_alone']}, unparsed units alone in a (category, unparsed) "
                      f"cell {res['unparsed_alone']}" if "units_alone" in res else ""))
    return {"spread": sp, "k_by_correctness": kt, "points": {b: {m: float(v[0]) for m, v in vals.items()} for b, vals in st.items()},
            "leave_one_category_out": {k: v for k, v in lo.items() if k != "per_category_excess_bin"}}


def check_extractors(ck, s, split, raw, qids, printed, mine, second):
    """Exact under the first reading; where that differs, exact under the second reading with EM and SM counts
    equal under both readings (so the open rule never moves a score). Every such cell is listed."""
    got = s["extractor_audit"][split]
    second_reading_cells = []
    ck.add(f"{split}: extractor audit n", got["n"] == mine["n"], str(mine["n"]))
    for run in RUNS:
        for e in EXTRACTORS:
            a, b, b2 = got["cells"][run][e], mine["cells"][run][e], second["cells"][run][e]
            ok1, ok2 = cell_same(a, b), cell_same(a, b2)
            scores_same = b["em_count"] == b2["em_count"] and b["sm_counts"] == b2["sm_counts"]
            if not ok1 and ok2 and scores_same:
                second_reading_cells.append({"run": run, "extractor": e, "first_reading": {k: b[k] for k in
                                             ("parsed", "changed_values_vs_sealed", "sm_counts")},
                                             "second_reading_equals_summary": True})
            ck.add(f"{split}: cells {run} {e}", ok1 or (ok2 and scores_same),
                   f"EM {b['em_count']}, parsed {b['parsed']}, changed {b['changed_values_vs_sealed']}"
                   + ("" if ok1 else f"; second reading parsed {b2['parsed']}, changed {b2['changed_values_vs_sealed']}"))
        a, b, b2 = got["unparsed"][run], mine["unparsed"][run], second["unparsed"][run]
        ck.add(f"{split}: unparsed total {run}", a["unparsed"] == b["unparsed"], str(b["unparsed"]))
        f1, f2 = a["parsed_format"] == b["parsed_format"], a["parsed_format"] == b2["parsed_format"]
        if not f1 and f2:
            second_reading_cells.append({"run": run, "parsed_format_first_reading": b["parsed_format"],
                                         "second_reading_equals_summary": True})
        ck.add(f"{split}: parsed-format counts {run}", f1 or f2, json.dumps(b["parsed_format"]))
        ck.add(f"{split}: unparsed classes sum to the total {run}", sum(a["unparsed_classes"].values()) == a["unparsed"], "")
    for e in EXTRACTORS:
        ck.add(f"{split}: printed cell matches {e}", got["printed_cell_matches"][e] == mine["printed_cell_matches"][e],
               json.dumps(mine["printed_cell_matches"][e]))
        for key, r in mine["rankings"][e].items():
            g = got["rankings"][e][key]
            order_ok = sorted(g["order"]) == sorted(r["counts"]) and \
                all(g["counts"][x] >= g["counts"][y] for x, y in zip(g["order"], g["order"][1:]))
            ck.add(f"{split}: ranking {e} {key}", g["rank"] == r["rank"] and g["counts"] == r["counts"] and order_ok,
                   json.dumps(r["counts"]))
    gm = sorted((m["extractor"], m["ranking"]) for m in got["rankings_that_move"])
    m2 = sorted((m["extractor"], m["ranking"]) for m in second["rankings_that_move"])
    ck.add(f"{split}: rankings that move are the same under both readings", m2 == sorted(
        (m["extractor"], m["ranking"]) for m in mine["rankings_that_move"]), "")
    mm = sorted((m["extractor"], m["ranking"]) for m in mine["rankings_that_move"])
    ck.add(f"{split}: rankings that move", gm == mm, json.dumps(mm))
    for key, r in mine["agent_em_differences"].items():
        g = got["agent_em_differences"][key]
        ok = num_eq(g["point"], r["point"]) and all(abs(x - y) <= BOOT_TOL for x, y in zip(g["ci95"], r["ci95"])) and \
            g["resolved"] == (g["ci95"][0] > 0 or g["ci95"][1] < 0)
        ck.add(f"{split}: EM difference {key}", ok, f"summary {[round(x, 4) for x in g['ci95']]} vs independent "
               f"{[round(x, 4) for x in r['ci95']]}, resolved {g['resolved']} (independent {r['resolved']})")
    return second_reading_cells


def cell_same(a, b):
    return all(a[k] == b[k] for k in ("parsed", "em_count", "sm_counts", "changed_values_vs_sealed",
                                      "em_gained_vs_sealed", "em_lost_vs_sealed")) and \
        all(num_eq(a[k], b[k]) for k in ("completion_rate", "em_pct", "em_among_parsed")) and \
        all(num_eq(a["sm_pct"][k], b["sm_pct"][k]) for k in CELLS[1:])


def class_agreement(ck, s, split, mine, second):
    """Per-class split: this file's classifier against the summary's counts (rule dependent; listed in full).
    Exact under the first or the second reading: the empty and placeholder counts, the number-in-words count and the
    sum of refusal and non-numeric (the two classes the "and similar" list leaves open)."""
    got = s["extractor_audit"][split]["unparsed"]
    rows = {}
    agree = total = 0
    for run in RUNS:
        a, b = got[run]["unparsed_classes"], mine["unparsed"][run]["unparsed_classes"]
        b2 = second["unparsed"][run]["unparsed_classes"]
        for name, f in (("empty", lambda c: c["empty"]), ("placeholder", lambda c: c["placeholder"]),
                        ("number in words", lambda c: c["number_in_words"]),
                        ("refusal plus non-numeric", lambda c: c["refusal"] + c["non_numeric_answer"])):
            ck.add(f"{split}: unparsed class count {name} {run} (exact, first or second reading)",
                   f(a) in (f(b), f(b2)), f"summary {f(a)}, first reading {f(b)}, second reading {f(b2)}")
        diff = {c: b[c] - a[c] for c in CLASSES}
        # counts can agree while outputs swap classes; the bound uses the count gap, which is a lower bound on swaps
        moved = sum(abs(v) for v in diff.values()) // 2
        agree += mine["unparsed"][run]["unparsed"] - moved
        total += mine["unparsed"][run]["unparsed"]
        rows[run] = {"summary": a, "independent": b, "difference_independent_minus_summary": diff}
    rate = agree / total if total else 1.0
    ck.add(f"{split}: unparsed class split agrees on at least {CLASS_AGREE:.0%} of unparsed outputs", rate >= CLASS_AGREE,
           f"{agree} of {total} ({rate:.3f})")
    return {"agreement_lower_count": agree, "unparsed_total": total, "per_run": rows}


def check_decisions(ck, s):
    with open(os.path.join(PKG, DECISIONS)) as f:
        rules = json.load(f)["decisions"]
    got = s["decisions"]
    ck.add("decisions: count and order", [r["name"] for r in rules] == [g["name"] for g in got], f"{len(rules)} rules")
    for rule, g in zip(rules, got):
        if rule.get("kind") == "p_value":
            p = v3.pointer(s, rule["p"])
            want = "supported" if p < rule["alpha"] else "not supported"
            ck.add(f"decision {rule['name'][:2]}", g.get("outcome") == want and num_eq(g.get("p"), p), f"{want}, p {p}")
            continue
        est, ci = v3.pointer(s, rule["estimate"]), v3.pointer(s, rule["interval"])
        floor_ok = all(v3.pointer(s, fl["pointer"]) >= fl["min"] for fl in rule.get("floors", []))
        want = v3.decide(est, ci[0], ci[1], rule["null_value"], rule.get("tie_margin"), floor_ok)
        seeds = v3.pointer(s, rule["interval"].rsplit("/", 1)[0] + "/ci95_by_seed")
        per_seed = [v3.decide(est, seeds[str(i)][0], seeds[str(i)][1], rule["null_value"], rule.get("tie_margin"), True)
                    for i in range(1, 6)]
        ok = g["outcome"] == want and num_eq(g["estimate"], est) and g["interval"] == ci and \
            g.get("outcomes_seeds_1_to_5_ignoring_floors") == per_seed
        ck.add(f"decision {rule['name'][:2]}", ok, f"{want}; seeds {per_seed}")


def check_tie(ck, s):
    with open(os.path.join(PKG, A3_SUMMARY)) as f:
        a3 = json.load(f)["splits"]["ecommerce_test"]
    q = s["ecommerce_category"]["query_bootstrap"]["pooled"]
    for mine, theirs in (("excess_bin", "excess_k"), ("auroc_k", "auroc_k")):
        ok = q[mine]["point"] == a3["query_bootstrap"]["pooled"][theirs]["point"] and \
            q[mine]["ci95"] == a3["query_bootstrap"]["pooled"][theirs]["ci95"]
        ck.add(f"tie to AMENDMENT-3 pooled {theirs} (point and seed-1 interval equal)", ok,
               f"{a3['query_bootstrap']['pooled'][theirs]['point']}")
    ok = s["ecommerce_category"]["permutation_null"]["within_bin_uncoupled_a3"]["p_one_sided"] == \
        a3["permutation_null"]["pooled"]["p_one_sided"] == s["tie_to_a3"]["permutation_p_pooled"]["a3"]
    ck.add("tie to AMENDMENT-3 permutation p", ok, "")
    ck.add("tie_to_a3 gaps recorded as 0", all(s["tie_to_a3"][k]["point_gap"] == 0.0 and s["tie_to_a3"][k]["ci95_gap"] == 0.0
                                              for k in ("excess_k", "auroc_k")), "")


def evaluate(summary, raw_overrides=None, seal_overrides=None, printed=None, boots=None, perms=None, emd=True, run_name=None):
    ck = Checks()
    if printed is None:
        with open(os.path.join(PKG, PRINTED)) as f:
            printed = json.load(f)["cells"]
    ck.add("run name", summary.get("run") == run_name, str(summary.get("run")))
    ck.add("run settings (10,000 resamples, seeds 1 to 5, 10,000 permutations, extractor and class lists)",
           summary.get("resamples") == RESAMPLES and summary.get("seeds") == [1, 2, 3, 4, 5] and
           summary.get("permutations") == PERMS and summary.get("extractors") == EXTRACTORS and
           summary.get("unparsed_classes") == CLASSES, "")
    for key, (want, got) in seal_hashes(seal_overrides).items():
        ck.add(f"seal {key}", want == got, got[:12])
    audits, cat = {}, None
    for split in SPLITS:
        raw = v3.load_split(split, raw_overrides)
        for rel, (want, got) in v3.listing_hashes(split, raw).items():
            ck.add(f"input hash {rel}", want == got, got[:12])
        d, units = prepare(raw)
        if split == "ecommerce_test":
            cat = check_category(ck, summary, d, units, boots, perms)
        mine = extractor_audit(split, raw, d["qids"], printed, boot_emd=emd)
        READING["name"] = "second"
        try:
            second = extractor_audit(split, raw, d["qids"], printed, boot_emd=False)
        finally:
            READING["name"] = "first"
        second_cells = check_extractors(ck, summary, split, raw, d["qids"], printed, mine, second)
        audits[split] = {"mine": mine, "classes": class_agreement(ck, summary, split, mine, second),
                         "second_reading_cells": second_cells}
    total_moves = sum(len(a["mine"]["rankings_that_move"]) for a in audits.values())
    ck.add("rankings that move over the three splits", summary.get("rankings_that_move_all_splits") == total_moves,
           str(total_moves))
    check_decisions(ck, summary)
    check_tie(ck, summary)
    return ck, audits, cat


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


def corruptions(summary, run_name, boots, perms):
    out = []

    def record(name, ck):
        out.append({"name": name, "rejected": bool(ck.failed()), "caught_by": [c["name"] for c in ck.failed()][:3]})

    def raw_case(name, split, run, fn, keep_hash_check=False):
        b = v3.edit_rows(v3.load_split(split)[run], fn)
        real = v3.listing_hashes
        if not keep_hash_check:
            v3.listing_hashes = lambda sp, raw: {k: (v[1], v[1]) for k, v in real(sp, raw).items()}
        try:
            ck, _, _ = evaluate(summary, raw_overrides={(split, run): b}, emd=False, run_name=run_name)
        finally:
            v3.listing_hashes = real
        record(name, ck)

    def first(rows, cond):
        return next(i for i, r in enumerate(rows) if cond(r))

    def rotate(rows):
        preds = [r["prediction"] for r in rows]
        for r, p in zip(rows, preds[1:] + preds[:1]):
            r["prediction"] = p
        return rows

    def flip_up(rows):
        rows[first(rows, lambda r: r["exact_match"] == 0.0 and va.canon(r["prediction"]) is not None)]["exact_match"] = 1.0
        return rows

    def flip_down(rows):
        rows[first(rows, lambda r: r["exact_match"] == 1.0)]["exact_match"] = 0.0
        return rows

    def drop_one(rows):
        return rows[1:]

    def words_changed(rows):
        rows[first(rows, lambda r: isinstance(r["prediction"], str) and r["prediction"].strip().lower() == "two")]["prediction"] = "three"
        return rows

    def refusal_to_empty(rows):
        rows[first(rows, lambda r: isinstance(r["prediction"], str) and "not enough information" in r["prediction"].lower())]["prediction"] = ""
        return rows

    def trailing_space(rows):
        rows[0]["query"] = rows[0]["query"] + " "
        return rows

    raw_case("reorder: Search-o1 predictions rotated by one question (Ecommerce)", "ecommerce_test",
             "deep_research_search_o1", rotate)
    raw_case("label flip: one parsed wrong Search-R1 answer marked correct (Ecommerce)", "ecommerce_test",
             "deep_research_search_r1", flip_up)
    raw_case("label flip: one correct ReAct answer marked wrong (Ecommerce)", "ecommerce_test", "deep_research_react", flip_down)
    raw_case("membership change: one question dropped from the ReAct run (Ecommerce)", "ecommerce_test",
             "deep_research_react", drop_one)
    raw_case("score change: a Search-R1 'two' answer changed to 'three' (Wiki2, words extractor)", "wiki2_test",
             "deep_research_search_r1", words_changed)
    raw_case("score change: a ReAct refusal emptied (Wiki2, unparsed classes only)", "wiki2_test",
             "deep_research_react", refusal_to_empty)
    raw_case("input hash: one query string edited, hash check on (Ecommerce)", "ecommerce_test",
             "deep_research_search_o1", trailing_space, keep_hash_check=True)

    # membership change across categories: rename one positive question's category in all five Ecommerce runs
    raw = v3.load_split("ecommerce_test")
    rows0 = [json.loads(x) for x in raw["deep_research_react"].decode("utf-8").splitlines() if x.strip()]
    target = next(r["qid"] for r in rows0 if r["exact_match"] == 1.0)
    other = next(category_of(r["qid"]) for r in rows0 if category_of(r["qid"]) != category_of(target))
    newq = target.rsplit("_", 1)[0] + "_" + other

    def relabel(rows):
        for r in rows:
            if r["qid"] == target:
                r["qid"] = newq
        return rows
    over = {("ecommerce_test", run): v3.edit_rows(raw[run], relabel) for run in RUNS}
    real = v3.listing_hashes
    v3.listing_hashes = lambda sp, rw: {k: (v[1], v[1]) for k, v in real(sp, rw).items()}
    try:
        ck, _, _ = evaluate(summary, raw_overrides=over, emd=False, run_name=run_name)
    finally:
        v3.listing_hashes = real
    record(f"membership change: positive question {target} moved to category {other} in all five runs", ck)

    def sum_case(name, fn):
        s = copy.deepcopy(summary)
        fn(s)
        ck, _, _ = evaluate(s, boots=boots, perms=perms, run_name=run_name)
        record(name, ck)

    E = lambda s: s["ecommerce_category"]  # noqa: E731
    X = lambda s, sp: s["extractor_audit"][sp]  # noqa: E731

    def bump(fn_node, key, delta):
        def f(s):
            node = fn_node(s)
            node[key] = node[key] + delta
        return f

    def bump_ci(path, i, delta):
        def f(s):
            node = E(s)
            for p in path:
                node = node[p]
            node["ci95"][i] += delta
            node["ci95_by_seed"]["1"][i] += delta
        return f

    def swap_categories(s):
        bc = E(s)["spread"]["by_category"]
        keys = list(bc)
        bc[keys[0]], bc[keys[-1]] = bc[keys[-1]], bc[keys[0]]

    def swap_k_levels(s):
        p = E(s)["k_by_correctness"]["pooled"]
        p["k=1"], p["k=2"] = p["k=2"], p["k=1"]

    sum_case("score change: F1 point (pooled excess, cluster bootstrap) +0.001",
             bump(lambda s: E(s)["category_cluster_bootstrap"]["pooled"]["excess_bin"], "point", 0.001))
    sum_case("score change: F1 cluster lower bound +0.03", bump_ci(["category_cluster_bootstrap", "pooled", "excess_bin"], 0, 0.03))
    sum_case("score change: F5 cluster lower bound set below 0", bump_ci(["category_cluster_bootstrap", "pooled", "diff_s_minus_b"], 0, -0.02))
    sum_case("reorder: two by-category spread entries swapped", swap_categories)
    sum_case("reorder: pooled k=1 and k=2 rows swapped in the k table", swap_k_levels)
    sum_case("membership change: distinct questions behind k>=1 correct units 8 to 9",
             bump(lambda s: E(s)["k_by_correctness"], "distinct_questions_behind_them", 1))
    sum_case("score change: positive units in top categories edited",
             lambda s: E(s)["spread"]["positive_units_in_top_1_3_5_categories"].__setitem__(0, 6))
    sum_case("score change: leave-one-category-out minimum +0.01",
             bump(lambda s: E(s)["leave_one_category_out"], "excess_bin_min", 0.01))
    sum_case("score change: strict permutation units alone 242 to 241",
             bump(lambda s: E(s)["permutation_null"]["category_within_bin_strict"], "units_alone_in_cell_k_forced_0", -1))
    sum_case("score change: coupled permutation null mean +0.02",
             bump(lambda s: E(s)["permutation_null"]["coupled_within_category"], "null_mean", 0.02))
    sum_case("label flip: F3 outcome set to inconclusive", lambda s: s["decisions"][2].__setitem__("outcome", "inconclusive"))
    sum_case("score change: Wiki2 Search-R1 EM under the words extractor 70 to 69",
             bump(lambda s: X(s, "wiki2_test")["cells"]["deep_research_search_r1"]["scale_aware_with_words"], "em_count", -1))
    sum_case("score change: Ecommerce ReAct unparsed total +1",
             bump(lambda s: X(s, "ecommerce_test")["unparsed"]["deep_research_react"], "unparsed", 1))
    sum_case("membership change: one entry removed from the Wiki2 rankings that move",
             lambda s: X(s, "wiki2_test")["rankings_that_move"].pop(0))
    sum_case("score change: printed-cell matches of last_number on Wiki1 +1",
             bump(lambda s: X(s, "wiki1_test")["printed_cell_matches"]["last_number"], "rounding_matches", 1))
    sum_case("label flip: Ecommerce last_number ReAct minus Search-o1 marked unresolved",
             lambda s: X(s, "ecommerce_test")["agent_em_differences"]["last_number/react_minus_search_o1"].__setitem__("resolved", False))
    sum_case("score change: rankings that move over all splits 8 to 7", bump(lambda s: s, "rankings_that_move_all_splits", -1))
    sum_case("run name changed", lambda s: s.__setitem__("run", "other"))

    with open(os.path.join(PKG, "results", "freeze-amendment-4.json")) as f:
        files = dict(json.load(f)["files"])
    files["scripts/run_amendment4.py"] = "0" * 64
    ck, _, _ = evaluate(summary, seal_overrides={"results/freeze-amendment-4.json": files}, emd=False, run_name=run_name)
    record("seal: recorded hash of scripts/run_amendment4.py changed", ck)
    with open(os.path.join(PKG, PRINTED)) as f:
        printed = json.load(f)["cells"]
    printed["ecommerce_test"]["deep_research_search_o1"]["em"] = round(printed["ecommerce_test"]["deep_research_search_o1"]["em"] + 0.11, 2)
    ck, _, _ = evaluate(summary, printed=printed, emd=False, run_name=run_name)
    record("score change: printed Ecommerce Search-o1 EM cell +0.11", ck)
    return out


def main(run_name, out_path):
    t0 = time.time()
    out_abs = out_path if os.path.isabs(out_path) else os.path.join(PKG, out_path)
    if os.path.exists(out_abs):
        raise SystemExit(f"{out_path} exists")
    spath = os.path.join(PKG, "results", "amendment", run_name, "summary.json")
    with open(spath, "rb") as f:
        sbytes = f.read()
    summary = json.loads(sbytes)
    d, units = prepare(v3.load_split("ecommerce_test"))
    boots = {"query": boot(d, units, "query"), "cluster": boot(d, units, "cluster")}
    obs = float(stats(np.ones((1, d["n"])), units)["pooled"]["auroc_k"][0])
    perms = permutations(d, units, obs)
    ck, audits, cat = evaluate(summary, boots=boots, perms=perms, run_name=run_name)
    corr = corruptions(summary, run_name, boots, perms)
    words_sample = {sp: [p for run in RUNS for p, c in audits[sp]["mine"]["classes_of"][run] if c == "number_in_words"]
                    for sp in ("wiki2_test", "ecommerce_test")}
    rec = {
        "validator": "validate/validate_amendment4.py",
        "scope": f"AMENDMENT-4 run {run_name}: category spread, k-by-correctness table, point values of both bootstraps, "
                 "leave-one-category-out, four permutation schemes, re-scored Table 5 cells under four extractors, "
                 "rankings, paired EM differences, unparsed classes and decisions, recomputed from the released files",
        "inputs": {os.path.relpath(spath, PKG): va.sha(sbytes)}
        | {f"{sp}/{run}": va.sha(b) for sp in SPLITS for run, b in v3.load_split(sp).items()}
        | {p: va.sha(open(os.path.join(PKG, p), "rb").read()) for p in (DECISIONS, PRINTED, A3_SUMMARY)},
        "imports": "numpy, scipy, validate/validate_amendment.py and validate/validate_amendment3.py; nothing from src/ or scripts/",
        "streams": {"question_bootstrap": f"Philox({BOOT_SEED}), {RESAMPLES} multinomial question resamples",
                    "category_cluster_bootstrap": f"Philox({CLUSTER_SEED}), {RESAMPLES} multinomial draws of the 63 categories",
                    "permutation": f"Philox({PERM_SEED}), {PERMS} draws of each of four cycle schemes",
                    "em_differences": f"Philox({EMD_SEED}), {RESAMPLES} question resamples"},
        "tolerances": {"points_counts_flags_ranks": EXACT, "intervals": f"{BOOT_TOL}, or 1.5 times the producer's spread "
                       "over seeds 1 to 5 where larger", "permutation_mean": PERM_MEAN_TOL, "permutation_quantiles": PERM_Q_TOL,
                       "permutation_p": "same decision at 0.05; equal when no draw reaches the observed value",
                       "unparsed_class_split": f"at least {CLASS_AGREE:.0%} agreement per split with this file's classifier"},
        "development_runs": [{"path": "private/notes/a4-validate/first-full-run-validation.json",
                              "sha256": FIRST_RUN_SHA,
                              "result": "439 of 439 checks passed, 27 of 28 corruptions rejected",
                              "why_replaced": "the corruption that turned one ReAct refusal into 'yes' only moves an "
                                              "output between the two classes the amendment leaves open (refusal and "
                                              "non-numeric), which the 95% class-agreement check cannot see by design; "
                                              "it was replaced by a corruption that empties a refusal, and exact checks "
                                              "on the empty, placeholder and number-in-words counts and on refusal plus "
                                              "non-numeric were added. The record is kept byte for byte, not edited."}],
        "passed": not ck.failed() and all(c["rejected"] for c in corr),
        "n_checks": len(ck.items),
        "n_failed": len(ck.failed()),
        "checks": ck.items,
        "corruption_tests": corr,
        "recomputed": {
            "primary_endpoint": {"name": "F1: pooled Ecommerce excess AUROC of k over the within-magnitude null, "
                                         "category-cluster bootstrap",
                                 "point": cat["points"]["pooled"]["excess_bin"],
                                 "ci95_independent_stream": boots["cluster"][("pooled", "excess_bin")]},
            "ecommerce_category": cat,
            "intervals_independent": {f"{k}/{'/'.join(p)}": v for k, b in boots.items() for p, v in b.items()},
            "permutation_independent": perms,
            "unparsed_class_comparison": {sp: a["classes"] for sp, a in audits.items()},
            "extractor_cells_matched_under_the_second_reading": {sp: a["second_reading_cells"] for sp, a in audits.items()},
            "number_in_words_outputs_full_list": words_sample,
            "extractor_cells": {sp: {run: {e: {k: a["mine"]["cells"][run][e][k] for k in ("parsed", "em_count")}
                                           for e in EXTRACTORS} for run in RUNS} for sp, a in audits.items()},
            "rankings_that_move": {sp: a["mine"]["rankings_that_move"] for sp, a in audits.items()},
        },
        "seconds": round(time.time() - t0, 1),
    }
    with open(out_abs, "x") as f:
        json.dump(rec, f, indent=1, default=float)
        f.write("\n")
    print(json.dumps({"passed": rec["passed"], "n_checks": rec["n_checks"], "n_failed": rec["n_failed"],
                      "corruptions_rejected": sum(c["rejected"] for c in corr), "corruptions": len(corr),
                      "seconds": rec["seconds"]}))
    for c in ck.failed()[:40]:
        print("FAIL", c["name"], c["detail"])
    for c in corr:
        if not c["rejected"]:
            print("NOT REJECTED", c["name"])
    return 0 if rec["passed"] else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
