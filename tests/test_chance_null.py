import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import chance_null as cn  # noqa: E402
import trqa_score as ts  # noqa: E402


def test_magnitude_bins():
    assert [cn.magnitude_bin(x) for x in (None, 0.0, 3.0, 100.0, 101.0, 2010.0, 25000.0, -4.0, 0.5, 33.3, 150.5)] == list(range(11))
    assert set(cn.STRATA["small_integer_0_to_100"]) == {1, 2, 3}


def test_weighted_auroc_matches_rank_auroc():
    rng = np.random.default_rng(0)
    k = rng.integers(0, 3, 300)
    y = rng.random(300) < 0.2 + 0.2 * k
    pos, neg = cn.level_counts(np.ones((1, 300)), k, y, np.ones(300, dtype=bool), 3)
    assert abs(cn.auroc_from_counts(pos, neg)[0] - ts.auroc(k, y)) < 1e-12
    idx = rng.integers(0, 300, 300)
    w = np.bincount(idx, minlength=300)[None, :].astype(float)
    pos, neg = cn.level_counts(w, k, y, np.ones(300, dtype=bool), 3)
    assert abs(cn.auroc_from_counts(pos, neg)[0] - ts.auroc(k[idx], y[idx])) < 1e-12


def test_query_weights_follow_the_sealed_bootstrap_draws():
    n = 50
    draws = []
    ts.bootstrap(lambda idx: draws.append(np.bincount(idx, minlength=n)) or 0.0, n, 3, 7)
    w = cn.query_weights(n, 3, 7)
    assert np.array_equal(w, np.array(draws, dtype=float))


def test_null_probs_leave_one_out_and_unparsed():
    tcode = np.array([0, 0, 1, -1])
    bins = np.array([1, 1, 1, 0])
    o1 = np.array([0, 5, 5, 0])
    o2 = np.array([0, 5, 1, 0])
    p = cn.null_probs(np.ones((1, 4)), tcode, bins, [o1, o2], 6)[0]
    # query 0: the other members of its bin are queries 1 and 2; neither peer answer equals 0
    assert np.allclose(p[0], [1, 0, 0])
    # query 1: query 0 has both peers at 0, query 2 has none
    assert np.allclose(p[1], [0.5, 0, 0.5])
    # query 2 (value 1): no other member has a peer answer of 1
    assert np.allclose(p[2], [1, 0, 0])
    assert np.allclose(p[3], [1, 0, 0])


def test_expected_null_matches_shuffles():
    rng = np.random.default_rng(1)
    n = 600
    tcode = rng.integers(0, 6, n)
    bins = np.where(tcode < 3, 1, 2)
    o1 = np.where(rng.random(n) < 0.5, tcode, rng.integers(0, 6, n))
    o2 = rng.integers(0, 6, n)
    y = (tcode == 1) | (rng.random(n) < 0.05)
    mask = np.ones(n, dtype=bool)
    p = cn.null_probs(np.ones((1, n)), tcode, bins, [o1, o2], 6)
    analytic = cn.expected_null_auroc(np.ones((1, n)), p, y, mask)[0]
    mc = cn.shuffle_null(tcode, bins, [o1, o2], y, {"all": mask}, 400, 3)["all"].mean()
    assert abs(analytic - mc) < 0.01


def test_within_value_concordance_by_hand():
    tcode = np.array([0, 0, 0, 1, 1])
    k = np.array([2, 0, 1, 1, 1])
    y = np.array([True, False, False, True, False])
    stat, pairs = cn.within_value(np.ones((1, 5)), k, y, tcode, np.ones(5, dtype=bool), 3, 2)
    # value 0: correct k=2 beats two wrong (2 pairs, 2 wins); value 1: one tie
    assert pairs[0] == 3
    assert abs(stat[0] - 2.5 / 3) < 1e-12


def test_topm_accuracy_breaks_ties_at_random():
    pos = np.array([[1.0, 2.0, 3.0]])
    neg = np.array([[10.0, 5.0, 2.0]])
    # 23 queries; top 9: all 5 at level 2 (3 correct), then 4 of the 7 at level 1 (2/7 correct each)
    acc = cn.topm_accuracy(pos, neg, 9 / 23)[0]
    assert abs(acc - (3 + 4 * 2 / 7) / 9) < 1e-12


def test_popularity_is_leave_one_out():
    tcode = np.array([0, 0, 1, -1])
    o1 = np.array([0, 0, 2, 0])
    o2 = np.array([1, 2, 2, 1])
    pop = cn.popularity(tcode, [o1, o2])
    assert np.allclose(pop, [2 / 6, 2 / 6, 2 / 6, 0.0])


def test_decide_outcomes():
    summary = {"a": {"point": 0.1, "ci95": [0.02, 0.2]}, "b": {"point": 0.0, "ci95": [-0.01, 0.02]}, "n": 12}
    rule = {"name": "x", "estimate": "/a/point", "interval": "/a/ci95", "null_value": 0.0, "tie_margin": 0.03}
    assert cn.decide(summary, rule)["outcome"] == "supported"
    assert cn.decide(summary, dict(rule, estimate="/b/point", interval="/b/ci95"))["outcome"] == "tie"
    floored = dict(rule, floors=[{"pointer": "/n", "min": 30}])
    assert cn.decide(summary, floored)["outcome"] == "inconclusive (floor not met)"
