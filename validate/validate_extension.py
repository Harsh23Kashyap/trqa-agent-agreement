"""Independent validator for the sealed TRQA-Wiki2 extension run.

Written from PROTOCOL.md, the released per-query files and the TRQA metric
definition (first number in the string, thousands commas removed, 3-decimal
rounding; EM is equality, SMx is absolute error within x% of gold). It does not
import anything from src/ or scripts/.

Usage: validate_extension.py <run-name> <output-json>
"""
import copy
import hashlib
import json
import math
import os
import sys

import numpy as np
from scipy.stats import beta, rankdata

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(PKG, "private", "data", "trqa_results")
TARGET = "deep_research_search_o1"
AGENTS = ["deep_research_react", "deep_research_search_o1", "deep_research_search_r1"]
CONTROLS = ["qwen-2.5-7b-instruct_no_retrieval", "qwen-2.5-7b-instruct_single_retrieval_e5"]
RUNS = AGENTS + CONTROLS
SEEDS = [1, 2, 3, 4, 5]
B = 10000
BOOT_TOL = 0.01
SAME_STREAM_TOL = 1e-9
INDEPENDENT_SEED_OFFSET = 1000
SM_KEYS = ["10.0", "20.0", "50.0", "90.0"]
# TRQA arXiv:2603.18516v2, Table 5 (tab:performance), TRQA-Wiki2 columns, full corpus.
TABLE5_WIKI2 = {
    "deep_research_react": {"em": 5.32, "10.0": 15.42, "20.0": 16.37, "50.0": 23.84, "90.0": 38.55},
    "deep_research_search_o1": {"em": 6.12, "10.0": 17.48, "20.0": 19.95, "50.0": 29.09, "90.0": 50.31},
    "deep_research_search_r1": {"em": 4.85, "10.0": 14.47, "20.0": 16.53, "50.0": 26.23, "90.0": 55.25},
}


def raw_path(run):
    return os.path.join(DATA, "wiki2_test", f"generation_{run}", "evaluation_results_per_query_metrics.jsonl")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def first_number(text):
    """Scan for the leftmost number: optional sign, digits with 3-digit comma groups, optional fraction."""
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
            while j + 3 < n and s[j] == "," and all(c.isdecimal() for c in s[j + 1:j + 4]):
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


def r3(x):
    if x is None or math.isnan(x):
        return None
    return round(x, 3)


def em_and_sm(pred, gold):
    p, g = r3(first_number(pred)), r3(first_number(gold))
    if p is None or g is None:
        return False, {k: False for k in SM_KEYS}
    err = abs(p - g)
    sm = {k: (err <= float(k) / 100.0 * abs(g)) if g != 0 else err == 0 for k in SM_KEYS}
    return p == g, sm


def agree(a, b):
    x, y = r3(first_number(a)), r3(first_number(b))
    return x is not None and y is not None and x == y


def auroc_discrete(scores, labels):
    s = np.asarray(scores)
    y = np.asarray(labels, dtype=bool)
    pos, neg = s[y], s[~y]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    total = 0.0
    for v in np.unique(s):
        p = np.sum(pos == v)
        total += p * np.sum(neg < v) + 0.5 * p * np.sum(neg == v)
    return float(total / (len(pos) * len(neg)))


def auroc_pairwise(scores, labels):
    """Every positive-negative pair: 1 if the positive scores higher, 1/2 on a tie."""
    pos = [v for v, l in zip(scores, labels) if l]
    neg = [v for v, l in zip(scores, labels) if not l]
    total = 0.0
    for a in pos:
        for b in neg:
            total += 1.0 if a > b else 0.5 if a == b else 0.0
    return total / (len(pos) * len(neg))


def auroc_ranks(scores, labels):
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels, dtype=bool)
    p, q = y.sum(), (~y).sum()
    r = rankdata(s)
    return float((r[y].sum() - p * (p + 1) / 2) / (p * q))


_BOOT_CACHE = {}


def cached(fn):
    """Bootstraps are pure functions of their arrays; corruption tests reuse them when inputs are unchanged."""
    def wrapper(*args):
        key = (fn.__name__,) + tuple(a.tobytes() if isinstance(a, np.ndarray) else a for a in args)
        if key not in _BOOT_CACHE:
            _BOOT_CACHE[key] = fn(*args)
        return copy.deepcopy(_BOOT_CACHE[key])
    return wrapper


def make_rng(seed, stream):
    if stream == "independent":
        return np.random.Generator(np.random.Philox(seed + INDEPENDENT_SEED_OFFSET))
    return np.random.default_rng(seed)


@cached
def boot_discrete(k, c, y, seed, stream="seeded"):
    """Paired percentile bootstrap over queries; k and c take values 0, 1, 2.

    stream "seeded" draws with numpy's default generator at the protocol seed, so it should
    reproduce the run's bounds; "independent" uses a Philox stream at seed + 1000, which shares
    no draws with the run, so agreement within BOOT_TOL shows the bounds are not an artefact of
    one random stream."""
    n = len(y)
    rng = make_rng(seed, stream)
    ak, ac = [], []
    for start in range(0, B, 1000):
        m = min(1000, B - start)
        idx = rng.integers(0, n, size=(m, n))
        offs = (np.arange(m) * 6)[:, None]
        out = []
        for s in (k, c):
            code = y[idx] * 3 + s[idx] + offs
            cnt = np.bincount(code.ravel(), minlength=6 * m).reshape(m, 6)
            neg, pos = cnt[:, :3].astype(float), cnt[:, 3:].astype(float)
            num = (pos[:, 1] * neg[:, 0] + pos[:, 2] * (neg[:, 0] + neg[:, 1])
                   + 0.5 * (pos * neg).sum(axis=1))
            out.append(num / (pos.sum(axis=1) * neg.sum(axis=1)))
        ak.append(out[0])
        ac.append(out[1])
    ak, ac = np.concatenate(ak), np.concatenate(ac)

    def ci(v):
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
    return {"agreement": ci(ak), "control": ci(ac), "diff": ci(ak - ac)}


@cached
def boot_recall_diff(agreement, recall, y, seed, stream="seeded"):
    n = len(y)
    rng = make_rng(seed, stream)
    diffs = []
    for start in range(0, B, 500):
        m = min(500, B - start)
        idx = rng.integers(0, n, size=(m, n))
        yy = y[idx]
        p = yy.sum(axis=1)
        q = n - p
        res = []
        for s in (agreement, recall):
            r = rankdata(s[idx].astype(float), axis=1)
            res.append(((r * yy).sum(axis=1) - p * (p + 1) / 2) / (p * q))
        diffs.append(res[0] - res[1])
    d = np.concatenate(diffs)
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


def cp95(x, n):
    lo = 0.0 if x == 0 else float(beta.ppf(0.025, x, n - x + 1))
    hi = 1.0 if x == n else float(beta.ppf(0.975, x + 1, n - x))
    return [lo, hi]


def gate_stats(k, y, threshold):
    ans = k >= threshold
    a, n = int(ans.sum()), len(y)
    ca, ct = int((y & ans).sum()), int(y.sum())
    return {"answered": a, "n": n, "coverage": a / n, "correct_among_answered": ca,
            "accuracy_answered": ca / a if a else float("nan"),
            "correct_total": ct, "recall_of_correct": ca / ct if ct else float("nan")}


def load_raw():
    raw = {}
    for run in RUNS:
        with open(raw_path(run), "rb") as f:
            raw[run] = f.read()
    return raw


def parse_raw(raw_bytes):
    recs = {}
    for run, b in raw_bytes.items():
        rows = [json.loads(line) for line in b.decode("utf-8").splitlines() if line.strip()]
        recs[run] = rows
    return recs


class Checker:
    def __init__(self):
        self.checks = []

    def add(self, name, ok, detail=""):
        self.checks.append({"name": name, "ok": bool(ok), "detail": str(detail)})
        return ok

    def close(self, name, got, want, tol=1e-12):
        ok = got is not None and want is not None and abs(got - want) <= tol
        return self.add(name, ok, f"recomputed {got!r}, run {want!r}, tolerance {tol}")

    def equal(self, name, got, want):
        return self.add(name, got == want, f"recomputed {got!r}, run {want!r}")


def validate(raw_bytes, summary, per_query_bytes, expected_hashes):
    ck = Checker()
    rec = {}

    for run in RUNS:
        rel = f"wiki2_test/generation_{run}/evaluation_results_per_query_metrics.jsonl"
        ck.equal(f"input hash {run}", sha256_bytes(raw_bytes[run]), expected_hashes.get(rel))

    recs = parse_raw(raw_bytes)
    by_id = {}
    for run, rows in recs.items():
        ids = [r["qid"] for r in rows]
        ck.equal(f"no duplicate qids in {run}", len(ids) - len(set(ids)), 0)
        by_id[run] = {r["qid"]: r for r in rows}
    cohort = sorted(set.intersection(*[set(d) for d in by_id.values()]))
    n = len(cohort)
    union = set.union(*[set(d) for d in by_id.values()])
    ck.equal("cohort size equals summary n", n, summary.get("n"))
    ck.equal("cohort equals union (no run drops a query)", len(union), n)
    gold_mismatch = sum(1 for q in cohort if len({by_id[r][q]["gt_answer"] for r in RUNS}) != 1)
    ck.equal("gold answer identical across the 5 runs", gold_mismatch, 0)

    em = {}
    for run in RUNS:
        em_mis = sm_mis = 0
        labels = []
        for q in cohort:
            r = by_id[run][q]
            mine_em, mine_sm = em_and_sm(r["prediction"], r["gt_answer"])
            stored = bool(r["exact_match"] == 1.0)
            em_mis += mine_em != stored
            sm_mis += sum(mine_sm[key] != bool(r["soft_matches"][key]) for key in SM_KEYS)
            labels.append(stored)
        em[run] = np.array(labels, dtype=bool)
        ck.equal(f"EM recomputation equals stored exact_match ({run})", em_mis, 0)
        ck.equal(f"SM10/20/50/90 recomputation equals stored soft_matches ({run})", sm_mis, 0)

    def agree_count(target, peers):
        return np.array([sum(agree(by_id[target][q]["prediction"], by_id[p][q]["prediction"]) for p in peers)
                         for q in cohort], dtype=int)

    y = em[TARGET]
    k = agree_count(TARGET, [a for a in AGENTS if a != TARGET])
    c = agree_count(TARGET, CONTROLS)

    lines = [l for l in per_query_bytes.decode("utf-8").splitlines() if l.strip()]
    pq = [json.loads(l) for l in lines]
    ck.equal("per-query row count equals cohort", len(pq), n)
    # The record keeps a count and a sha256 of each id list, never the ids themselves (data governance, audit of 9 Dec).
    got_ids = [r.get("qid") for r in pq]
    id_hash = lambda ids: sha256_bytes("\n".join(str(q) for q in ids).encode("utf-8"))
    ck.add("per-query qids in sorted cohort order", got_ids == cohort,
           f"recomputed {len(cohort)} ids sha256 {id_hash(cohort)}, run {len(got_ids)} ids sha256 {id_hash(got_ids)}")
    ck.equal("per-query fields", sorted({tuple(sorted(r)) for r in pq}), [("agreement", "control", "correct", "qid")])
    if len(pq) == n:
        ck.equal("per-query agreement equals recomputed k", sum(int(r.get("agreement") != int(k[i])) for i, r in enumerate(pq)), 0)
        ck.equal("per-query control equals recomputed c", sum(int(r.get("control") != int(c[i])) for i, r in enumerate(pq)), 0)
        ck.equal("per-query correct equals stored Search-o1 EM", sum(int(r.get("correct") != bool(y[i])) for i, r in enumerate(pq)), 0)

    P = int(y.sum())
    ck.equal("Search-o1 correct count", P, summary.get("correct"))
    a_k, a_c = auroc_discrete(k, y), auroc_discrete(c, y)
    ck.close("AUROC(k) point estimate", a_k, summary.get("auroc_agreement"))
    ck.close("AUROC(c) point estimate", a_c, summary.get("auroc_control"))
    ck.close("AUROC difference point estimate", a_k - a_c, summary.get("auroc_diff"))
    ck.close("identity: auroc_diff = auroc_agreement - auroc_control",
             summary.get("auroc_agreement", 0) - summary.get("auroc_control", 0), summary.get("auroc_diff"))
    rec.update({"n": n, "correct": P, "auroc_agreement": a_k, "auroc_control": a_c, "auroc_diff": a_k - a_c})

    for name, s, key in (("agreement", k, "agreement_by_label"), ("control", c, "control_by_label")):
        table = {str(v): [int(((s == v) & y).sum()), int(((s == v) & ~y).sum())] for v in (0, 1, 2)}
        ck.equal(f"{key} table", table, summary.get(key))
        ck.equal(f"identity: {key} sums to n", sum(sum(v) for v in (summary.get(key) or {}).values()), n)
        ck.equal(f"identity: {key} correct column sums to correct", sum(v[0] for v in (summary.get(key) or {}).values()), P)

    kne = int(((k != c) & y).sum())
    ck.equal("floors.correct_with_k_ne_c", kne, summary.get("floors", {}).get("correct_with_k_ne_c"))
    ck.equal("floors.correct", P, summary.get("floors", {}).get("correct"))
    ck.equal("floors.positive_floor_30_met", P >= 30, summary.get("floors", {}).get("positive_floor_30_met"))
    ck.equal("floors.discordant_floor_20_met", kne >= 20, summary.get("floors", {}).get("discordant_floor_20_met"))

    for name, s_ in (("k", k), ("c", c)):
        ck.close(f"AUROC({name}) by explicit pairwise count equals the tally", auroc_pairwise(list(s_), list(y)),
                 auroc_discrete(s_, y), tol=1e-12)
        ck.close(f"AUROC({name}) by mid-rank Mann-Whitney equals the tally", auroc_ranks(s_, y),
                 auroc_discrete(s_, y), tol=1e-12)

    cis = {str(s): boot_discrete(k, c, y.astype(int), s, "seeded") for s in SEEDS}
    icis = {str(s): boot_discrete(k, c, y.astype(int), s, "independent") for s in SEEDS}
    rec["ci95_by_seed_seeded_stream"] = cis
    rec["ci95_by_seed_independent_stream"] = icis
    run_cis = summary.get("ci95_by_seed", {})
    ck.equal("bootstrap seeds reported", sorted(run_cis), [str(s) for s in SEEDS])

    def worst_gap(mine):
        w = 0.0
        for s in SEEDS:
            for part in ("agreement", "control", "diff"):
                got, want = mine[str(s)][part], run_cis.get(str(s), {}).get(part, [math.inf, math.inf])
                w = max(w, abs(got[0] - want[0]), abs(got[1] - want[1]))
        return w
    w_same, w_ind = worst_gap(cis), worst_gap(icis)
    rec["bootstrap_bound_gap"] = {"seeded_stream": w_same, "independent_stream": w_ind}
    ck.add("bootstrap bounds: seeded-stream recomputation reproduces every run bound", w_same <= SAME_STREAM_TOL,
           f"largest bound difference {w_same:.3g}, tolerance {SAME_STREAM_TOL} (numpy default_rng at the protocol seed, "
           f"{B} resamples, same stream as the run)")
    ck.add("bootstrap bounds: independent Philox stream agrees within tolerance", w_ind <= BOOT_TOL,
           f"largest bound difference {w_ind:.4f}, tolerance {BOOT_TOL} (Philox at seed + {INDEPENDENT_SEED_OFFSET}, "
           f"{B} resamples, no draws shared with the run)")
    ck.equal("H1 decision under the independent stream (all 5 seeds)",
             all(icis[str(s)]["agreement"][0] > 0.5 for s in SEEDS),
             all(run_cis.get(str(s), {}).get("agreement", [0])[0] > 0.5 for s in SEEDS))
    ck.equal("H2 decision under the independent stream (all 5 seeds)",
             all(icis[str(s)]["diff"][0] > 0 for s in SEEDS),
             all(run_cis.get(str(s), {}).get("diff", [0])[0] > 0 for s in SEEDS))
    ck.equal("summary seed-1 intervals equal ci95_by_seed['1']",
             [summary.get("auroc_agreement_ci95"), summary.get("auroc_control_ci95"), summary.get("auroc_diff_ci95")],
             [run_cis.get("1", {}).get(p) for p in ("agreement", "control", "diff")])
    spread = max(abs(run_cis[str(s)][p][i] - run_cis["1"][p][i]) for s in SEEDS for p in ("agreement", "control", "diff") for i in (0, 1)) if run_cis.get("1") else None
    ck.close("seed_spread_max equals largest bound change from seed 1", spread, summary.get("seed_spread_max"))
    h1_mine = all(cis[str(s)]["agreement"][0] > 0.5 for s in SEEDS)
    h1_run = all(run_cis.get(str(s), {}).get("agreement", [0])[0] > 0.5 for s in SEEDS)
    h2_mine = all(cis[str(s)]["diff"][0] > 0 for s in SEEDS)
    h2_run = all(run_cis.get(str(s), {}).get("diff", [0])[0] > 0 for s in SEEDS)
    ck.equal("H1 decision (lower bound above 0.5, all 5 seeds)", h1_mine, h1_run)
    ck.equal("H2 decision (difference lower bound above 0, all 5 seeds)", h2_mine, h2_run)
    rec.update({"H1_supported": h1_mine, "H2_supported": h2_mine,
                "target_met": h1_mine and h2_mine and a_k >= 0.65})

    g = gate_stats(k, y, 1)
    rg = summary.get("gate_dev_threshold", {})
    for key in ("answered", "n", "correct_among_answered", "correct_total"):
        ck.equal(f"fallback k>=1 {key}", g[key], rg.get(key))
    for key in ("coverage", "accuracy_answered", "recall_of_correct"):
        ck.close(f"fallback k>=1 {key}", g[key], rg.get(key))
    ab, cab = n - g["answered"], P - g["correct_among_answered"]
    ck.equal("fallback abstained", ab, rg.get("abstained"))
    ck.equal("fallback correct_among_abstained", cab, rg.get("correct_among_abstained"))
    ck.close("fallback overall_accuracy", P / n, rg.get("overall_accuracy"))
    for key, (x, m) in (("accuracy_answered_cp95", (g["correct_among_answered"], g["answered"])),
                        ("accuracy_abstained_cp95", (cab, ab)), ("overall_accuracy_cp95", (P, n))):
        got, want = cp95(x, m), rg.get(key, [None, None])
        ck.add(f"fallback {key} (Clopper-Pearson)", all(w is not None and abs(a - w) <= 1e-9 for a, w in zip(got, want)),
               f"recomputed {got}, run {want}")
    rec["fallback_k_ge_1"] = {"answered": g["answered"], "correct_among_answered": g["correct_among_answered"],
                              "abstained": ab, "correct_among_abstained": cab}

    half = np.array([int(hashlib.sha256(q.encode("utf-8")).hexdigest(), 16) % 2 for q in cohort])
    sh = summary.get("split_half_threshold", {})
    h0, h1 = half == 0, half == 1
    cands = {t: gate_stats(k[h0], y[h0], t) for t in (1, 2)}
    eligible = [t for t in (1, 2) if cands[t]["coverage"] >= 0.10]
    chosen = max(eligible, key=lambda t: cands[t]["accuracy_answered"]) if eligible else None
    ck.equal("split-half threshold chosen on half 0", chosen, sh.get("chosen_on_half_0"))
    if chosen is not None:
        s0, s1 = cands[chosen], gate_stats(k[h1], y[h1], chosen)
        for label, mine, theirs in (("half 0", s0, sh.get("half_0", {})), ("half 1", s1, sh.get("tested_on_half_1", {}))):
            for key in ("answered", "n", "correct_among_answered", "correct_total"):
                ck.equal(f"split-half {label} {key}", mine[key], theirs.get(key))
            ck.add(f"split-half {label} Clopper-Pearson",
                   all(abs(a - b) <= 1e-9 for a, b in zip(cp95(mine["correct_among_answered"], mine["answered"]),
                                                          theirs.get("accuracy_answered_cp95", [9, 9]))), "")
        ck.equal("identity: half sizes sum to n", sh.get("half_0", {}).get("n", 0) + sh.get("tested_on_half_1", {}).get("n", 0), n)
        rec["split_half"] = {"chosen": chosen, "half_1_answered": s1["answered"], "half_1_correct": s1["correct_among_answered"]}

    run_targets = {e.get("target"): e for e in summary.get("each_agent_as_target", [])}
    for t in AGENTS:
        kt = agree_count(t, [a for a in AGENTS if a != t])
        ck.equal(f"each-agent-as-target correct ({t})", int(em[t].sum()), run_targets.get(t, {}).get("correct"))
        ck.close(f"each-agent-as-target AUROC ({t})", auroc_discrete(kt, em[t]), run_targets.get(t, {}).get("auroc_agreement"))
    ck.close("identity: Search-o1 entry equals primary AUROC", run_targets.get(TARGET, {}).get("auroc_agreement"),
             summary.get("auroc_agreement"))

    r1 = "deep_research_search_r1"
    recall = np.array([float(by_id[r1][q]["entity_recall"]) for q in cohort])
    k_r1 = agree_count(r1, [a for a in AGENTS if a != r1])
    gr = summary.get("search_r1_gold_recall_reference", {})
    ck.equal("gold recall reference n_with_recall", int(np.isfinite(recall).sum()), gr.get("n_with_recall"))
    a_rec, a_r1 = auroc_ranks(recall, em[r1]), auroc_discrete(k_r1, em[r1])
    ck.close("gold recall reference AUROC(entity_recall)", a_rec, gr.get("auroc_entity_recall"))
    ck.close("gold recall reference AUROC(agreement)", a_r1, gr.get("auroc_agreement"))
    dci = boot_recall_diff(k_r1, recall, em[r1].astype(int), 1, "seeded")
    idci = boot_recall_diff(k_r1, recall, em[r1].astype(int), 1, "independent")
    want = gr.get("diff_ci95", [math.inf, math.inf])
    ck.add("gold recall difference interval: seeded stream reproduces the run",
           abs(dci[0] - want[0]) <= SAME_STREAM_TOL and abs(dci[1] - want[1]) <= SAME_STREAM_TOL, f"recomputed {dci}, run {want}")
    ck.add("gold recall difference interval: independent stream within tolerance",
           abs(idci[0] - want[0]) <= BOOT_TOL and abs(idci[1] - want[1]) <= BOOT_TOL, f"recomputed {idci}, run {want}")
    ck.equal("gold recall difference interval includes 0 (same decision, independent stream)",
             idci[0] < 0 < idci[1], want[0] < 0 < want[1])
    rec["gold_recall_reference"] = {"auroc_entity_recall": a_rec, "auroc_agreement": a_r1, "diff_ci95": dci,
                                    "diff_ci95_independent_stream": idci}

    vals = [first_number(by_id[TARGET][q]["prediction"]) for q in cohort]
    small = np.array([v is not None and not math.isnan(v) and v == int(v) and 0 <= v <= 100 for v in vals])
    bp = summary.get("by_prediction_type", {})
    for label, mask in (("small_integer_0_to_100", small), ("other", ~small)):
        ck.equal(f"stratum {label} n", int(mask.sum()), bp.get(label, {}).get("n"))
        ck.equal(f"stratum {label} correct", int(y[mask].sum()), bp.get(label, {}).get("correct"))
        ck.close(f"stratum {label} AUROC", auroc_discrete(k[mask], y[mask]), bp.get(label, {}).get("auroc_agreement"))
    ck.equal("identity: strata sum to n", sum(v.get("n", 0) for v in bp.values()), n)

    maj = 0
    for i, q in enumerate(cohort):
        if k[i] >= 1:
            maj += bool(y[i])
        elif agree(by_id["deep_research_react"][q]["prediction"], by_id[r1][q]["prediction"]):
            maj += bool(em["deep_research_react"][i])
        else:
            maj += bool(y[i])
    ms = summary.get("majority_selection", {})
    ck.equal("majority selection correct", maj, ms.get("correct"))
    ck.equal("majority selection target alone", P, ms.get("target_alone_correct"))

    rp = summary.get("replay_table5_wiki2", {})
    exact_cells = 0
    for t in AGENTS:
        rows = [by_id[t][q] for q in cohort]
        ours = {"em": round(100 * sum(r["exact_match"] == 1.0 for r in rows) / n, 2)}
        for key in SM_KEYS:
            ours[key] = round(100 * sum(bool(r["soft_matches"][key]) for r in rows) / n, 2)
        off = [key for key in ["em"] + SM_KEYS if ours[key] != TABLE5_WIKI2[t][key]]
        exact_cells += 5 - len(off)
        ck.equal(f"replay {t} em_count", int(em[t].sum()), rp.get(t, {}).get("em_count"))
        ck.equal(f"replay {t} cell values", ours, rp.get(t, {}).get("ours"))
        ck.equal(f"replay {t} cells_off", off, rp.get(t, {}).get("cells_off"))
    rec["replay_cells_exact_of_15"] = exact_cells
    return ck.checks, rec


def corrupt_per_query(pq_bytes, fn):
    rows = [json.loads(l) for l in pq_bytes.decode("utf-8").splitlines() if l.strip()]
    rows = fn(rows)
    return ("\n".join(json.dumps(r) for r in rows) + "\n").encode("utf-8")


def first_index(rows, pred):
    return next(i for i, r in enumerate(rows) if pred(r))


def corruptions(raw, summary, pq):
    def swap_rows(rows):
        rows[0], rows[1] = rows[1], rows[0]
        return rows

    def flip_label(rows):
        i = first_index(rows, lambda r: r["correct"])
        rows[i]["correct"] = False
        return rows

    def drop_member(rows):
        return rows[:-1]

    def replace_member(rows):
        rows[5]["qid"] = rows[5]["qid"] + "_x"
        return rows

    def swap_scores(rows):
        i = first_index(rows, lambda r: r["agreement"] == 0)
        j = first_index(rows, lambda r: r["agreement"] == 2)
        rows[i]["agreement"], rows[j]["agreement"] = rows[j]["agreement"], rows[i]["agreement"]
        return rows

    def change_score(rows):
        i = first_index(rows, lambda r: r["control"] == 0)
        rows[i]["control"] = 1
        return rows

    def summary_with(path, delta):
        s = copy.deepcopy(summary)
        node = s
        for p in path[:-1]:
            node = node[p]
        node[path[-1]] = node[path[-1]] + delta
        return s

    def raw_flip_prediction():
        r = copy.copy(raw)
        lines = r[TARGET].decode("utf-8").splitlines()
        rec0 = json.loads(lines[0])
        rec0["prediction"] = "999999"
        lines[0] = json.dumps(rec0)
        r[TARGET] = ("\n".join(lines) + "\n").encode("utf-8")
        return r

    def raw_reorder_target():
        r = copy.copy(raw)
        lines = r[TARGET].decode("utf-8").splitlines()
        lines[0], lines[1] = lines[1], lines[0]
        r[TARGET] = ("\n".join(lines) + "\n").encode("utf-8")
        return r

    def flip_label_up(rows):
        i = first_index(rows, lambda r: not r["correct"])
        rows[i]["correct"] = True
        return rows

    def raw_flip_stored_label():
        r = copy.copy(raw)
        lines = r[TARGET].decode("utf-8").splitlines()
        i = next(j for j, l in enumerate(lines) if json.loads(l)["exact_match"] == 1.0)
        rec_i = json.loads(lines[i])
        rec_i["exact_match"] = 0.0
        lines[i] = json.dumps(rec_i)
        r[TARGET] = ("\n".join(lines) + "\n").encode("utf-8")
        return r

    def raw_drop_peer_line():
        r = copy.copy(raw)
        lines = r["deep_research_react"].decode("utf-8").splitlines()
        r["deep_research_react"] = ("\n".join(lines[1:]) + "\n").encode("utf-8")
        return r

    yield "reorder: swap two per-query rows", raw, summary, corrupt_per_query(pq, swap_rows)
    yield "reorder: swap agreement scores between two queries", raw, summary, corrupt_per_query(pq, swap_scores)
    yield "reorder: swap two lines of the raw Search-o1 file", raw_reorder_target(), summary, pq
    yield "score change: AUROC(k) +0.001 in summary", raw, summary_with(["auroc_agreement"], 0.001), pq
    yield "score change: difference lower bound +0.02 (seed 1)", raw, _shift_bound(summary), pq
    yield "score change: one control count 0 -> 1 in per-query file", raw, summary, corrupt_per_query(pq, change_score)
    yield "membership change: drop one per-query row", raw, summary, corrupt_per_query(pq, drop_member)
    yield "membership change: rename one per-query qid", raw, summary, corrupt_per_query(pq, replace_member)
    yield "label flip: one correct answer marked wrong", raw, summary, corrupt_per_query(pq, flip_label)
    yield "count change: correct_with_k_ne_c +1", raw, summary_with(["floors", "correct_with_k_ne_c"], 1), pq
    yield "count change: fallback answered +1", raw, summary_with(["gate_dev_threshold", "answered"], 1), pq
    yield "raw input change: one Search-o1 prediction edited", raw_flip_prediction(), summary, pq
    yield "raw label flip: one stored Search-o1 exact_match flipped", raw_flip_stored_label(), summary, pq
    yield "reorder: reverse the whole per-query file", raw, summary, corrupt_per_query(pq, lambda rows: rows[::-1])
    yield "membership change: duplicate one per-query row", raw, summary, corrupt_per_query(pq, lambda rows: rows + rows[-1:])
    yield "membership change: drop one query from the raw ReAct file", raw_drop_peer_line(), summary, pq
    yield "label flip: one wrong answer marked correct", raw, summary, corrupt_per_query(pq, flip_label_up)
    yield "score change: AUROC(c) -0.001 in summary", raw, summary_with(["auroc_control"], -0.001), pq
    yield "score change: agreement upper bound -0.005 (seed 3, below the independent tolerance)", raw, _shift_small(summary), pq
    yield "count change: Search-o1 correct +1 in summary", raw, summary_with(["correct"], 1), pq
    yield "count change: split-half tested answered +1", raw, summary_with(["split_half_threshold", "tested_on_half_1", "answered"], 1), pq


def _shift_bound(summary):
    s = copy.deepcopy(summary)
    s["ci95_by_seed"]["1"]["diff"][0] += 0.02
    s["auroc_diff_ci95"][0] += 0.02
    return s


def _shift_small(summary):
    s = copy.deepcopy(summary)
    s["ci95_by_seed"]["3"]["agreement"][1] -= 0.005
    return s


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: validate_extension.py <run-name> <output-json>")
    run, out = sys.argv[1], sys.argv[2]
    summary_path = os.path.join(PKG, "results", "extension", run, "summary.json")
    pq_path = os.path.join(PKG, "private", "runs", run, "per_query.jsonl")
    out_path = os.path.join(PKG, out)
    with open(summary_path, "rb") as f:
        summary_bytes = f.read()
    with open(pq_path, "rb") as f:
        pq = f.read()
    expected = {}
    with open(os.path.join(PKG, "environment", "inputs.sha256")) as f:
        for line in f:
            h, p = line.split()
            expected[p] = h
    seal = json.load(open(os.path.join(PKG, "results", "freeze.json")))
    raw = load_raw()
    summary = json.loads(summary_bytes)

    checks, rec = validate(raw, summary, pq, expected)
    for rel, h in seal["files"].items():
        checks.append({"name": f"seal hash {rel}", "ok": sha256_file(os.path.join(PKG, rel)) == h, "detail": h})

    ctests = []
    for name, r, s, p in corruptions(raw, summary, pq):
        cks, _ = validate(r, s, p, expected)
        failed = [c["name"] for c in cks if not c["ok"]]
        ctests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:6]})

    record = {
        "label": "separately implemented local validation",
        "validator": "validate/validate_extension.py",
        "run": run,
        "inputs": {
            os.path.relpath(summary_path, PKG): sha256_bytes(summary_bytes),
            os.path.relpath(pq_path, PKG): sha256_bytes(pq),
            **{os.path.relpath(raw_path(r), PKG): sha256_bytes(raw[r]) for r in RUNS},
        },
        "definitions": "PROTOCOL.md Methods 1 to 4 and Secondary measures 1 to 7; TRQA metric: first number, commas removed, 3-decimal rounding, EM equality, SMx absolute error within x% of gold",
        "bootstrap_tolerance": (f"interval bounds within {SAME_STREAM_TOL} of the run when redrawn from numpy default_rng at the protocol seed "
                                f"(same stream), and within {BOOT_TOL} when drawn from an independent Philox stream at seed + {INDEPENDENT_SEED_OFFSET}; "
                                f"{B} resamples per seed; point estimates, counts and Clopper-Pearson bounds within 1e-9 or exact"),
        "passed": all(c["ok"] for c in checks),
        "n_checks": len(checks),
        "n_failed": sum(not c["ok"] for c in checks),
        "checks": checks,
        "corruption_tests": ctests,
        "recomputed": {"primary_endpoint": {"auroc_agreement": rec["auroc_agreement"], "auroc_diff": rec["auroc_diff"]}, **rec},
        "not_validated": "whether fresh agent runs would agree in the same way; the release holds one run per agent",
    }
    with open(out_path, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"passed": record["passed"], "n_checks": record["n_checks"], "n_failed": record["n_failed"],
                      "corruptions_rejected": sum(t["rejected"] for t in ctests), "corruptions": len(ctests)}))
    for c in checks:
        if not c["ok"]:
            print("FAILED", c["name"], c["detail"][:300])


if __name__ == "__main__":
    main()
