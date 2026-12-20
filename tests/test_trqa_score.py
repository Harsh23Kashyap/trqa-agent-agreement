import json
import os
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))

import trqa_score as ts  # noqa: E402


def test_first_number_strips_units_and_commas():
    assert ts.first_number("8269 km") == 8269.0
    assert ts.first_number("The value is 1,234.5") == 1234.5
    assert ts.first_number("-3") == -3.0
    assert ts.first_number("") is None
    assert ts.first_number(None) is None
    assert ts.first_number("no number") is None


def test_exact_uses_three_decimals():
    assert ts.exact("8270.792", "8270.79237550612")
    assert not ts.exact("8270.79", "8270.79237550612")
    assert ts.exact("12", "12.0")
    assert not ts.exact(None, "3")


def test_soft_tolerance_and_zero_gold():
    assert ts.soft("110", "100", 10.0)
    assert not ts.soft("111", "100", 10.0)
    assert ts.soft("0", "0", 50.0)
    assert not ts.soft("1", "0", 90.0)


def test_agree_requires_two_numbers():
    assert ts.agree("4,175 km", "4175")
    assert not ts.agree("abc", "abc")
    assert not ts.agree("3", "4")


def brute_auroc(s, y):
    pos, neg = s[y], s[~y]
    total = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return total / (len(pos) * len(neg))


def test_auroc_matches_pairwise_count_with_ties():
    rng = np.random.default_rng(0)
    s = rng.integers(0, 3, 200).astype(float)
    y = rng.random(200) < 0.2
    assert ts.auroc(s, y) == pytest.approx(brute_auroc(s, y))
    assert ts.auroc(np.array([1.0, 0.0]), np.array([True, False])) == 1.0
    assert np.isnan(ts.auroc(np.array([1.0, 2.0]), np.array([True, True])))


def test_clopper_pearson_known_values():
    lo, hi = ts.clopper_pearson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.3084971, abs=1e-6)
    lo, hi = ts.clopper_pearson(5, 10)
    assert lo == pytest.approx(0.1870860, abs=1e-6) and hi == pytest.approx(0.8129140, abs=1e-6)


def test_gate_rule_counts():
    s = np.array([0, 1, 2, 1, 0])
    y = np.array([False, True, True, False, True])
    g = ts.gate_rule(s, y, 1)
    assert g["answered"] == 3 and g["correct_among_answered"] == 2 and g["correct_total"] == 3


def test_agreement_scores_counts_peers():
    t = {"a": {"prediction": "5"}, "b": {"prediction": "7"}}
    p1 = {"a": {"prediction": "5.0"}, "b": {"prediction": "8"}}
    p2 = {"a": {"prediction": "5"}, "b": {"prediction": "7"}}
    assert list(ts.agreement_scores(t, [p1, p2], ["a", "b"])) == [2.0, 1.0]


def test_rescore_flags_stored_mismatch():
    rows = {"q1": {"prediction": "3", "gt_answer": "3", "exact_match": 0.0, "soft_matches": {"10.0": True}}}
    r = ts.rescore(rows)
    assert r["em_count"] == 1 and r["em_record_mismatches"] == ["q1"]


def _seal(pkg, rel, digest):
    os.makedirs(os.path.join(pkg, "results"), exist_ok=True)
    with open(os.path.join(pkg, "results", "freeze.json"), "w") as f:
        json.dump({"label": "t", "sealed_at": "t", "files": {rel: digest}}, f)


def test_runner_refuses_broken_seal(tmp_path):
    import run_extension
    pkg = str(tmp_path)
    with open(os.path.join(pkg, "PROTOCOL.md"), "w") as f:
        f.write("x")
    _seal(pkg, "PROTOCOL.md", "0" * 64)
    assert run_extension.main("t1", pkg=pkg) == 2
    assert not os.path.exists(os.path.join(pkg, "results", "extension", "t1"))


def test_runner_refuses_overwrite(tmp_path):
    import run_extension
    from prt import integrity
    pkg = str(tmp_path)
    with open(os.path.join(pkg, "PROTOCOL.md"), "w") as f:
        f.write("x")
    _seal(pkg, "PROTOCOL.md", integrity.sha256_file(os.path.join(pkg, "PROTOCOL.md")))
    os.makedirs(os.path.join(pkg, "results", "extension", "t2"))
    assert run_extension.main("t2", pkg=pkg) == 3


def test_runner_refuses_changed_inputs(tmp_path):
    import run_extension
    from prt import integrity
    pkg = str(tmp_path)
    with open(os.path.join(pkg, "PROTOCOL.md"), "w") as f:
        f.write("x")
    _seal(pkg, "PROTOCOL.md", integrity.sha256_file(os.path.join(pkg, "PROTOCOL.md")))
    os.makedirs(os.path.join(pkg, "environment"))
    with open(os.path.join(pkg, "environment", "inputs.sha256"), "w") as f:
        f.write("0" * 64 + "  wiki2_test/generation_x/evaluation_results_per_query_metrics.jsonl\n")
    assert run_extension.main("t3", pkg=pkg, results_dir=str(tmp_path / "none")) == 4
    assert not os.path.exists(os.path.join(pkg, "results", "extension", "t3"))
