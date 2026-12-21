"""Exact evidence mapping checks for the released agreement-count claims."""
import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location("check_claims", Path(__file__).resolve().parents[1] / "scripts/check_claims.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def test_agreement_accuracy_uses_total_correct_and_wrong():
    assert checker.fmt(checker.derive([18, 62], "share"), "pct:1") == "22.5%"
    assert checker.fmt(checker.derive([31, 905], "share"), "pct:1") == "3.3%"


def test_control_accuracy_uses_total_correct_and_wrong():
    assert checker.fmt(checker.derive([5, 5], "share"), "pct:1") == "50.0%"
    assert checker.fmt(checker.derive([53, 1080], "share"), "pct:1") == "4.7%"


def test_empty_total_cannot_produce_a_display_percentage():
    with pytest.raises(ZeroDivisionError):
        checker.derive([0, 0], "share")


def test_ordinary_ratio_keeps_its_original_denominator():
    assert checker.derive([18, 80], "ratio") == 0.225
