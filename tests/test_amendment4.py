import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import run_amendment4 as r4  # noqa: E402
from run_amendment import cn, ts  # noqa: E402
from test_amendment3 import synthetic  # noqa: E402


def test_sealed_extractor_is_the_sealed_scorer():
    for v in ["255 kilometers", "1,234.5678", None, "", "Insufficient data", "-3 and 4"]:
        assert r4.extract(v, "sealed_first_number") == ts.canonical(v)


def test_alternative_extractors():
    assert r4.extract("1 + 2 = 3", "last_number") == 3.0
    assert r4.extract("46.77 \\text{ billion", "scale_aware_first") == 46.77e9
    assert r4.extract("69 million", "scale_aware_first") == 69e6
    assert r4.extract("1.5e3", "scale_aware_first") == 1500.0
    assert r4.extract("3 \\times 10^{4}", "scale_aware_first") == 30000.0
    assert r4.extract("twenty-five", "scale_aware_with_words") == 25.0
    assert r4.extract("two million", "scale_aware_with_words") == 2e6
    assert r4.extract("twenty-five", "scale_aware_first") is None
    assert r4.extract("Italy", "scale_aware_with_words") is None


def test_unparsed_classes():
    assert r4.classify_unparsed(None) == "empty"
    assert r4.classify_unparsed("  ") == "empty"
    assert r4.classify_unparsed("\\text{Insufficient Data") == "refusal"
    assert r4.classify_unparsed("N/A") == "refusal"
    assert r4.classify_unparsed("seven") == "number_in_words"
    assert r4.classify_unparsed("YOUR_ANSWER") == "placeholder"
    assert r4.classify_unparsed("yes") == "non_numeric_answer"


def test_cell_null_with_bins_equals_sealed_null():
    u = synthetic(3)
    w = np.ones((2, len(u["y"])))
    a = cn.null_probs(w, u["tcode"], u["bins"], u["peers"], 6)
    b = r4.null_probs_cells(w, u["tcode"], u["bins"], u["peers"], 6, len(cn.BIN_NAMES))
    assert np.allclose(a, b)


def test_coupled_permutation_shares_one_donor_and_never_keeps_own():
    rng = np.random.default_rng(0)
    cats = np.repeat(np.arange(5), 4)
    from run_amendment3 import donors
    d = donors(cats, rng)
    assert np.all(d != np.arange(len(cats)))
    assert np.all(cats[d] == cats)
