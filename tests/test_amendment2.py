import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import run_amendment2 as r2  # noqa: E402


def test_undefined_statistic_is_null_not_a_crash():
    point = {"s/auroc_k": float("nan"), "s/auroc_c": 0.6}
    per_seed = {1: {"s/auroc_k": np.full(4, np.nan), "s/auroc_c": np.array([0.5, 0.6, 0.7, 0.8])},
                2: {"s/auroc_k": np.full(4, np.nan), "s/auroc_c": np.array([0.55, 0.6, 0.65, 0.7])}}
    out = r2.summarise_safe(point, per_seed)
    assert out["s"]["auroc_k"]["point"] is None
    assert out["s"]["auroc_k"]["ci95"] == [None, None]
    assert out["s"]["auroc_c"]["ci95"][0] < out["s"]["auroc_c"]["ci95"][1]


def test_decision_on_undefined_value_is_inconclusive():
    summary = {"a": {"point": None, "ci95": [None, None]}, "b": {"point": 0.2, "ci95": [0.1, 0.3]}, "n": 40}
    rule = {"name": "x", "estimate": "/a/point", "interval": "/a/ci95", "null_value": 0.0}
    assert r2.decide_safe(summary, rule)["outcome"] == "inconclusive (undefined)"
    assert r2.decide_safe(summary, dict(rule, estimate="/b/point", interval="/b/ci95"))["outcome"] == "supported"
    assert r2.decide_safe(summary, dict(rule, estimate="/missing"))["outcome"] == "inconclusive (undefined)"
