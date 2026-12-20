import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import run_amendment3 as r3  # noqa: E402
from run_amendment import cn, ts  # noqa: E402


def synthetic(seed, n=60):
    rng = np.random.default_rng(seed)
    t = rng.integers(-1, 6, n)
    peers = [np.where(rng.random(n) < 0.5, t, rng.integers(-1, 6, n)) for _ in range(2)]
    k = sum(((p == t) & (t >= 0)).astype(int) for p in peers)
    y = (t >= 0) & (rng.random(n) < 0.15 + 0.25 * k)
    bins = np.array([cn.magnitude_bin(None if v < 0 else float(v)) for v in t])
    return {"target": "deep_research_search_o1", "tcode": t, "peers": peers, "k": k, "y": y, "bins": bins, "q": np.arange(n)}


def test_parseability_and_combined_score_match_mann_whitney():
    u = synthetic(1)
    st, _, _, _ = r3.unit_stats(np.ones((1, len(u["y"]))), u, 6)
    b = (u["tcode"] >= 0).astype(int)
    assert abs(st["auroc_b"][0] - ts.auroc(b, u["y"])) < 1e-12
    assert abs(st["auroc_s"][0] - ts.auroc(3 * b + u["k"], u["y"])) < 1e-12
    m = b == 1
    assert abs(st["auroc_k_parsed_only"][0] - ts.auroc(u["k"][m], u["y"][m])) < 1e-12


def test_stratified_auroc_counts_only_within_agent_pairs():
    units = [dict(synthetic(s), target=a) for s, a in zip((2, 3, 4), ts.AGENTS)]
    n = len(units[0]["y"])
    runs_y = {nm: units[0]["y"] for nm in r3.RUNS}
    runs_parsed = {nm: units[0]["tcode"] >= 0 for nm in r3.RUNS}
    out = r3.stats(np.ones((1, n)), units, 6, runs_y, runs_parsed)
    num = den = 0.0
    for u in units:
        pos, neg = int(u["y"].sum()), int((~u["y"]).sum())
        num += ts.auroc(u["k"], u["y"]) * pos * neg
        den += pos * neg
    assert abs(out["stratified/auroc_k"][0] - num / den) < 1e-12
    pooled_k = np.concatenate([u["k"] for u in units])
    pooled_y = np.concatenate([u["y"] for u in units])
    assert abs(out["pooled/auroc_k"][0] - ts.auroc(pooled_k, pooled_y)) < 1e-12


def test_parse_conditioned_em_is_correct_over_parsed():
    u = synthetic(5)
    n = len(u["y"])
    runs_y = {nm: u["y"] for nm in r3.RUNS}
    runs_parsed = {nm: u["tcode"] >= 0 for nm in r3.RUNS}
    units = [dict(u, target=a) for a in ts.AGENTS]
    out = r3.stats(np.ones((1, n)), units, 6, runs_y, runs_parsed)
    p = u["tcode"] >= 0
    assert abs(out["em/deep_research_react/parsed"][0] - u["y"][p].mean()) < 1e-12
    assert abs(out["em/deep_research_react/overall"][0] - u["y"].mean()) < 1e-12


def test_permutation_never_keeps_own_peers():
    rng = np.random.default_rng(7)
    bins = np.array([1, 1, 1, 2, 2, 3])
    for _ in range(50):
        d = r3.donors(bins, rng)
        assert d[5] == -1
        assert all(d[i] != i for i in range(5))
        assert all(bins[d[i]] == bins[i] for i in range(5))


def test_rounding_and_truncation_flags():
    rescored = {"x": {"n": 900, "em_count": 14, "sm_counts": {"10.0": 34}}}
    cells = r3.table5_cells(rescored, {"x": {"em": 1.55, "10.0": 3.78}})
    em, sm = cells
    assert em["truncation_matches"] and not em["rounding_matches"]
    assert sm["rounding_matches"] and not sm["truncation_matches"]
